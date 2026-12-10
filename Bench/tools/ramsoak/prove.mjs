#!/usr/bin/env node
// prove.mjs: RAMSOAK.md's proof in the emulator, before the burn (In the emulator, before the burn, cases 1-8), and
// a few more cases for the parts of the ROM those don't reach.
//
//   ./build.sh && node prove.mjs           every case, both images; writes proof/ and PROOF.md
//   node prove.mjs 2a 8                    only those cases (PROOF.md is left alone)
//
// It runs AC6502-EMULATOR headless on the exact image to be burned and injects each misread through the debug
// protocol: stop at the one instruction that reads the byte, write the wrong byte, step that instruction, write the
// right byte back. The cell is then right and the read was wrong, as in the records. Each case is judged from
// screen.text against a model of the screen worked out here, from the image's bytes and the injection alone, not
// from the soak's code.
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { EMULATOR, RUN_ARGS, readLabels, startEmulator } from './emu.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = join(HERE, 'proof')
const IMAGES = {
  bios: { file: 'ramsoak.bin', lbl: 'build/ramsoak.lbl', title: 'RAMSOAK 1 ' },
  pages: { file: 'ramsoak-pages.bin', lbl: 'build/ramsoak-pages.lbl', title: 'RAMSOAK 1P' },
}
const FREQ = 2_000_000

const h = (n, w) => n.toString(16).toUpperCase().padStart(w, '0')
const pad = (s) => s.padEnd(40, ' ')
const BEAT = ['|', '/', '-', '\\']

class Image {
  constructor(name) {
    const spec = IMAGES[name]
    this.name = name
    this.file = spec.file
    this.path = join(HERE, spec.file)
    this.title = spec.title
    this.bytes = readFileSync(this.path)
    this.sha256 = createHash('sha256').update(this.bytes).digest('hex')
    this.L = readLabels(join(HERE, spec.lbl))
    let s = 0
    for (let a = 0xA000; a <= 0xFFFF; a++) s += this.rom(a)
    this.sum = s & 0xFFFF
  }
  rom(a) { return this.bytes[a - 0x8000] }
  // Every page bit whose flip names another page of the table ($C0-$FF) holding `got` at offset y.
  explain(page, y, got) {
    let m = 0
    for (let b = 0; b < 8; b++) {
      const q = page ^ (1 << b)
      if (q >= 0xC0 && this.rom(q * 256 + y) === got) m |= 1 << b
    }
    return m
  }
  // The first offset from `from` at which reading `page` as page ^ bit shows, and that bit alone explains it.
  pickY(page, bit, from = 0) {
    for (let y = from; y < 256; y++) {
      const gt = this.rom((page ^ bit) * 256 + y)
      if (gt !== this.rom(page * 256 + y) && this.explain(page, y, gt) === bit) return y
    }
    throw new Error(`no offset on page ${h(page, 2)} for bit ${h(bit, 2)}`)
  }
}

// The screen as RAMSOAK.md lays it out, kept from what was injected.
class Model {
  constructor(img) {
    this.title = img.title
    this.s1 = img.sum
    this.s2 = img.sum
    this.ram = 'OK'
    this.pass = 0
    this.lines = []
    this.cnt = { RR: 0, ZP: 0, ST: 0, SM: 0, CD: 0 }
    this.set = Array(8).fill(0)              // [0] is D7
    this.clr = Array(8).fill(0)
    this.nmi = 0
    this.crash = ''
  }
  get misses() { return Math.min(this.lines.length, 0xFFFF) }
  add(e) {
    const n = Math.min(this.lines.length + 1, 0xFFFF)
    const body = e.sum
      ? `${e.t} ${h(e.addr, 4)} ${h(e.ex16, 4)} ${h(e.gt16, 4)}  `
      : `${e.t} ${h(e.addr, 4)} ${h(e.ex, 2)} ${h(e.gt, 2)} ${typeof e.xr === 'string' ? e.xr : h(e.xr, 2)} ${e.bf}`
    const line = `${h(n, 4)} ${body} ${h(this.pass, 6)}`
    this.lines.push(line)
    if (e.t in this.cnt) this.cnt[e.t] = Math.min(this.cnt[e.t] + 1, e.t === 'SM' || e.t === 'CD' ? 0xFF : 0xFFFF)
    for (let b = 0; b < 8; b++) {
      if ((e.set ?? 0) & (1 << b)) this.set[7 - b] = Math.min(this.set[7 - b] + 1, 0xFF)
      if ((e.clr ?? 0) & (1 << b)) this.clr[7 - b] = Math.min(this.clr[7 - b] + 1, 0xFF)
    }
    return line
  }
  render() {
    const r = Array(24).fill('')
    r[0] = `${this.title} SUM ${h(this.s1, 4)} ${h(this.s2, 4)}  RAM ${this.ram}`
    r[1] = `PASS ${h(this.pass, 6)}  MISS ${h(this.misses, 4)}  NMI ${h(this.nmi, 2)}  ${BEAT[this.pass & 3]}`
    const c = this.cnt
    r[2] = `RR ${h(c.RR, 4)} ZP ${h(c.ZP, 4)} ST ${h(c.ST, 4)} SM ${h(c.SM, 2)} CD ${h(c.CD, 2)}`
    r[3] = `0>1  ${this.set.map((v) => h(v, 2)).join(' ')}   D7..D0`
    r[4] = `1>0  ${this.clr.map((v) => h(v, 2)).join(' ')}   D7..D0`
    r[5] = '#    T  ADDR EX GT XR BF PASS'
    for (let i = 0; i < 16; i++) r[6 + i] = this.lines[i] ?? ''
    r[22] = this.lines.length > 16 ? 'LAST ' + this.lines[this.lines.length - 1] : ''
    r[23] = this.crash
    return r.map(pad)
  }
}

// ---- Driving the machine ------------------------------------------------------------------------------------------
async function boot(emu, img) {
  await emu.call('session.reset', { cold: true })
  return emu.runTo(img.L.PassLoop)
}

async function nextPass(emu, img, m, n = 1) {
  const w = await emu.runTo(img.L.PassLoop, n)
  m.pass = Math.min(m.pass + n, 0xFFFFFF)
  return w
}

// Step the instruction the machine is stopped at, with the byte at `address` (space `space`) reading `wrong`.
async function misread(emu, address, wrong, space = 'cpu') {
  const [right] = await emu.read(address, 1, space)
  await emu.write(address, [wrong], space)
  await emu.call('exec.step')
  await emu.write(address, [right], space)
  return right
}

const RR_CONDITION = (page, y) => `[$39AE] == $${h(page, 2)} && Y == $${h(y, 2)}`

// ROMREADS: the pointer's high byte ($3C) read as `alt` by the lda, or by the cmp.
async function injectRR(emu, img, m, page, alt, y, at = 'lda') {
  await emu.runToWhen(at === 'cmp' ? img.L.RomReadsCmp : img.L.RomReadsLda, RR_CONDITION(page, y))
  await misread(emu, 0x3C, alt)
  const ex = img.rom(page * 256 + y)
  if (at === 'cmp') return m.add({ t: 'RR', addr: page * 256 + y, ex, gt: ex, xr: '--', bf: '00' })
  const gt = img.rom(alt * 256 + y)
  const xr = img.explain(page, y, gt)
  const single = xr !== 0 && (xr & (xr - 1)) === 0
  return m.add({ t: 'RR', addr: page * 256 + y, ex, gt, xr: xr === 0 ? '??' : xr, bf: '00',
    set: single && !(page & xr) ? xr : 0, clr: single && (page & xr) ? xr : 0 })
}

// ZPREAD: the read-back of value v, in the cell that is `k` from the block's end, read as `wrong`.
async function injectZP(emu, img, m, v, wrong, k = 9) {
  await emu.runToWhen(img.L.ZpReadBack, `[$F1] == $${h(v, 2)} && [$F2] == $${h(k, 2)}`)
  const [cell] = await emu.read(0xF8)
  const right = await misread(emu, cell, wrong)
  if (right !== v) throw new Error(`ZP cell ${h(cell, 2)} held ${h(right, 2)}, not ${h(v, 2)}`)
  return m.add({ t: 'ZP', addr: cell, ex: v, gt: wrong, xr: v ^ wrong, bf: '00', set: wrong & ~v, clr: v & ~wrong })
}

// STACK: in the round whose first value is r, the pull of `slot` reads `wrong`.
const PULL_SIZE = (j) => (j % 3 === 0 ? 4 : 5)   // pla/sta, or plx-txa/sta and ply-tya/sta
async function injectST(emu, img, m, r, slot, wrong) {
  let pc = img.L.StackPulls
  for (let j = 15; j > slot; j--) pc += PULL_SIZE(j)
  await emu.runToWhen(pc, `[$F1] == $${h(r, 2)}`)
  const addr = 0x100 + (((await emu.regs()).SP + 1) & 0xFF)
  const right = await misread(emu, addr, wrong)
  if (right !== r + slot) throw new Error(`stack ${h(addr, 4)} held ${h(right, 2)}, not ${h(r + slot, 2)}`)
  const ex = r + slot
  return m.add({ t: 'ST', addr, ex, gt: wrong, xr: ex ^ wrong, bf: '--', set: wrong & ~ex, clr: ex & ~wrong })
}

// An NMI taken where the machine is stopped, as the 65C02 takes one: PC and P pushed, I set, D clear, PC from $FFFA.
async function nmi(emu) {
  const r = await emu.regs()
  const [lo, hi] = await emu.read(0xFFFA, 2)
  const sp = r.SP
  await emu.write(0x100 + sp, [r.PC >> 8])
  await emu.write(0x100 + ((sp - 1) & 0xFF), [r.PC & 0xFF])
  await emu.write(0x100 + ((sp - 2) & 0xFF), [(r.P | 0x20) & ~0x10])
  await emu.call('reg.set', { SP: (sp - 3) & 0xFF, P: (r.P | 0x04) & ~0x08, PC: lo | (hi << 8) })
}

async function judge(emu, m) {
  const got = await emu.screen()
  const want = m.render()
  const diffs = []
  for (let i = 0; i < 24; i++) if (got[i] !== want[i]) diffs.push({ row: i, want: want[i].trimEnd(), got: got[i].trimEnd() })
  return { got, want, diffs }
}

async function romIntact(emu, img) {
  const rom = Buffer.from(await emu.read(0, 0x8000, 'rom'))
  return rom.equals(img.bytes)
}

// screen.png is the last complete frame, which can be a frame behind VRAM. Run two frames' worth of cycles (a frame is
// 2,000,000 / 60 cycles) and take it then, with the screen's text read on both sides to show nothing moved.
const TWO_FRAMES = 70000
async function picture(emu) {
  const before = await emu.screen()
  await emu.call('exec.runCycles', { cycles: TWO_FRAMES })
  const png = await emu.png()
  const after = await emu.screen()
  return { png, screen: after, still: before.every((l, i) => l === after[i]) }
}

// A small seeded generator, so the random power-on contents are the same every run.
function random(seed) {
  let x = seed >>> 0
  return () => { x ^= x << 13; x >>>= 0; x ^= x >> 17; x ^= x << 5; x >>>= 0; return x & 0xFF }
}

// ---- The cases ---------------------------------------------------------------------------------------------------
// Each returns { injected, expected, got, extra: [...] } and may throw; `ok` is the screen matching the model in full,
// at every check the case makes, and every extra assertion.
const CASES = []
const def = (id, image, title, run) => CASES.push({ id, image, title, run })

const timing = {}

async function clean(emu, img, id) {
  const m = new Model(img)
  const checks = []
  const w0 = await boot(emu, img)
  timing[id] = { boot: w0.cycles }
  checks.push(['boot screen', await judge(emu, m)])
  const per = []
  const beats = []
  let c = w0.cycles
  for (let i = 0; i < 20; i++) {
    const w = await nextPass(emu, img, m)
    per.push(w.cycles - c)
    c = w.cycles
    const j = await judge(emu, m)
    beats.push(j.got[1].slice(5, 11) + ' ' + j.got[1][32])
    checks.push([`pass ${m.pass}`, j])
  }
  while (m.pass < 1000) {
    await nextPass(emu, img, m, 98)
    checks.push([`pass ${m.pass}`, await judge(emu, m)])
  }
  const w = await emu.call('exec.state')
  const total = w.cycles - w0.cycles
  Object.assign(timing[id], { passes: 1000, total, perPass: total / 1000, min: Math.min(...per), max: Math.max(...per), beats })
  return { m, checks }
}

def('1', 'bios', 'Clean, 1,000 passes', async (emu, img) => {
  const { m, checks } = await clean(emu, img, '1')
  const t = timing['1']
  return {
    m, checks,
    injected: 'nothing',
    expected: `MISS 0000, both sums ${h(img.sum, 4)}, RAM OK, PASS 0003E8, the heartbeat turning`,
    extra: [[`heartbeat over passes 1-20: ${t.beats.slice(0, 8).join(', ')} ...`, t.beats.every((b, i) => b === `${h(i + 1, 6)} ${BEAT[(i + 1) & 3]}`)]],
  }
})

def('1r', 'bios', 'Clean, from random RAM and VRAM', async (emu, img) => {
  // The emulator clears RAM and VRAM at a cold reset; the board's SRAM and the card's VRAM come up holding anything.
  const m = new Model(img)
  await emu.call('session.reset', { cold: true })
  const rnd = random(0xACE1)
  const fill = async (space, from, to) => {
    for (let a = from; a < to; a += 4096) await emu.write(a, Array.from({ length: Math.min(4096, to - a) }, rnd), space)
  }
  await fill('cpu', 0x0000, 0x8000)
  await fill('vram', 0x0000, 0x0800)                      // all but the font ($0800) and the palette ($FC00)
  await fill('vram', 0x1000, 0xFC00)
  await fill('vram', 0xFE00, 0x10000)
  await emu.runTo(img.L.PassLoop)
  const checks = [['boot screen', await judge(emu, m)]]
  await nextPass(emu, img, m, 100)
  checks.push(['pass 100', await judge(emu, m)])
  return { m, checks, injected: 'after the reset, RAM and VRAM (but the font and the palette) filled with seeded random bytes', expected: 'the clean screen: MISS 0000, RAM OK; PASS 000064 after 100 passes' }
})

def('2a', 'bios', 'ROMREADS lda, page $DB read as $FB', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const y = img.pickY(0xDB, 0x20, 0x20)
  const line = await injectRR(emu, img, m, 0xDB, 0xFB, y)
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', await judge(emu, m)]], injected: `$3C read as $FB by the lda at $09B3, page $DB, Y = $${h(y, 2)}`, expected: `row 6: ${line}; 0>1 D5 01` }
})

def('2b', 'bios', 'ROMREADS lda, page $EB read as $FB (D4)', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const y = img.pickY(0xEB, 0x10, 0x20)
  const line = await injectRR(emu, img, m, 0xEB, 0xFB, y)
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', await judge(emu, m)]], injected: `$3C read as $FB by the lda, page $EB, Y = $${h(y, 2)}`, expected: `row 6: ${line}; 0>1 D4 01` }
})

def('3', 'bios', 'ROMREADS cmp misread', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const y = img.pickY(0xDB, 0x20, 0x20)
  const line = await injectRR(emu, img, m, 0xDB, 0xFB, y, 'cmp')
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', await judge(emu, m)]], injected: `$3C read as $FB by the cmp at $09B5, page $DB, Y = $${h(y, 2)}`, expected: `row 6: ${line}; no bit counted` }
})

def('4', 'bios', 'ZPREAD read-back, $DB read as $FB', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  await nextPass(emu, img, m, 3)                          // block 3, $32-$41
  const line = await injectZP(emu, img, m, 0xDB, 0xFB, 12) // its fifth cell, $36
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', await judge(emu, m)]], injected: 'cell $36 read as $FB by lda ($F8) while it held $DB', expected: `row 6: ${line}; no SM miss` }
})

def('5', 'bios', 'A CLC in ZPREAD\'s sum fetched as SEC', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  await emu.runToWhen(img.L.ZpSum, '[$F1] == $40 && [$F2] == $09')
  const right = await misread(emu, img.L.ZpSum, 0x38)
  if (right !== 0x18) throw new Error(`ZpSum holds ${h(right, 2)}, not CLC`)
  let a = 0, b = 0
  for (let v = 0; v < 256; v++) for (let k = 16; k >= 1; k--) { a = (a + v + (v === 0x40 && k === 9 ? 1 : 0)) & 0xFF; b = (b + a) & 0xFF }
  const line = m.add({ t: 'SM', sum: true, addr: 0x3980, ex16: 0x0000, gt16: (b << 8) | a })
  await nextPass(emu, img, m)
  const j1 = await judge(emu, m)
  await nextPass(emu, img, m)                             // the kernel was put back: no CD, no second SM
  return { m, checks: [['after the pass', j1], ['a pass later', await judge(emu, m)]], injected: 'the CLC at ZpSum fetched as SEC once (value $40, cell 8 of 16)', expected: `row 6: ${line}; nothing more a pass later` }
})

def('6a', 'bios', 'STACK: a pulled value', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const line = await injectST(emu, img, m, 0x30, 15, 0x3B)
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', await judge(emu, m)]], injected: 'the PLA of slot 15 in round $30 read $3B for $3F', expected: `row 6: ${line}; 1>0 D2 01` }
})

def('6b', 'bios', 'RS: a ROM byte misread in the first boot sum', async (emu, img) => {
  const m = new Model(img)
  await emu.call('session.reset', { cold: true })
  await emu.runToWhen(img.L.RsRead, 'X == 0 && [$F9] == $C3 && Y == $10')
  const orig = img.rom(0xC310)
  const right = await misread(emu, 0xC310 - 0x8000, orig ^ 0x01, 'rom')
  if (right !== orig) throw new Error('the ROM space is not the image')
  await emu.runTo(img.L.PassLoop)
  m.s1 = (img.sum + (orig ^ 0x01) - orig) & 0xFFFF
  const line = m.add({ t: 'RS', sum: true, addr: 0xA000, ex16: m.s1, gt16: m.s2 })
  return { m, checks: [['at the first pass', await judge(emu, m)]], injected: `$C310 read as $${h(orig ^ 1, 2)} for $${h(orig, 2)} by the first sum`, expected: `row 0 sums ${h(m.s1, 4)} ${h(m.s2, 4)}; row 6: ${line}` }
})

def('6c', 'bios', 'CD: a kernel byte changed between passes', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  await nextPass(emu, img, m, 2)
  const ex = img.rom(0xA100)
  await emu.write(0x0800, [ex ^ 0x40])                    // stopped at PassLoop: between passes
  const line = m.add({ t: 'CD', addr: 0x0800, ex, gt: ex ^ 0x40, xr: 0x40, bf: '--', set: (ex ^ 0x40) & ~ex, clr: ex & ~(ex ^ 0x40) })
  await nextPass(emu, img, m)
  const j1 = await judge(emu, m)
  const [now] = await emu.read(0x0800)
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', j1], ['a pass later', await judge(emu, m)]], injected: `RAM $0800 written $${h(ex ^ 0x40, 2)} (master $${h(ex, 2)}) at PassLoop`, expected: `row 6: ${line}; the copy put back`, extra: [[`$0800 after the pass: $${h(now, 2)}`, now === ex]] }
})

def('7', 'bios', 'PC to a $00 byte', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const { P } = await emu.regs()
  await emu.call('reg.set', { PC: 0xA000 })
  const w = await emu.runTo(img.L.CrashStop)              // the handler's STP, not yet run
  const stoppedAt = w.registers.PC
  m.crash = `BRK AT A000 P=${h(P | 0x30, 2)}`
  // A STP ends a headless run, so the screen, the PNG and the ROM are taken here, before it. For the PNG the frames
  // have to catch up: the STP byte reads as NOP (a ROM-space write) while two frames go by, the CPU going round the
  // NOP and the BRA after it, then it is put back and the machine run onto the real STP.
  const checks = [['at the STP', await judge(emu, m)]]
  await emu.write(img.L.CrashStop - 0x8000, [0xEA], 'rom')
  const pic = await picture(emu)
  await emu.write(img.L.CrashStop - 0x8000, [0xDB], 'rom')
  if ((await emu.regs()).PC !== img.L.CrashStop) await emu.runTo(img.L.CrashStop)   // from the BRA, one instruction
  const { screen, png } = pic
  checks.push(['after two frames', await judge(emu, m)])
  const romOk = await romIntact(emu, img)
  const s = await emu.call('exec.step')
  const stop = s.stop ? `${s.stop.kind}${s.stop.detail ? ' ' + s.stop.detail : ''}` : 'none'
  return {
    m, checks, screen, png, romOk,
    injected: 'PC set to $A000 at PassLoop',
    expected: `row 23: ${m.crash}; the emulator stops on stp`,
    extra: [[`the handler reached its STP at $${h(stoppedAt, 4)}`, stoppedAt === img.L.CrashStop], [`the emulator's stop: ${stop}`, stop === 'trap stp']],
  }
})

def('8', 'bios', '25 misses: the static screen', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const y = (p, b, from = 0) => img.pickY(p, b, from)
  const plan = [
    ['RR', 0xDB, 0xFB, y(0xDB, 0x20, 0x20)], ['ZP', 0xDB, 0xFB], ['ST', 0x30, 15, 0x3B],
    ['RR', 0xD7, 0xF7, y(0xD7, 0x20)], ['ZP', 0xD7, 0xF7], ['ST', 0x50, 7, 0xD7],
    ['RR', 0xCF, 0xEF, y(0xCF, 0x20)], ['ZP', 0xDF, 0xFF], ['ST', 0xA0, 0, 0xA1],
    ['RR', 0xEB, 0xFB, y(0xEB, 0x10)], ['ZP', 0xFF, 0xDF], ['ST', 0xF0, 10, 0xBA],
    ['RR', 0xE3, 0xF3, y(0xE3, 0x10)], ['ZP', 0x01, 0x00], ['ST', 0x00, 3, 0x13],
    ['RR', 0xCF, 0xDF, y(0xCF, 0x10)], ['ZP', 0x80, 0xC0], ['ST', 0x70, 12, 0x74],
    ['RR', 0xFB, 0xDB, y(0xFB, 0x20)], ['ZP', 0x55, 0x57], ['ST', 0xC0, 5, 0x45],
    ['RR', 0xDB, 0xFB, y(0xDB, 0x20, 0x80)], ['ZP', 0xAA, 0x2A], ['ST', 0x10, 1, 0x19],
    ['ZP', 0xDB, 0xFB],
  ]
  const checks = []
  let first16
  for (const [i, [t, a, b, c]] of plan.entries()) {
    if (t === 'RR') await injectRR(emu, img, m, a, b, c)
    else if (t === 'ZP') await injectZP(emu, img, m, a, b)
    else await injectST(emu, img, m, a, b, c)
    await nextPass(emu, img, m)
    const j = await judge(emu, m)
    checks.push([`after miss ${i + 1}`, j])
    if (i === 15) first16 = j.got.slice(6, 22)
  }
  const got = await emu.screen()
  const hexAt = (row, col, w) => parseInt(got[row].slice(col, col + w), 16)
  const byTest = hexAt(2, 3, 4) + hexAt(2, 11, 4) + hexAt(2, 19, 4) + hexAt(2, 27, 2) + hexAt(2, 33, 2)
  let bits = 0
  for (let i = 0; i < 8; i++) bits += hexAt(3, 5 + 3 * i, 2) + hexAt(4, 5 + 3 * i, 2)
  return {
    m, checks,
    injected: '9 ZP, 8 RR and 8 ST misreads, one bit each, one a pass',
    expected: 'rows 6-21 the first 16, unchanged; row 22 LAST and the 25th; MISS 0019; rows 2-4 add to 25',
    extra: [
      ['rows 6-21 unchanged from miss 16 to miss 25', first16.every((l, i) => l === got[6 + i])],
      [`row 22: ${got[22].trimEnd()}`, got[22] === pad('LAST ' + m.lines[24])],
      [`MISS ${got[1].slice(18, 22)}`, got[1].slice(18, 22) === '0019'],
      [`row 2 adds to ${byTest}`, byTest === 25],
      [`rows 3-4 add to ${bits}`, bits === 25],
    ],
  }
})

def('9', 'bios', 'NMI, mid-command on port A and mid-test', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  await nextPass(emu, img, m)
  await emu.runTo(img.L.VReadCmd)                         // port A's command half written: PassDone's first read
  await nmi(emu)
  m.nmi++
  await emu.runTo(img.L.PassLoop)
  m.pass++
  const j1 = await judge(emu, m)
  await emu.runTo(img.L.ZpReadBack)
  await nmi(emu)
  m.nmi++
  await nextPass(emu, img, m)
  return { m, checks: [['NMI between the two halves of a port A command', j1], ['NMI in ZPREAD', await judge(emu, m)]], injected: 'an NMI entry at VReadCmd, then one at ZpReadBack', expected: 'NMI 01, then 02; every count and line as before' }
})

def('10', 'bios', 'Counts stop at all F', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const ascii = (s) => [...s].map((ch) => ch.charCodeAt(0))
  await emu.write(40 + 5, ascii('FFFFFE'), 'vram')        // PASS, through the debugger
  await emu.write(40 + 28, ascii('FE'), 'vram')           // NMI
  m.pass = 0xFFFFFE
  m.nmi = 0xFE
  const checks = []
  for (let i = 0; i < 3; i++) {
    await emu.runTo(img.L.ZpReadBack)
    await nmi(emu)
    m.nmi = Math.min(m.nmi + 1, 0xFF)
    await nextPass(emu, img, m)
    checks.push([`pass ${i + 1} after FFFFFE`, await judge(emu, m)])
  }
  return { m, checks, injected: 'PASS set to FFFFFE and NMI to FE in VRAM; three passes, an NMI in each', expected: 'PASS FFFFFF and NMI FF, and they stay' }
})

def('p1', 'pages', 'Pages ROM: clean, 1,000 passes', async (emu, img) => {
  const { m, checks } = await clean(emu, img, 'p1')
  return { m, checks, injected: 'nothing', expected: `MISS 0000, both sums ${h(img.sum, 4)}, RAM OK, PASS 0003E8` }
})

def('p2', 'pages', 'Pages ROM: ROMREADS lda, page $DB read as $FB', async (emu, img) => {
  const m = new Model(img)
  await boot(emu, img)
  const line = await injectRR(emu, img, m, 0xDB, 0xFB, 0x20)
  await nextPass(emu, img, m)
  return { m, checks: [['after the pass', await judge(emu, m)]], injected: '$3C read as $FB by the lda, page $DB, Y = $20', expected: `row 6: ${line}` }
})

// ---- Running them ------------------------------------------------------------------------------------------------
const only = process.argv.slice(2)
const chosen = only.length ? CASES.filter((c) => only.includes(c.id)) : CASES
mkdirSync(OUT, { recursive: true })
const results = []
const images = {}
for (const c of chosen) {                                 // each case on an emulator of its own
  const img = (images[c.image] ??= new Image(c.image))
  const emu = await startEmulator(img.path)
  let r, info, screen, png, romOk
  try {
    info = await emu.call('session.info')
    try {
      r = await c.run(emu, img)
    } catch (e) {
      r = { injected: '', expected: '', checks: [], extra: [[`threw: ${e.message}`, false]] }
    }
    if (r.png) {
      screen = r.screen
      png = r.png
    } else {
      const pic = await picture(emu)
      screen = pic.screen
      png = pic.png
      ;(r.extra ??= []).push(['the screen stayed put while the PNG frame was drawn', pic.still])
    }
    romOk = r.romOk ?? await romIntact(emu, img)
  } finally {
    await emu.stop()
  }
  const extra = r.extra ?? []
  extra.push(['the ROM in the emulator is the image, byte for byte', romOk])
  const bad = r.checks.filter(([, j]) => j.diffs.length)
  const ok = r.checks.length > 0 && !bad.length && extra.every(([, pass]) => pass)
  writeFileSync(join(OUT, `case-${c.id}.txt`), screen.map((l) => l.trimEnd()).join('\n') + '\n')
  writeFileSync(join(OUT, `case-${c.id}.png`), png)
  const got = bad.length
    ? bad.map(([what, j]) => `${what}: ` + j.diffs.map((d) => `row ${d.row} "${d.got}" (wanted "${d.want}")`).join('; ')).join(' / ')
    : `screen as the model at ${r.checks.length} check${r.checks.length === 1 ? '' : 's'}`
  results.push({ id: c.id, image: c.image, file: img.file, sha256: img.sha256, title: c.title, injected: r.injected, expected: r.expected, got, extra, ok, info })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.id.padEnd(3)} ${c.title}`)
  if (!ok) {
    for (const [what, j] of bad) for (const d of j.diffs) console.log(`      ${what}, row ${d.row}:\n        got  "${d.got}"\n        want "${d.want}"`)
    for (const [what, pass] of extra) if (!pass) console.log(`      ${what}`)
  }
}
writeFileSync(join(OUT, 'results.json'), JSON.stringify({ timing, results }, null, 2) + '\n')

if (!only.length) writePROOF(results)
process.exit(results.every((r) => r.ok) ? 0 : 1)

function writePROOF(results) {
  const esc = (s) => String(s).replace(/\\/g, '\\\\').replace(/\|/g, '\\|')
  const emuHead = execFileSync('git', ['-C', EMULATOR, 'rev-parse', '--short', 'HEAD']).toString().trim()
  const info = results[0].info
  const t1 = timing['1']
  const tp = timing.p1
  const sec = (c) => (c / FREQ).toFixed(3)
  const imgs = Object.values(Object.fromEntries(results.map((r) => [r.file, r])))
  const rows = results.map((r) => `| ${r.id} | ${r.file} | ${esc(r.title)}: ${esc(r.injected)} | ${esc(r.expected)} | ${esc(r.got)}${r.extra.length ? '; ' + r.extra.map(([w, p]) => `${esc(w)} (${p ? 'yes' : 'NO'})`).join('; ') : ''} | ${r.ok ? 'pass' : '**FAIL**'} |`)
  const md = `# RAMSOAK: the proof in the emulator

Generated by \`prove.mjs\` on ${new Date().toISOString().slice(0, 10)}. Cases 1 to 8 are RAMSOAK.md's, from *In the emulator,
before the burn*. Cases 1r, 9, 10, p1 and p2 reach what those eight don't: RAM and VRAM holding anything at power-on,
the NMI handler, counts at their limit, and the pages ROM. **${results.filter((r) => r.ok).length} of ${results.length} cases pass.**

## The images

| Image | SHA-256 | Sum of \`$A000\`–\`$FFFF\` (row 0 shows it twice) |
|---|---|---|
${imgs.map((r) => `| \`${r.file}\` | \`${r.sha256}\` | \`${h(new Image(r.image).sum, 4)}\` |`).join('\n')}

\`ramsoak.bin\` is the image to burn. \`ramsoak-pages.bin\` is the second ROM, kept for later (decision 7).

## The machine

AC6502-EMULATOR ${info.version} (\`${emuHead}\`), run as:

\`\`\`sh
6502 run ${RUN_ARGS.join(' ')} --rom <image> --debug --pause
\`\`\`

That is the target's slots: every card but the video card left out, a PICOVDP in IO8, at ${info.frequency / 1e6} MHz.
Each case runs on an emulator of its own, from a cold reset. The emulator loads the image file itself; after every case
its ROM space is read back and compared with the file, byte for byte.

## How each misread is put in

Through the debug protocol only, on the image above: a breakpoint stops the machine at the one instruction that reads
the byte, the byte is written wrong, that one instruction is stepped, and the byte is written right again. The cell is
then right and the read was wrong, as in the records. The emulator never shows the fault itself (A2), so this proves
detection and display only.

Each case is judged from \`screen.text\`: the whole screen, all 24 rows, against a model of the screen that
\`prove.mjs\` keeps from the image's bytes and what it injected, not from the soak's code. Each check counted below is a
full match. The text and a PNG of each case's last screen are in \`proof/\`. The emulator's PNG is the last complete
frame, which can be a frame behind VRAM, so each is taken after two more frames' worth of cycles, with the text read
on both sides to show nothing moved. Case 7's machine stops for good at its STP, which ends a headless run, so its STP
byte reads as a NOP (a ROM-space write, put back before the STP is run) while the two frames go by.

A negative control, run once and not kept: two copies of the source, each with one fault put in (row 22 taking miss
16, and the RR handler not trying D5), built and run through cases 2a and 8. Both failed, at the rows the faults
touch.

The model shares only the rules RAMSOAK.md and NOTES.md set: the line's layout, the order of the rows, what the bit
counts count, and, for RR, trying only the page bits that keep the page within \`$C0\`–\`$FF\` (NOTES.md, item 19).

## Results

| Case | Image | Injected | Expected | Got | Result |
|---|---|---|---|---|---|
${rows.join('\n')}

## Time per pass

At 2 MHz, from the emulator's cycle count:

| Image | Cycles from reset to the first pass | Cycles per pass, over 1,000 | Fewest and most in one pass, passes 1–20 | Time per pass at 2 MHz |
|---|---|---|---|---|
| \`ramsoak.bin\` | ${t1.boot.toLocaleString('en-US')} (${sec(t1.boot)} s) | ${t1.perPass.toLocaleString('en-US')} | ${t1.min.toLocaleString('en-US')}–${t1.max.toLocaleString('en-US')} | ${sec(t1.perPass)} s |
| \`ramsoak-pages.bin\` | ${tp.boot.toLocaleString('en-US')} (${sec(tp.boot)} s) | ${tp.perPass.toLocaleString('en-US')} | ${tp.min.toLocaleString('en-US')}–${tp.max.toLocaleString('en-US')} | ${sec(tp.perPass)} s |

So an hour is about ${Math.round(3600 / (t1.perPass / FREQ)).toLocaleString('en-US')} passes (\`${h(Math.round(3600 / (t1.perPass / FREQ)), 6)}\` on the screen), and 8 hours
about ${Math.round(8 * 3600 / (t1.perPass / FREQ)).toLocaleString('en-US')} (\`${h(Math.round(8 * 3600 / (t1.perPass / FREQ)), 6)}\`). *Inference:* the board takes the same number of cycles, if
the emulator counts each instruction's cycles as the W65C02S does. RAMSOAK.md's estimate was 450,000 cycles a pass.
Passes differ by up to ${t1.max - t1.min} cycles, from the carries when PASS goes up.

The pass count and the heartbeat over passes 1 to 20:
${t1.beats.map((b) => `\`${b}\``).join(', ')}.

## To rerun

\`\`\`sh
cd Bench/tools/ramsoak
./build.sh          # both images, their checks, SHA256SUMS
node prove.mjs      # every case; rewrites proof/ and this file
node prove.mjs 2a 8 # some cases; this file is left alone
\`\`\`

It needs ca65 and ld65, Node 22 or later, and a built AC6502-EMULATOR checkout (\`npm run build:cli\`) at
\`${EMULATOR}\`, or elsewhere through \`RAMSOAK_EMULATOR\`. It starts its own headless emulator on a loopback port, with
its own session directory, and opens no serial device.
`
  writeFileSync(join(HERE, 'PROOF.md'), md)
}
