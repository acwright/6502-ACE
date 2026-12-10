#!/usr/bin/env node
// prove.mjs: the scope ROM's proof in AC6502-EMULATOR (SCOPEROM.md, *The proof before burning*). Writes PROOF.md.
//   node prove.mjs
// Runs scoperom.bin (the image to burn) and scoperom-fake.bin (emulator only) headless at 2 MHz and at 1 MHz, the full
// ACE with a PICO9918 and no cart, through the JSON-RPC debug protocol (AC6502-EMULATOR docs/DEBUG-PROTOCOL.md). The
// emulator itself is not changed. Exits 1 if any check fails.
//
// Cycle arithmetic: an execution breakpoint stops before its instruction, with `cycles` = the cycles completed so far.
// `lda (zp),y` reads the page byte on its 4th cycle; `stz abs` and `sta abs` write on their 4th. So the difference
// between two instructions' start counts is the difference between those two bus cycles.
import { spawn } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Emu, readLabels } from '../ramsoak/emu.mjs'

const here = dirname(fileURLToPath(import.meta.url))
const EMULATOR = process.env.SCOPEROM_EMULATOR ?? process.env.EMULATOR_DIR
if (!EMULATOR) throw new Error('set SCOPEROM_EMULATOR or EMULATOR_DIR to the path to a built AC6502-EMULATOR checkout (npm run build:cli)')
const L = readLabels(join(here, 'build', 'scoperom.lbl'))
const hex = (n, w = 2) => '$' + n.toString(16).toUpperCase().padStart(w, '0')
const sha = (p) => createHash('sha256').update(readFileSync(p)).digest('hex')
const PASSES = 50
const FAKE_PASSES = 3

let failures = 0
const out = []
const check = (ok, what) => { out.push(`- ${ok ? 'pass' : '**FAIL**'}: ${what}`); if (!ok) failures++; return ok }

async function start(rom, freq) {
  const home = join(here, 'build', 'emu-session')
  mkdirSync(home, { recursive: true })
  const port = 49000 + (process.pid % 900) + freq
  const token = 'scoperom' + Date.now().toString(16)
  const args = [join(EMULATOR, 'out', 'cli', 'index.js'), 'run', '--headless', '--vdp', 'picovdp', '--console', 'video',
    '--freq', String(freq), '--rom', rom, '--debug', '--debug-port', String(port), '--debug-token', token, '--pause', '--quiet']
  const child = spawn(process.execPath, args, { env: { ...process.env, SIXTY5O2_HOME: home }, stdio: ['ignore', 'pipe', 'pipe'] })
  let log = ''
  child.stdout.on('data', (d) => { log += d })
  child.stderr.on('data', (d) => { log += d })
  const emu = new Emu(port, token, child, () => log)
  for (let i = 0; i < 100; i++) {
    try { await emu.call('session.info'); return emu } catch { await new Promise((r) => setTimeout(r, 100)) }
    if (child.exitCode !== null) break
  }
  child.kill()
  throw new Error('the emulator did not start:\n' + log)
}

// Run to the next stop; step off an execution breakpoint first. Returns {name, cycles, regs, stop}.
const NAMES = Object.fromEntries(Object.entries(L).map(([k, v]) => [v, k]))
async function next(emu) {
  const st = await emu.call('exec.state')
  if (await isBp(emu, st.registers.PC)) await emu.call('exec.step')
  await emu.call('exec.run', { mode: 'turbo' })
  const w = await emu.call('wait.for', { stopped: true, timeoutMs: 120000 })
  if (!w.matched) throw new Error('no stop within 120 s')
  const name = w.stop.kind === 'breakpoint' ? (NAMES[w.stop.address] ?? hex(w.stop.address, 4)) : w.stop.kind
  return { name, cycles: w.cycles, regs: w.registers, stop: w.stop }
}
let bpAddrs = new Set()
async function isBp(emu, pc) { return bpAddrs.has(pc) }
async function arm(emu, names, writeRanges) {
  await emu.call('bp.clear')
  bpAddrs = new Set()
  for (const n of names) {
    const [label, condition] = Array.isArray(n) ? n : [n]
    await emu.call('bp.set', { address: L[label], ...(condition ? { condition } : {}) })
    bpAddrs.add(L[label])
  }
  for (const [a, b] of writeRanges) await emu.call('bp.set', { address: a, end: b, kind: 'write' })
}

// Writes the loop must never make once it runs: everything but $3C, port A and (in the fake image) port B.
const FORBIDDEN = (portB) => [[0x0000, 0x003B], [0x003D, 0x7FFF], [0x8000, 0x93FF], ...(portB ? [] : [[0x9400, 0x9400]]),
  [0x9402, 0xFFFF]]

async function proveBurn(freq) {
  out.push(`\n### \`scoperom.bin\` at ${freq} MHz\n`)
  const emu = await start(join(here, 'scoperom.bin'), freq)
  try {
    await arm(emu, ['Pass'], [])
    const p0 = await next(emu)
    check(p0.name === 'Pass', `reset reaches the loop at ${hex(L.Pass, 4)} after ${p0.cycles} cycles`)
    // The copy at $0200 is the image's master copy.
    const img = readFileSync(join(here, 'scoperom.bin'))
    const size = L.RiseStore + 5 - L.Pass
    const ram = await emu.read(0x0200, size)
    const load = img.indexOf(Buffer.from(ram.slice(0, 16)))
    check(load >= 0 && ram.every((b, i) => b === img[load + i]), `the ${size} bytes at $0200 match the image at ${hex(0x8000 + load, 4)}`)
    check((await emu.read(0x003B))[0] === 0, 'the pointer\'s low byte at $3B is $00')
    check((await emu.read(0x9400))[0] === 0xFF, 'port B (J9) starts all high')

    await arm(emu, ['RefRead', 'Strobe', 'RiseStore', 'Miss', 'OnNmi', 'OnIrq'], FORBIDDEN(false))
    const refs = []; const passes = []; const pulses = []; const offsets = []; const others = []
    let refAt = null, strobeAt = null
    while (refs.length < PASSES + 1) {
      const s = await next(emu)
      if (s.name === 'RefRead') { refs.push(s.cycles); refAt = s.cycles }
      else if (s.name === 'Strobe') {
        offsets.push(s.cycles - refAt); strobeAt = s.cycles
        if (!(s.regs.X === 0xC0 && s.regs.Y === 0 && s.regs.A === 0xC0)) others.push(`Strobe with A ${hex(s.regs.A)} X ${hex(s.regs.X)} Y ${hex(s.regs.Y)}`)
      } else if (s.name === 'RiseStore') pulses.push(s.cycles - strobeAt)
      else { others.push(`${s.name} ${JSON.stringify(s.stop)} at PC ${hex(s.regs.PC, 4)}`); break }
    }
    for (let i = 1; i < refs.length; i++) passes.push(refs[i] - refs[i - 1])
    const uniq = (a) => [...new Set(a)]
    check(others.length === 0, `in ${PASSES} passes, only reference reads reach the strobe: no miss, NMI, IRQ or forbidden write${others.length ? ' — ' + others.join('; ') : ''}`)
    check(uniq(offsets).length === 1 && offsets[0] === 12, `PA0's write comes ${uniq(offsets).join(', ')} cycles after the reference read's page byte (want 12)`)
    check(uniq(pulses).length === 1, `the reference pulse is ${uniq(pulses).join(', ')} cycles: ${(pulses[0] / freq).toFixed(1)} µs`)
    check(uniq(passes).length === 1, `a pass is ${uniq(passes).join(', ')} cycles: ${(passes[0] / freq / 1000).toFixed(2)} ms, a heartbeat of ${(freq * 1e6 / passes[0]).toFixed(2)} Hz`)
    check((await emu.read(0x9400))[0] === 0xFF, 'port B (J9) is still all high: no bit recorded')
    return { pass: passes[0], ref: pulses[0] }
  } finally { await emu.stop() }
}

async function proveFake(freq) {
  out.push(`\n### \`scoperom-fake.bin\` at ${freq} MHz\n`)
  const emu = await start(join(here, 'scoperom-fake.bin'), freq)
  try {
    await arm(emu, ['Pass'], [])
    await next(emu)
    await arm(emu, ['RefRead', ['Read', '(X == $D7 && Y == $80) || (X == $E3 && Y == $40)'], 'Strobe', 'Miss', 'StoreOther',
      'StoreProbe', 'RiseStore', 'OnNmi', 'OnIrq'], FORBIDDEN(true))
    const seen = []; const bad = []
    let readAt = null, readXY = null, strobeAt = null, cur = null
    let passes = 0
    while (passes <= FAKE_PASSES) {
      const s = await next(emu)
      const r = s.regs
      if (s.name === 'RefRead') { passes++; readAt = s.cycles; readXY = 'ref' }
      else if (s.name === 'Read') { readAt = s.cycles; readXY = `${hex(r.X)}/${hex(r.Y)}` }
      else if (s.name === 'Strobe') { strobeAt = s.cycles; cur = { at: readXY, offset: s.cycles - readAt, value: r.A } }
      else if (s.name === 'Miss') cur.xor = r.A
      else if (s.name === 'StoreOther' || s.name === 'StoreProbe') { cur.store = s.name; cur.record = r.A }
      else if (s.name === 'RiseStore') { cur.pulse = s.cycles - strobeAt; if (passes >= 1 && passes <= FAKE_PASSES) seen.push(cur); cur = null }
      else { bad.push(`${s.name} ${JSON.stringify(s.stop)} at PC ${hex(s.regs.PC, 4)}`); break }
    }
    check(bad.length === 0, `no NMI, IRQ or forbidden write${bad.length ? ' — ' + bad.join('; ') : ''}`)
    const ref = seen.filter((e) => e.at === 'ref'); const probe = seen.filter((e) => e.at === '$D7/$80'); const other = seen.filter((e) => e.at === '$E3/$40')
    check(ref.length === FAKE_PASSES && probe.length === FAKE_PASSES && other.length === FAKE_PASSES && seen.length === 3 * FAKE_PASSES,
      `each of ${FAKE_PASSES} passes gives one reference, one probed-bit miss ($D7, Y $80) and one other-bit miss ($E3, Y $40), and nothing else`)
    check(seen.every((e) => e.offset === 12), `PA0's write comes ${[...new Set(seen.map((e) => e.offset))].join(', ')} cycles after the page byte, for misses and references alike (want 12)`)
    check(probe.every((e) => e.value === 0xF7 && e.xor === 0x20 && e.store === 'StoreProbe'), 'the $D7 miss reads $F7, names D5 ($20) and takes the probed-bit path')
    check(other.every((e) => e.value === 0xF3 && e.xor === 0x10 && e.store === 'StoreOther'), 'the $E3 miss reads $F3, names D4 ($10) and takes the other-bit path')
    check(probe[0].record === 0xDF && other[0].record === 0xCF && probe.slice(1).every((e) => e.record === 0xCF) && other.slice(1).every((e) => e.record === 0xCF),
      'J9\'s record: PB5 low from the first $D7 miss ($DF), then PB4 too ($CF), and both stay low')
    check((await emu.read(0x9400))[0] === 0xCF, 'port B (J9) reads $CF at the end: PB5 and PB4 low')
    const u = (a) => [...new Set(a.map((e) => e.pulse))]
    check(u(ref).length === 1 && u(probe).length === 1 && u(other).length === 1,
      `pulses, in cycles: reference ${u(ref)}, other bits ${u(other)}, probed bit ${u(probe)}`)

    // The NMI handler's pulse: run it from its first instruction (the stack's return address doesn't matter here).
    await arm(emu, ['NmiFall', 'NmiStore'], [])
    await emu.call('reg.set', { PC: L.OnNmi })
    const f = await next(emu); const g = await next(emu)
    check(f.name === 'NmiFall' && g.name === 'NmiStore', `the NMI pulse is ${g.cycles - f.cycles} cycles`)
    return { ref: ref[0].pulse, other: other[0].pulse, probe: probe[0].pulse, nmi: g.cycles - f.cycles }
  } finally { await emu.stop() }
}

const results = {}
for (const freq of [2, 1]) {
  results[freq] = { burn: await proveBurn(freq), fake: await proveFake(freq) }
}

const r = results[2]
const us = (c, f) => (c / f).toFixed(1)
const table = [
  '| Event | Cycles | At 2 MHz | At 1 MHz |', '|---|---|---|---|',
  `| A good reference read (the heartbeat) | ${r.burn.ref} | ${us(r.burn.ref, 2)} µs | ${us(r.burn.ref, 1)} µs |`,
  `| A miss on other bits only | ${r.fake.other} | ${us(r.fake.other, 2)} µs | ${us(r.fake.other, 1)} µs |`,
  `| A miss on the probed bit (D5) | ${r.fake.probe} | ${us(r.fake.probe, 2)} µs | ${us(r.fake.probe, 1)} µs |`,
  `| An NMI | ${r.fake.nmi} | ${us(r.fake.nmi, 2)} µs | ${us(r.fake.nmi, 1)} µs |`,
  `| A pass (PA0's period) | ${r.burn.pass} | ${(r.burn.pass / 2000).toFixed(2)} ms | ${(r.burn.pass / 1000).toFixed(2)} ms |`,
].join('\n')
const same = JSON.stringify(results[1]) === JSON.stringify(results[2])

const doc = `# SCOPEROM: the proof in the emulator

Generated by \`prove.mjs\` on ${new Date().toISOString().slice(0, 10)}. SCOPEROM.md, *The proof before burning*.
**${failures === 0 ? 'Every check passes.' : `${failures} check(s) FAIL.`}**

The images (\`SHA256SUMS\`):
- \`scoperom.bin\`, the image to burn: \`${sha(join(here, 'scoperom.bin'))}\`
- \`scoperom-fake.bin\`, emulator only, never burned: \`${sha(join(here, 'scoperom-fake.bin'))}\`

The machine: AC6502-EMULATOR (\`${EMULATOR}\`), headless, the ACE with every card and a PICO9918, no cart, at 2 MHz and at
1 MHz. ${same ? 'Every count below is the same at both clocks.' : '**The counts differ between the clocks.**'}

## The pulses on PA0 (J10 pin 4)

PA0 falls 12 cycles after the page byte's read in every case below. Each length runs from PA0's falling write to its
rising write.

${table}

The watcher's thresholds sit halfway between neighbouring lengths.

## The checks
${out.join('\n')}

## What this does not show

- The board's own cycle counts. The emulator counts the W65C02S's cycles as its datasheet gives them; the board's traces
  check them, from L1's first captures (RAMSOAK \`NOTES.md\` item 37 makes the same caveat).
- The crash handler (\`stz $9401\`, then \`STP\`) isn't run here; \`imagecheck.mjs\` checks its bytes.
- The NMI pulse was run by setting PC to the handler, not by a real NMI: the entry sequence isn't part of the pulse.
`
writeFileSync(join(here, 'PROOF.md'), doc)
console.log(doc)
process.exit(failures ? 1 : 0)
