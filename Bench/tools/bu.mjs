#!/usr/bin/env node
// buildup/bu.mjs: the build-up's host tool (BUILDUP.md; checker/DESIGN.md), for checker version BU2.
//
//   node bu.mjs build                     assemble checker-A.prg and checker-B.prg (2,048 passes); BUILD.json
//   node bu.mjs oracle                    the expected results of A and B from AC6502-EMULATOR: every part fitted,
//                                         and again with the 1 MB cart loading the checker over XMODEM
//   node bu.mjs prove                     the proof: every injected fault caught and classified; PROOF.json
//   node bu.mjs sweep                     FLOW-ROM: each 0 bit of each pad's high byte in one pass read as 1;
//                                         SWEEP.json
//   node bu.mjs run STEP A|B [--label TEXT] [--hw HH] [--cart]
//                                         one run on the ACE (ACE_PORT, or the first /dev/cu.usbserial-*)
//   node bu.mjs check FILE STEP A|B [--hw HH] [--cart] [--save]
//                                         check a saved run's raw text, as `run` does; --save writes its summary.json
//   node bu.mjs close STEP --start V --end V [--note TEXT]
//                                         the step's verdict from its last valid run of each seed; a STEPS.md row
//   node bu.mjs freeze                    write checker/build/FROZEN.json (every hash the runs depend on) and print
//                                         BUILDUP.md's *Frozen* section; from then on, run and close refuse to work
//                                         if any of those files has changed
//
// STEP is -1 to 10 (BUILDUP.md, *The steps*), which fixes the hardware the BIOS must find and whether the cart is
// in. Any other label (an A/B/A run, a part on the base alone) needs --hw, and --cart if the cart is in.
//
// A run is checked against the rules fixed in BUILDUP.md before any result is read. It is INVALID, and repeated,
// when it can't be counted: the wrong program, seed or passes, hardware that isn't the step's, the wrong ROM, or a
// stop outside FLOW-ROM that left nothing behind. Once the program is confirmed, anything else that goes wrong is
// the machine's, and the run FAILS: a mismatch, a sum or chance count that isn't the oracle's, a changed program,
// damaged output, or a crash.

import { execFileSync, spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { appendFileSync, copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const CHECKER = join(HERE, 'checker')
const BUILD = join(CHECKER, 'build')
const LOGS = join(HERE, 'logs')
const STEPS_MD = join(HERE, 'STEPS.md')
const REPOS = join(HERE, '..', '..', '..')   // the folder holding the AC6502 repositories
const MACHINE = join(REPOS, 'AC6502-PICOVDP', 'tests', 'machine')
const ACE_LIB = join(REPOS, 'AC6502-PICOVDP', 'tools', 'lib', 'ace.mjs')
const EMU_DIR = join(REPOS, 'AC6502-EMULATOR')
const EMU = join(EMU_DIR, 'bin', '6502')
const BIOS = join(BUILD, 'bios-2.2.0.bin')
const BIOS_MD5 = '4f3e45bdfc9fb5508144fcc3df0c969d'
const CART = join(BUILD, 'CartReads-1M.crt')                 // the loader cart (archive/p11/cart-reads), pinned
const CART_MD5 = '860f26f83bdfb2bda66ba7d2068555db'
const SEEDS = { A: 0xACE1, B: 0x5EED }
const PASSES = 2048
const BANNER = 'BU2'
const DONE = '\r\n!~21\r\n'
const NAMES = { 1: 'ROMREADS', 2: 'PTR-ROM', 3: 'PTR-RAM', 4: 'OPND-ROM', 5: 'OPND-RAM', 6: 'RMW', 7: 'WRITE',
  8: 'STACK', 9: 'FLOW-ROM', 10: 'VIA', 11: 'RTC', 12: 'CF', 13: 'VDP', 14: 'BANK' }
const DEVICE_BIT = { 10: 0x20, 11: 0x04, 12: 0x08, 13: 0x80, 14: 0x01 }  // the HW_PRESENT bit each device section needs
// BUILDUP.md, *The steps*: the hardware the BIOS must report (bit 0 banked RAM low, 1 high, 2 RTC, 3 CF, 4 serial,
// 5 VIA, 6 SID, 7 video) and the parts.
const STEPS = {
  '-1': { hw: 0xFF, cart: false, parts: 'the full machine as built, VGA cable in, no cart (the positive control)' },
  0: { hw: 0x10, cart: false, parts: 'the base: U1 U7 U8, U4 U10 Y1, X1 U5 J1, U11 U14 U16 U19, U17 and the RAM Patch, the J18 reset' },
  1: { hw: 0x10, cart: false, parts: 'the base + U6 (ATmega)' },
  2: { hw: 0x30, cart: false, parts: '+ U2 (VIA, W65C22N)' },
  3: { hw: 0x34, cart: false, parts: '+ U18 (RTC)' },
  4: { hw: 0x37, cart: false, parts: '+ U15, U21 and U22 (the banked RAM and its bank latches)' },
  5: { hw: 0x77, cart: false, parts: '+ U9 (ARMSID)' },
  6: { hw: 0x77, cart: false, parts: '+ the CF adapter in J21, no card' },
  7: { hw: 0x7F, cart: false, parts: '+ the CF card' },
  8: { hw: 0xFF, cart: false, parts: '+ U3 (PICO9918 PRO and its socket stack) and U20' },
  9: { hw: 0xFF, cart: false, parts: '+ the VGA cable' },
  10: { hw: 0xFF, cart: true, parts: '+ the 1 MB Flash Cart in J17 (CartReads-1M.crt)' }
}
const OPS = { 0xB1: 'LDA (zp),Y', 0xA1: 'LDA (zp,X)', 0xB2: 'LDA (zp)', 0xAD: 'LDA abs', 0xBD: 'LDA abs,X',
  0xB9: 'LDA abs,Y', 0xE6: 'INC zp', 0xC6: 'DEC zp', 0x06: 'ASL zp', 0x46: 'LSR zp', 0x26: 'ROL zp', 0x66: 'ROR zp',
  0x04: 'TSB zp', 0x14: 'TRB zp', 0xEE: 'INC abs', 0xCE: 'DEC abs', 0x0E: 'ASL abs', 0x4E: 'LSR abs', 0x2E: 'ROL abs',
  0x6E: 'ROR abs', 0x0C: 'TSB abs', 0x1C: 'TRB abs', 0x8D: 'STA abs', 0x9D: 'STA abs,X', 0x99: 'STA abs,Y',
  0x91: 'STA (zp),Y', 0x81: 'STA (zp,X)', 0x92: 'STA (zp)', 0x8E: 'STX abs', 0x8C: 'STY abs', 0x9C: 'STZ abs',
  0x9E: 'STZ abs,X', 0x85: 'STA zp', 0x95: 'STA zp,X', 0x86: 'STX zp', 0x96: 'STX zp,Y', 0x84: 'STY zp',
  0x94: 'STY zp,X', 0x64: 'STZ zp', 0x74: 'STZ zp,X', 0x48: 'PHA/PLA', 0x28: 'PHP/PLP', 0x20: 'JSR/RTS',
  0x60: 'RTS', 0x40: 'RTI', 0x6C: 'JMP (ind)', 0x7C: 'JMP (a,X)' }
const SHAPES = ['RTS', 'RTI', 'JMP (ind)', 'JSR', 'JMP (a,X)']

const hex = (n, w = 2) => n.toString(16).toUpperCase().padStart(w, '0')
const sum16 = (bytes) => { let s = 0; for (const b of bytes) s = (s + b) & 0xFFFF; return s }
const sum8 = (s) => { let t = 0; for (let i = 0; i < s.length; i++) t = (t + s.charCodeAt(i)) & 0xFF; return t }
const md5 = (buf) => createHash('md5').update(buf).digest('hex')
const sha256 = (file) => createHash('sha256').update(readFileSync(file)).digest('hex')
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms))

// The AES S-box, by its definition, as pads.py builds it: the RAM pattern at $4000-$7FFF is Sbox[offset ^ Sbox[page]]
// ^ K, with K the seed's low byte ^ $A5. It isn't linear, so a read from the wrong address and a wrong data bit come
// back as different values.
function aesSbox () {
  const rotl = (x, n) => ((x << n) | (x >> (8 - n))) & 0xFF
  const box = new Array(256).fill(0)
  let p = 1
  let q = 1
  do {
    p = (p ^ (p << 1) ^ (p & 0x80 ? 0x1B : 0)) & 0xFF
    q ^= q << 1
    q ^= q << 2
    q ^= q << 4
    q &= 0xFF
    if (q & 0x80) q ^= 0x09
    box[p] = q ^ rotl(q, 1) ^ rotl(q, 2) ^ rotl(q, 3) ^ rotl(q, 4) ^ 0x63
  } while (p !== 1)
  box[0] = 0x63
  return box
}
const SBOX = aesSbox()
const patternAt = (a, K) => (a >= 0x4000 && a < 0x8000) ? SBOX[(a & 0xFF) ^ SBOX[a >> 8]] ^ K : null

// ---- The images ---------------------------------------------------------------------------------------------------
function pinned (file, want) {
  const data = readFileSync(file)
  if (md5(data) !== want) throw new Error(`${file} is not the pinned image (md5 ${md5(data)}, want ${want})`)
  return data
}
const memo = {}
// $A000-$FFFF as the CPU reads it: the BIOS, or with the cart in, the cart's bank 0 at $C000 and its fixed bank (the
// first chip's last 8 KB) at $E000 (AC6502-EMULATOR core/Cart.ts, BankedCart).
function romView (cart) {
  const key = cart ? 'cart' : 'bios'
  if (!memo[key]) {
    const bios = pinned(BIOS, BIOS_MD5)
    const view = Uint8Array.from(bios.subarray(0x2000, 0x8000))
    if (cart) {
      const c = pinned(CART, CART_MD5)
      view.set(c.subarray(0, 0x2000), 0x2000)
      view.set(c.subarray(0x7E000, 0x80000), 0x4000)
    }
    memo[key] = view
  }
  const view = memo[key]
  return (a) => (a >= 0xA000 && a <= 0xFFFF) ? view[a - 0xA000] : null
}
function romSums (cart) {
  const rom = romView(cart)
  let lo = 0, hi = 0
  for (let a = 0xA000; a < 0xC000; a++) lo = (lo + rom(a)) & 0xFFFF
  for (let a = 0xC000; a <= 0xFFFF; a++) hi = (hi + rom(a)) & 0xFFFF
  return [lo, hi]
}

// ---- Building -------------------------------------------------------------------------------------------------------
function makePads () {
  pinned(BIOS, BIOS_MD5)
  mkdirSync(BUILD, { recursive: true })
  execFileSync('python3', ['-I', join(CHECKER, 'pads.py'), BIOS, join(BUILD, 'pads.inc')], { stdio: 'ignore' })
  const inc = readFileSync(join(BUILD, 'pads.inc'), 'utf8')
  const box = [...inc.slice(inc.indexOf('Sbox:')).matchAll(/\$([0-9A-F]{2})/g)].map(m => parseInt(m[1], 16))
  if (box.join() !== SBOX.join()) throw new Error('pads.inc\'s Sbox is not the S-box this host decodes with')
  checkVars()
}

// No two of the checker's variables may share a byte (the second review found IoSave on PadM1's second byte). Each
// `Name = VARS + $xx` line gives its size first in its comment ("; 2", "; 16 x 4"); no number means one byte.
function checkVars () {
  const src = readFileSync(join(CHECKER, 'checker.asm'), 'utf8')
  const vars = [...src.matchAll(/^(\w+)\s*=\s*VARS(?:\s*\+\s*\$([0-9A-F]+))?[ \t]*(?:;[ \t]*(\d+)(?:[ \t]*x[ \t]*(\d+))?)?/gm)]
    .map(m => ({ name: m[1], at: m[2] ? parseInt(m[2], 16) : 0, size: m[3] ? Number(m[3]) * (m[4] ? Number(m[4]) : 1) : 1 }))
    .sort((a, b) => a.at - b.at)
  for (let i = 1; i < vars.length; i++) {
    const a = vars[i - 1]
    const b = vars[i]
    if (a.at + a.size > b.at) throw new Error(`checker.asm: ${a.name} (VARS+$${hex(a.at, 3)}, ${a.size} bytes) runs into ${b.name} (VARS+$${hex(b.at, 3)})`)
  }
  const last = vars.at(-1)
  if (last.at + last.size > 0x200) throw new Error(`checker.asm: ${last.name} runs past the cleared $200 bytes of VARS`)
  return vars.length
}

// ca65 and ld65 rather than cl65, so builds can run side by side: each has its own object file.
function assemble (out, defines) {
  mkdirSync(dirname(out), { recursive: true })
  const obj = out.replace(/\.prg$/, '.o')
  execFileSync('ca65', ['-I', MACHINE, '-I', BUILD, ...Object.entries(defines).flatMap(([k, v]) => ['-D', `${k}=${v}`]),
    '-l', out.replace(/\.prg$/, '.lst'), '-o', obj, join(CHECKER, 'checker.asm')], { stdio: 'inherit' })
  execFileSync('ld65', ['-C', join(MACHINE, 'prg.cfg'), '-o', out, obj], { stdio: 'inherit' })
  return out
}
const fileSum = (file) => sum16(readFileSync(file))         // K0: the checker sums itself from $0800 to its end

// Once frozen, nothing that writes a frozen file runs: build, oracle, prove and sweep would each change one, and the
// freeze guard would then refuse every run and close (the second review's last check)
function notFrozen (what) {
  if (existsSync(join(BUILD, 'FROZEN.json'))) throw new Error(`${what} rewrites frozen files, and the build is frozen (checker/build/FROZEN.json): that needs an amendment (BUILDUP.md)`)
}

function build () {
  notFrozen('build')
  makePads()
  const info = { built: new Date().toISOString(), version: BANNER, passes: PASSES, bios_md5: BIOS_MD5, cart_md5: CART_MD5,
    programs: {} }
  for (const [s, seed] of Object.entries(SEEDS)) {
    const prg = assemble(join(BUILD, `checker-${s}.prg`), { SEED: `$${hex(seed, 4)}`, PASSES })
    info.programs[s] = { file: `checker/build/checker-${s}.prg`, seed: hex(seed, 4), bytes: readFileSync(prg).length,
      k0: hex(fileSum(prg), 4), sha256: sha256(prg) }
  }
  info.source_sha256 = sha256(join(CHECKER, 'checker.asm'))
  info.pads_sha256 = sha256(join(CHECKER, 'pads.py'))
  writeFileSync(join(BUILD, 'BUILD.json'), JSON.stringify(info, null, 2) + '\n')
  console.log(JSON.stringify(info, null, 2))
}

// ---- AC6502-EMULATOR ------------------------------------------------------------------------------------------------
// The CLI, for every run without the cart: the program loaded at $0800, and RUN typed once BASIC says OK. The proof
// and the sweep bound their runs in CPU cycles, so a run that hangs stops at the same point however busy the Mac is;
// the wall-clock timeout is only a backstop.
export function emulate (prg, { video = true, timeout = '900s', maxCycles = null, exitOn = '!~21\\r\\n' } = {}) {
  return new Promise((resolve) => {
    const args = ['run', '--headless', prg, '--rom', BIOS, '--freq', '2', '--input-after', 'OK', '--exit-on', exitOn,
      '--timeout', timeout, '--quiet']
    if (maxCycles) args.push('--max-cycles', String(maxCycles))
    if (video) args.push('--console', 'video', '--vdp', 'picovdp')
    const p = spawn(EMU, args)
    const chunks = []
    p.stdout.on('data', d => chunks.push(d))
    p.stderr.on('data', () => {})
    p.on('close', () => resolve(Buffer.concat(chunks).toString('latin1')))
    p.stdin.end('RUN\r')
  })
}

// The cart in, as on the bench: the emulator's own host in this process, so the XMODEM bytes reach the ACIA as they
// are (the CLI's stdin turns LF into CR). The loader cart takes the program and calls $080C.
export async function emulateCart (prg, { timeoutMs = 900000 } = {}) {
  const require = createRequire(import.meta.url)
  const { HeadlessHost, readROM } = require(join(EMU_DIR, 'out', 'host', 'headless', 'HeadlessHost.js'))
  const data = readFileSync(prg)
  const blocks = []
  for (let n = 0; n * 128 < data.length; n++) {
    const b = Buffer.alloc(132, 0x1A)
    b[0] = 0x01
    b[1] = (n + 1) & 0xFF
    b[2] = 0xFF - b[1]
    data.copy(b, 3, n * 128, Math.min(data.length, n * 128 + 128))
    let s = 0
    for (let i = 3; i < 131; i++) s = (s + b[i]) & 0xFF
    b[131] = s
    blocks.push(b)
  }
  const out = []
  let state = 'nak'
  let n = 0
  let host = null
  const send = (bytes) => host.write(Uint8Array.from(bytes))
  host = new HeadlessHost({
    rom: readROM(BIOS), cart: pinned(CART, CART_MD5), console: 'video', vdp: 'picovdp', frequency: 2_000_000,
    timeoutMs, exitOn: /!~21\r\n/,
    onOutput: (bytes) => {
      for (const b of bytes) {
        out.push(b)
        if (state === 'nak' && b === 0x15) { send(blocks[0]); state = 'ack' }
        else if (state === 'ack' && b === 0x06) { n++; if (n < blocks.length) send(blocks[n]); else { send([0x04]); state = 'eot' } }
        else if (state === 'ack' && b === 0x15) send(blocks[n])
        else if (state === 'eot' && b === 0x06) state = 'running'
        else if (state === 'eot' && b === 0x15) send([0x04])
      }
    }
  })
  await host.run('turbo')
  return Buffer.from(out).toString('latin1')
}

// ---- Parsing ------------------------------------------------------------------------------------------------------
const FORMS = {
  banner: /^CHECKER (\S+)$/,
  S: /^S ([0-9A-F]{4}) H ([0-9A-F]{2}) Q ([0-9A-F]{4})$/,
  K0: /^K0 ([0-9A-F]{4})$/,
  M: /^M ([0-9A-F]{4}) ([0-9A-F]{4}) ([0-9A-F]{4}) ([0-9A-F]{4}) ([AK])$/,
  P: /^P ([0-9A-F]{4}) ([0-9A-F]{8})$/,
  C: /^C ([0-9A-F]{2}) ([0-9A-F]{8}) ([0-9A-F]{8}) ([0-9A-F]{4})$/,
  F: /^F ([0-9A-F]{4})$/,
  N: /^N ([0-9A-F]{4})$/,
  R: /^R ([0-9A-F]{2}) ([0-9A-F]{4}) ([0-9A-F]{4}) ([0-9A-F]{2}) ([0-9A-F]{2}) ([0-9A-F]{2}) ([0-9A-F]{2}) ([0-9A-F]{2})$/,
  K1: /^K1 ([0-9A-F]{4})$/,
  T: /^T ([0-9A-F]{8})$/,
  done: /^!$/,
  X: /^X ([0-9A-F]{2}) ([0-9A-F]{4}) ([0-9A-F]{4})$/
}

// Everything from the banner, as the checker sent it: pass markers, and lines that end "~hh" with hh the sum of the
// line's bytes before the '~'. A line whose sum is wrong is damaged; one that sums right but isn't a form the checker
// prints is unexpected. Whatever follows the last good line or marker is the tail. A second banner ends the run: the
// checker only starts again if a crash ran into BASIC and BASIC ran old input, and what follows isn't this run's.
// The end mark ends it too: after it come BASIC's OK, or the loader cart's prompt and NAKs, which aren't the checker's.
// A line the checker prints once counts the first time it appears; a repeat is recorded.
export function parse (raw) {
  const r = { found: false, h: {}, lines: [], bad: [], badBefore: [], dup: [], stars: 0, dots: 0, tail: '', sections: {},
    records: [], progress: [], again: false, after: '' }
  const at = raw.indexOf('CHECKER ')
  if (at < 0) return r
  r.found = true
  const next = raw.indexOf('CHECKER ', at + 8)
  r.again = next >= 0
  const body = raw.slice(at, r.again ? next : raw.length)
  const n16 = (s) => parseInt(s, 16)
  const one = (k, v) => { if (k in r.h) r.dup.push(k); else r.h[k] = v }
  let i = 0
  let goodEnd = 0
  while (i < body.length) {
    const ch = body[i]
    if (ch === '*' || ch === '.') {
      if (ch === '*') r.stars++
      else r.dots++
      i++
      goodEnd = i
      continue
    }
    if (ch === '\r' && body[i + 1] === '\n') { i += 2; continue }
    const end = body.indexOf('\r\n', i)
    if (end < 0) break
    const text = body.slice(i, end)
    const where = { stars: r.stars, dots: r.dots, after: r.lines.length, at: i }
    i = end + 2
    const m = /^([^~]*)~([0-9A-F]{2})$/.exec(text)
    if (!m || sum8(m[1]) !== n16(m[2])) { r.bad.push({ why: 'damaged', text, ...where }); continue }
    const line = m[1]
    const kind = Object.keys(FORMS).find(k => FORMS[k].test(line))
    if (!kind) { r.bad.push({ why: 'unexpected', text: line, ...where }); continue }
    const g = FORMS[kind].exec(line)
    goodEnd = i
    r.lines.push({ kind, ...where })
    if (kind === 'banner') one('banner', g[1])
    else if (kind === 'S') one('S', { seed: n16(g[1]), hw: n16(g[2]), passes: n16(g[3]) })
    else if (kind === 'K0') one('K0', n16(g[1]))
    else if (kind === 'M') one('M', { sums: g.slice(1, 5).map(n16), pads: g[5] })
    else if (kind === 'P') r.progress.push({ pass: n16(g[1]), total: n16(g[2]), stars: where.stars, dots: where.dots })
    else if (kind === 'C') {
      const n = n16(g[1])
      if (r.sections[n]) r.dup.push(`C ${n}`)
      else r.sections[n] = { chances: n16(g[2]), fails: n16(g[3]), sum: g[4] }
    } else if (kind === 'F') one('F', n16(g[1]))
    else if (kind === 'N') one('N', n16(g[1]))
    else if (kind === 'R') {
      const [sec, pass, addr, v1, v2, v3, before, op] = g.slice(1).map(n16)
      r.records.push({ sec, pass, addr, v1, v2, v3, before, op })
    } else if (kind === 'K1') one('K1', n16(g[1]))
    else if (kind === 'T') one('T', n16(g[1]))
    else if (kind === 'done') {
      one('done', true)
      r.after = body.slice(i)
      break
    }
    else if (kind === 'X') one('X', { sec: n16(g[1]), pass: n16(g[2]), addr: n16(g[3]) })
  }
  r.tail = body.slice(goodEnd)
  // A bad line before the last good line or marker went wrong while the checker ran; one after it is part of how the
  // run ended (a crash's bytes, a reset's banner), and the tail accounts for it.
  r.badBefore = r.bad.filter(b => b.at < goodEnd)
  return r
}

// ---- What a mismatch most plausibly was, from the record and the images ("unexplained" is an allowed answer) --------
function decode (rec, ctx) {
  const { rom, K } = ctx
  const pattern = (a) => patternAt(a, K)                     // $6000-$7FFF too: RMW and WRITE put it back
  const valueAt = (a) => rom(a) ?? pattern(a)
  const out = { section: NAMES[rec.sec] ?? `section ${rec.sec}`, pass: rec.pass + 1, address: `$${hex(rec.addr, 4)}`,
    record: [rec.v1, rec.v2, rec.v3, rec.before, rec.op].map(v => hex(v)).join(' ') }
  const explain = (got, want, addr) => {
    const up = got & ~want & 0xFF
    const down = ~got & want & 0xFF
    const bits = (m) => [0, 1, 2, 3, 4, 5, 6, 7].filter(b => m & (1 << b))
    const e = { flipped: up | down, bits: [...bits(up).map(b => `D${b} 0 read as 1`), ...bits(down).map(b => `D${b} 1 read as 0`)] }
    if (addr !== undefined) {
      e.address = []
      for (let b = 0; b < 16; b++) {
        const alt = addr ^ (1 << b)
        if (valueAt(alt) === got) e.address.push(`A${b} ${(addr >> b) & 1 ? '1 read as 0' : '0 read as 1'} ($${hex(alt, 4)} holds $${hex(got)})`)
      }
    }
    // One data bit wrong is the simplest account, but an address bit may fit the value too; several bits wrong and an
    // address bit that fits is the read landing elsewhere; neither is unexplained.
    const single = e.bits.length === 1
    e.kind = single ? `data ${e.bits[0]}${e.address?.length ? `, or address ${e.address.join(', ')}` : ''}`
      : e.address?.length ? `address ${e.address.join(' or ')} (${e.bits.length} data bits differ)`
        : `unexplained: ${e.bits.join(', ')}`
    return e
  }
  if (rec.sec >= 1 && rec.sec <= 5) {
    const truth = [1, 2, 4].includes(rec.sec) ? rom(rec.addr) : pattern(rec.addr)
    out.expected = truth === null ? null : `$${hex(truth)}`
    const reads = rec.sec === 1 ? { first: rec.v1, 're-read': rec.v3 } : { first: rec.v1, second: rec.v2, 're-read': rec.v3 }
    out.wrong = Object.keys(reads).filter(k => reads[k] !== truth)
    const w = out.wrong.find(k => k !== 're-read') ?? out.wrong[0]
    if (w && truth !== null) Object.assign(out, explain(reads[w], truth, rec.addr))
    out.byte_before = `$${hex(rec.before)}`
    out.opcode = OPS[rec.op] ?? `$${hex(rec.op)}`
    if (!out.wrong.length) out.kind = 'unexplained: every read matches the image'
    out.kind = `${out.wrong.join(' and ')} read${out.wrong.length > 1 ? 's' : ''}: ${out.kind}`
  } else if (rec.sec === 6) {
    out.expected = `$${hex(rec.v2)}`
    out.value_before = `$${hex(rec.before)}`
    out.opcode = OPS[rec.op] ?? `$${hex(rec.op)}`
    Object.assign(out, explain(rec.v1, rec.v2))
    out.lost = rec.v1 === rec.before
    out.kind = out.lost ? 'lost: the cell kept its value' : rec.v3 === rec.v2 ? `a wrong read-back (the cell is right): ${out.kind}` : `a wrong result: ${out.kind}`
  } else if (rec.sec === 7) {
    out.expected = `$${hex(rec.v2)}`
    out.index = `$${hex(rec.before)}`
    out.opcode = OPS[rec.op] ?? `$${hex(rec.op)}`
    Object.assign(out, explain(rec.v1, rec.v2))
    out.lost = rec.v1 === (~rec.v2 & 0xFF)
    out.kind = out.lost ? 'a lost write: the cell still holds the complement stored before it'
      : rec.v3 === rec.v2 ? `a wrong read-back (the cell holds the right value): ${out.kind}`
        : `a wrong value in the cell: ${out.kind}`
  } else if (rec.sec === 8) {
    out.expected = `$${hex(rec.v2)}`
    out.opcode = OPS[rec.op] ?? `$${hex(rec.op)}`
    Object.assign(out, explain(rec.v1, rec.v2))
    out.kind = `${out.opcode}: ${out.kind}`
  } else if (rec.sec === 9) {
    out.pad = out.address
    out.shape = SHAPES[rec.before] ?? `shape ${rec.before}`
    out.registers = ['A', 'X', 'Y', 'P', 'S'].filter((_, b) => rec.v1 & (1 << b))
    out.s_back = `$${hex(rec.v2)}`
    out.p_back = `$${hex(rec.v3)}`
    out.kind = `came back with ${out.registers.join(', ')} wrong`
  } else {
    out.expected = `$${hex(rec.v2)}`
    if (rec.sec === 14) out.bank = `$${hex(rec.before)}`
    Object.assign(out, explain(rec.v1, rec.v2))
    out.kind = rec.v3 === rec.v2 ? `a wrong read (a re-read is right): ${out.kind}` : `${out.kind}, the re-read too`
  }
  return out
}

// ---- Checking a run ----------------------------------------------------------------------------------------------
// cfg: { seedName, passes, hw, cart, k0, oracle: { k0, k1, sections } }
//
// Every failure has a kind: 'device' (sections 10-14), 'output' (a line damaged or lost on its way to the Mac, while
// every count and sum that did arrive matched), or 'core' (everything else). A run whose failures are all 'output'
// is reported as output_only: BUILDUP.md repeats it once before it decides a step.
export function check (raw, cfg) {
  const r = parse(raw)
  const h = r.h
  const wireBad = r.badBefore.filter(b => b.why === 'damaged' && /^[A-Z0-9 ~!*.]*$/.test(b.text))
  const foreignBad = r.badBefore.filter(b => !wireBad.includes(b))
  const invalid = []
  const failures = []
  const anomalies = []
  const fail = (msg, kind = 'core') => failures.push({ msg, kind })
  let outcome = 'none'
  // 1. The header: whether the run counts at all
  if (!r.found) invalid.push('no CHECKER banner: the checker never started')
  else {
    const head = r.lines.slice(0, 3).map(l => l.kind).join(' ')
    if (head !== 'banner S K0' || r.bad.some(b => b.after < 3)) invalid.push('the banner, S or K0 line is missing or damaged')
    if (h.banner !== undefined && h.banner !== BANNER) invalid.push(`banner ${h.banner}, not ${BANNER}`)
    if (h.S) {
      if (h.S.seed !== SEEDS[cfg.seedName]) invalid.push(`seed ${hex(h.S.seed, 4)}, not seed ${cfg.seedName}'s ${hex(SEEDS[cfg.seedName], 4)}`)
      if (h.S.passes !== cfg.passes) invalid.push(`${h.S.passes} passes, not ${cfg.passes}`)
      if (h.S.hw !== cfg.hw) invalid.push(`the BIOS found HW $${hex(h.S.hw)}, but this configuration has $${hex(cfg.hw)}`)
    }
    if (h.K0 !== undefined && h.K0 !== cfg.k0) invalid.push(`K0 ${hex(h.K0, 4)}: not the program that was built (K0 ${hex(cfg.k0, 4)})`)
  }
  const confirmed = invalid.length === 0
  if (confirmed) {
    // 2. The ROM, read twice before the first pass. U8 (and the cart, for step 10) are verified before they're used,
    // so the same wrong sums twice is a read fault, unless they are the other configuration's: the cart in or out.
    const [lo, hi] = romSums(cfg.cart)
    if (!h.M) fail('the M line (the ROM sums) is missing or damaged', 'output')
    else {
      const [a1, c1, a2, c2] = h.M.sums
      if (a1 === lo && c1 === hi && a2 === lo && c2 === hi) {
        if (h.M.pads !== (cfg.cart ? 'K' : 'A')) fail(`the checker chose pads ${h.M.pads} from the right ROM sums`)
      } else if (a1 === a2 && c1 === c2) {
        const [olo, ohi] = romSums(!cfg.cart)
        if (a1 === olo && c1 === ohi) invalid.push(cfg.cart ? 'the ROM reads as the BIOS alone: the cart isn\'t in' : 'the ROM reads as the cart: a cart is in')
        else fail(`the ROM read back the same wrong sums twice (${hex(a1, 4)} ${hex(c1, 4)}; the image's ${hex(lo, 4)} ${hex(hi, 4)}): with the ROM verified, a read fault before the first pass`)
      } else fail(`the ROM sums differ between the two readings (${hex(a1, 4)} ${hex(c1, 4)}, then ${hex(a2, 4)} ${hex(c2, 4)}; the image's ${hex(lo, 4)} ${hex(hi, 4)}): a read fault before the first pass`)
    }
    // 3. Lines that went wrong while it ran, repeats, and a second start. A damaged line made only of the checker's
    // own characters lost or changed some on the way to the Mac: output. One with a byte the checker never sends,
    // or a well-formed line it never prints, means something else ran (the sweep: a FLOW-ROM misread whose Kernal
    // code sent an XOFF): core.
    const show = (list) => `${list.slice(0, 3).map(b => JSON.stringify(b.text)).join(', ')}${list.length > 3 ? ', ...' : ''}`
    if (wireBad.length) fail(`${wireBad.length} damaged output line${wireBad.length > 1 ? 's' : ''}: ${show(wireBad)}`, 'output')
    if (foreignBad.length) fail(`${foreignBad.length} line${foreignBad.length > 1 ? 's' : ''} with bytes the checker never sends: ${show(foreignBad)}`)
    if (r.dup.length) fail(`repeated lines: ${r.dup.join(', ')}`)
    if (r.again) fail('the checker started again after this run stopped: a crash ran into BASIC, which ran old input')
  }
  // 4. A run that completed: the end mark, or every pass with T and K1 (an end mark damaged on the way). What a
  // damaged line can explain (markers it swallowed, a C or R line it was) is output only if every damaged line was.
  const damaged = wireBad.length > 0 && foreignBad.length === 0
  const reported = Math.max(h.T ?? 0, r.records.length, ...r.progress.map(x => x.total))
  const complete = !!h.done || (r.stars === cfg.passes && r.dots === cfg.passes && h.T !== undefined && h.K1 !== undefined)
  const lost = (what) => fail(`${what} is missing or damaged`, 'output')
  if (confirmed && complete) {
    outcome = 'completed'
    if (!h.done) lost('the end mark')
    const markerKind = damaged ? 'output' : 'core'          // a damaged line can swallow the markers after it
    if (r.stars !== cfg.passes || r.dots !== cfg.passes) fail(`markers: ${r.stars} '*' and ${r.dots} '.', not ${cfg.passes} each`, markerKind)
    const wantP = []
    for (let p = 128; p <= cfg.passes; p += 128) wantP.push(p)
    if (r.progress.map(p => p.pass).join() !== wantP.join()) fail(`progress lines at passes ${r.progress.map(p => p.pass).join(', ') || 'none'}, not ${wantP.join(', ') || 'none'}`, markerKind)
    for (const p of r.progress) if (p.stars !== p.pass || p.dots !== p.pass) fail(`the P line for pass ${p.pass} came after ${p.stars} '*' and ${p.dots} '.'`, markerKind)
    for (let k = 1; k < r.progress.length; k++) if (r.progress[k].total < r.progress[k - 1].total) fail(`the mismatch count went down between passes ${r.progress[k - 1].pass} and ${r.progress[k].pass}`)
    let added = 0
    let cMissing = false
    for (let n = 1; n <= 14; n++) {
      const s = r.sections[n]
      const kind = n >= 10 ? 'device' : 'core'
      if (!s) { cMissing = true; fail(`the C line for section ${n} (${NAMES[n]}) is missing`, damaged ? 'output' : kind); continue }
      added += s.fails
      const present = n < 10 || (h.S.hw & DEVICE_BIT[n]) !== 0
      const o = cfg.oracle.sections[n]
      const cfOff = n === 12 && h.F > 0
      const want = present ? o.chances : 0
      if (s.chances !== want && !cfOff) fail(`section ${n} (${NAMES[n]}): ${s.chances} chances, the oracle's ${want}`, kind)
      if (s.fails) fail(`section ${n} (${NAMES[n]}): ${s.fails} mismatches`, kind)
      if (!cfOff && s.sum !== (present ? o.sum : '0000')) fail(`section ${n} (${NAMES[n]}): sum ${s.sum}, the oracle's ${present ? o.sum : '0000'}`, kind)
    }
    // Mismatches reported anywhere (T, a progress line, the records) are the machine's, whatever else was damaged:
    // a damaged C line mustn't let them pass as damaged output (the second review's re-check)
    if (reported > added) fail(`${reported} mismatches were reported (by T, a progress line or the records), but the C lines that arrived show ${added}`)
    if (h.T === undefined) {
      lost('the T line')
    } else {
      const lastP = r.progress.at(-1)
      if (lastP && lastP.pass === cfg.passes && lastP.total !== h.T) fail(`T ${h.T} isn't the last P line's ${lastP.total}`)
      if (added !== h.T) fail(`the sections' mismatches add to ${added}, T says ${h.T}`, cMissing && damaged ? 'output' : 'core')
      if (r.records.length !== Math.min(h.T, 400)) fail(`${r.records.length} records, but T says ${h.T}`, damaged ? 'output' : 'core')
    }
    if (h.K1 === undefined) lost('the K1 line')
    else {
      const d = (h.K1 - h.K0) & 0xFFFF
      const od = (cfg.oracle.k1 - cfg.oracle.k0) & 0xFFFF
      if (d !== od) fail(`K1 ${hex(h.K1, 4)}: the program changed during the run (K1 - K0 is ${hex(d, 4)}, the oracle's ${hex(od, 4)})`)
    }
    if (h.F === undefined) lost('the F line')
    else if (h.F) anomalies.push(`the CF card wasn't ready ${h.F} times: section 12's chances and sum aren't compared`)
    if (h.N === undefined) lost('the N line')
    else if (h.N) anomalies.push(`${h.N} NMIs were taken (none are expected)`)
  } else if (confirmed) {
    // 5. A run that stopped: where, from the BRK report and the markers. The tail: nothing (or the loader's NAKs); a
    // line cut off, in the checker's own characters (the host stopped reading, or the machine stopped mid-line); a
    // reset's banner; or what the checker never sends, which is a crash's. A stop that can't be told from the host
    // stopping is invalid, but only if nothing had failed before it.
    const cSaw = Object.values(r.sections).reduce((n, x) => n + x.fails, 0)
    if (Math.max(reported, cSaw)) fail(`${Math.max(reported, cSaw)} mismatches were reported before it stopped`)
    const tail = r.tail.replace(/\x15/g, '')
    const said = tail.replace(/[\r\n ]/g, '') ? ` It then sent ${JSON.stringify(tail.slice(0, 60))}.` : ''
    const cutLine = said && /^[A-Z0-9 ~!]+$/.test(tail)
    const reset = /AC6502 BIOS|CART-READS LOADER/.test(tail) && !r.again
    // A stop that can't be told from the host's side is invalid, unless something failed before it; then it is a
    // failure of the same kind (a stop after damaged output alone is still only damaged output).
    const stop = (what, why) => {
      outcome = what
      if (failures.length) fail(`${why}, after the failures above`, failures.every(f => f.kind === 'output') ? 'output' : 'core')
      else invalid.push(`${why}: repeat the run`)
    }
    const host = cfg.hostStop
    if (host && host.lastProgressMs < 2000 && !h.X) {
      // The host stopped it (Ctrl-C, the deadline) while the checker was still making progress: the markers say
      // where it was cut, not where it crashed (the second review's re-check)
      stop('stopped', `stopped by the host (${host.by}) in pass ${r.dots + 1}, ${(host.lastProgressMs / 1000).toFixed(1)} s after the checker's last progress`)
    } else if (h.X) {
      const where = h.X.sec === 9 ? 'FLOW-ROM' : h.X.sec === 0 ? 'outside the sections (the header, the pass markers, a progress line or the report)' : `section ${h.X.sec} (${NAMES[h.X.sec] ?? '?'})`
      outcome = h.X.sec === 9 ? 'crash in FLOW-ROM' : 'crash'
      fail(`crash: a BRK at $${hex(h.X.addr, 4)} in ${where}, pass ${h.X.pass + 1}`, h.X.sec >= 10 ? 'device' : 'core')
    } else if (r.stars === r.dots + 1) {
      outcome = 'crash in FLOW-ROM'
      fail(`crash in FLOW-ROM in pass ${r.stars}: it never came back.${reset ? ' The machine then reset.' : said}`)
    } else if (r.stars === r.dots) {
      if (reset) stop('reset', `the ACE reset in pass ${r.dots + 1}, outside FLOW-ROM`)
      else if (cutLine) stop('stopped', `stopped outside FLOW-ROM in pass ${r.dots + 1}, in the middle of a line (${JSON.stringify(tail)})`)
      else if (said) { outcome = 'crash'; fail(`crash outside FLOW-ROM in pass ${r.dots + 1}: it sent what the checker never sends.${said}`) }
      else stop('stopped', `stopped outside FLOW-ROM in pass ${r.dots + 1}, with nothing after`)
    } else { outcome = 'crash'; fail(`crash: the markers are garbled (${r.stars} '*', ${r.dots} '.').${said}`) }
  }
  const valid = invalid.length === 0
  const ctx = { rom: romView(cfg.cart), K: (SEEDS[cfg.seedName] & 0xFF) ^ 0xA5 }
  const records = r.records.map(rec => decode(rec, ctx))
  const kinds = {}
  for (const x of records) kinds[`${x.section}: ${x.kind}`] = (kinds[`${x.section}: ${x.kind}`] ?? 0) + 1
  const sections = {}
  for (const [n, s] of Object.entries(r.sections)) sections[n] = { name: NAMES[n], ...s }
  return {
    valid, verdict: !valid ? 'invalid' : failures.length ? 'fail' : 'clean', outcome,
    core: !valid ? 'n/a' : failures.some(f => f.kind !== 'device') ? 'fail' : 'clean',
    devices: !valid ? 'n/a' : failures.some(f => f.kind === 'device') ? 'fail' : 'clean',
    output_only: valid && failures.length > 0 && failures.every(f => f.kind === 'output'),
    invalid, failures: failures.map(f => f.msg), failure_kinds: failures.map(f => f.kind), anomalies,
    hw: h.S ? `$${hex(h.S.hw)}` : null, passes_done: complete ? cfg.passes : r.dots,
    total_mismatches: h.T ?? null, damaged_lines: r.badBefore.length, nmis: h.N ?? null, cf_not_ready: h.F ?? null,
    rom_sums: h.M ? h.M.sums.map(x => hex(x, 4)).join(' ') + ` ${h.M.pads}` : null, brk: h.X ? { section: h.X.sec, pass: h.X.pass + 1, address: `$${hex(h.X.addr, 4)}` } : null,
    sections, kinds, records
  }
}

// ---- Configurations and oracles -------------------------------------------------------------------------------------
function buildInfo () {
  const f = join(BUILD, 'BUILD.json')
  if (!existsSync(f)) throw new Error('no BUILD.json: run `node bu.mjs build` first')
  return JSON.parse(readFileSync(f, 'utf8'))
}

function oracleOf (raw) {
  const r = parse(raw)
  return { k0: r.h.K0, k1: r.h.K1, sections: r.sections }
}

function loadOracle (seedName, cart) {
  const f = join(BUILD, `oracle-${seedName}.txt`)
  if (!existsSync(f)) throw new Error(`no oracle for seed ${seedName}: run \`node bu.mjs oracle\` first`)
  const o = oracleOf(readFileSync(f, 'latin1'))
  if (!cart) return o
  const fc = join(BUILD, `oracle-${seedName}-cart.txt`)
  if (!existsSync(fc)) throw new Error(`no cart oracle for seed ${seedName}: run \`node bu.mjs oracle\` first`)
  const c = oracleOf(readFileSync(fc, 'latin1'))
  // The core sections, the ROM's included, and K1 (FLOW-ROM's pads are the Kernal's) from the cart run; the device
  // sections from the full run, since each has its own generator and the cart run's VDP...14 are the same parts.
  const sections = {}
  for (let n = 1; n <= 14; n++) sections[n] = n <= 9 ? c.sections[n] : o.sections[n]
  return { k0: c.k0, k1: c.k1, sections }
}

function runConfig (step, seedName, { hw, cart } = {}) {
  if (!(seedName in SEEDS)) throw new Error(`seed ${seedName}: A or B`)
  const known = STEPS[step]
  let config
  if (known) {
    if (hw !== undefined && hw !== known.hw) throw new Error(`step ${step} has HW $${hex(known.hw)}; --hw says $${hex(hw)}`)
    if (cart !== undefined && cart !== known.cart) throw new Error(`step ${step} ${known.cart ? 'has' : 'has no'} cart`)
    config = { hw: known.hw, cart: known.cart, parts: known.parts }
  } else {
    if (hw === undefined) throw new Error(`step ${step} isn't one of BUILDUP.md's: give --hw (and --cart if the cart is in)`)
    config = { hw, cart: !!cart, parts: `(not a BUILDUP.md step: HW $${hex(hw)}${cart ? ', the cart in' : ''})` }
  }
  const built = buildInfo().programs[seedName]
  return { ...config, step: String(step), seedName, passes: PASSES, k0: parseInt(built.k0, 16), oracle: loadOracle(seedName, config.cart) }
}

async function oracle () {
  notFrozen('oracle')
  const built = buildInfo()
  const prgOf = (s) => {
    const prg = join(BUILD, `checker-${s}.prg`)
    if (sha256(prg) !== built.programs[s].sha256) throw new Error(`${prg} isn't the build in BUILD.json`)
    return prg
  }
  // The two runs without the cart are processes of their own; the two with it share this one, so they take turns.
  const seeds = Object.keys(SEEDS)
  const raws = {}
  await Promise.all([
    ...seeds.map(async (s) => { raws[`${s}`] = await emulate(prgOf(s), { video: true }) }),
    (async () => { for (const s of seeds) raws[`${s}-cart`] = await emulateCart(prgOf(s)) })()
  ])
  for (const s of seeds) {
    for (const cart of [false, true]) {
      const name = `oracle-${s}${cart ? '-cart' : ''}.txt`
      const raw = raws[`${s}${cart ? '-cart' : ''}`]
      writeFileSync(join(BUILD, name), raw, 'latin1')
      const r = parse(raw)
      const sums = r.h.M?.sums ?? []
      const [lo, hi] = romSums(cart)
      const want = [lo, hi, lo, hi]
      const problems = []
      if (!r.h.done || r.h.T !== 0) problems.push(`complete ${!!r.h.done}, T ${r.h.T}`)
      if (r.h.S?.hw !== 0xFF) problems.push(`HW ${r.h.S?.hw}`)
      if (r.h.K0 !== parseInt(built.programs[s].k0, 16)) problems.push(`K0 ${r.h.K0}`)
      if (sums.join() !== want.join() || r.h.M?.pads !== (cart ? 'K' : 'A')) problems.push(`M ${sums.map(x => hex(x, 4))} ${r.h.M?.pads}`)
      if (r.bad.length || r.stars !== PASSES || r.dots !== PASSES) problems.push(`${r.bad.length} bad lines, ${r.stars}/${r.dots} markers`)
      if (problems.length) throw new Error(`${name}: ${problems.join('; ')}`)
      console.log(`${name}: K0 ${hex(r.h.K0, 4)} K1 ${hex(r.h.K1, 4)}, M ${sums.map(x => hex(x, 4)).join(' ')} ${r.h.M.pads}, T 0`)
    }
    const a = oracleOf(readFileSync(join(BUILD, `oracle-${s}.txt`), 'latin1'))
    const c = oracleOf(readFileSync(join(BUILD, `oracle-${s}-cart.txt`), 'latin1'))
    const same = [3, 5, 6, 7, 8, 9, 10, 11, 12, 14].filter(n => a.sections[n].sum === c.sections[n].sum && a.sections[n].chances === c.sections[n].chances)
    console.log(`  seed ${s}: sections the cart can't change, the same with and without it: ${same.join(', ')}; ROM sections ${[1, 2, 4].map(n => `${n} ${a.sections[n].sum}/${c.sections[n].sum}`).join(', ')}`)
  }
}

// ---- The proof ----------------------------------------------------------------------------------------------------
async function pool (items, n, fn) {
  const out = new Array(items.length)
  let next = 0
  await Promise.all(Array.from({ length: n }, async () => {
    while (next < items.length) { const i = next++; out[i] = await fn(items[i], i) }
  }))
  return out
}

const withSum = (text) => `${text}~${hex(sum8(text))}`
const P = 16                                                  // passes in a proof build
const PROOF = join(BUILD, 'proof')

async function prove () {
  notFrozen('prove')
  makePads()
  mkdirSync(PROOF, { recursive: true })
  const pads = readFileSync(join(BUILD, 'pads.inc'), 'utf8')
  const brkPad = parseInt(/INJ_BRK_PAD = \$([0-9A-F]{4})/.exec(pads)[1], 16)
  const regPad = parseInt(/INJ_REG_PAD = \$([0-9A-F]{4})/.exec(pads)[1], 16)
  const cleanPrg = assemble(join(PROOF, 'clean.prg'), { SEED: '$ACE1', PASSES: P })
  const clean = {}
  for (const v of ['novid', 'vid']) {
    const raw = await emulate(cleanPrg, { video: v === 'vid', timeout: '600s', maxCycles: 100e6 })
    writeFileSync(join(PROOF, `clean.${v}.txt`), raw, 'latin1')
    clean[v] = { raw, oracle: oracleOf(raw) }
  }
  const cfgOf = (v, prg) => ({ seedName: 'A', passes: P, hw: v === 'vid' ? 0xFF : 0x7F, cart: false, k0: fileSum(prg), oracle: clean[v].oracle })
  const results = []
  const verdictOf = (raw, v, prg) => check(raw, cfgOf(v, prg))
  // Every section's counts and sum but the ones named are the clean run's
  const others = (x, v, secs) => Object.keys(clean[v].oracle.sections).map(Number).filter(n => !secs.includes(n))
    .every(n => JSON.stringify(x.sections[n] && { c: x.sections[n].chances, f: x.sections[n].fails, s: x.sections[n].sum }) ===
      JSON.stringify({ c: clean[v].oracle.sections[n].chances, f: clean[v].oracle.sections[n].fails, s: clean[v].oracle.sections[n].sum }))
  const mismatchesIn = (x, sec) => x.sections[sec]?.fails ?? 0
  const has = (x, re) => x.failures.some(f => re.test(f))

  // The clean runs against themselves, and the core sections alike with and without video
  for (const v of ['novid', 'vid']) {
    const x = verdictOf(clean[v].raw, v, cleanPrg)
    results.push({ case: `clean, ${v}`, pass: x.valid && x.verdict === 'clean', got: `${x.verdict}: ${[...x.invalid, ...x.failures].join('; ')}` })
  }
  const coreSame = [1, 2, 3, 4, 5, 6, 7, 8, 9].every(n => clean.novid.oracle.sections[n].sum === clean.vid.oracle.sections[n].sum)
  results.push({ case: 'the core sections\' sums are the same with and without video', pass: coreSame && clean.novid.oracle.k1 === clean.vid.oracle.k1, got: coreSame ? 'same' : 'differ' })

  const one = (x, sec) => x.records.length === 1 && x.records[0].section === NAMES[sec]
  const CASES = [
    [1, ['novid'], 'D5 flipped in one PTR-ROM first read', x => x.verdict === 'fail' && others(x, 'novid', [2]) && one(x, 2) && x.records[0].flipped === 0x20 && x.records[0].wrong.join() === 'first'],
    [2, ['novid'], 'D4 stuck high on PTR-RAM first reads for a pass', x => x.verdict === 'fail' && others(x, 'novid', [3]) && x.records.length > 20 && x.records.every(y => y.section === 'PTR-RAM' && y.flipped === 0x10 && y.bits.join() === 'D4 0 read as 1' && y.wrong.join() === 'first')],
    [3, ['novid'], 'A13 wrong on one OPND-ROM first read', x => x.verdict === 'fail' && others(x, 'novid', [4]) && one(x, 4) && x.records[0].address.some(a => a.startsWith('A13 '))],
    [4, ['novid'], 'one WRITE store lost', x => x.verdict === 'fail' && others(x, 'novid', [7]) && one(x, 7) && x.records[0].lost],
    [5, ['novid'], 'D5 flipped in one ROMREADS read', x => x.verdict === 'fail' && others(x, 'novid', [1]) && one(x, 1) && x.records[0].flipped === 0x20],
    [6, ['novid'], 'both reads of one PTR-ROM pair flipped alike: only the sum can see it', x => x.verdict === 'fail' && others(x, 'novid', [2]) && x.records.length === 0 && mismatchesIn(x, 2) === 0 && has(x, /section 2 \(PTR-ROM\): sum/)],
    [7, ['novid'], 'D2 flipped in one OPND-RAM first read', x => x.verdict === 'fail' && others(x, 'novid', [5]) && one(x, 5) && x.records[0].flipped === 0x04],
    [8, ['novid'], 'one RMW operation lost', x => x.verdict === 'fail' && others(x, 'novid', [6]) && one(x, 6) && x.records[0].lost],
    [9, ['novid'], 'bit 0 flipped in one pulled STACK value', x => x.verdict === 'fail' && others(x, 'novid', [8]) && one(x, 8) && x.records[0].flipped === 0x01],
    [10, ['novid', 'vid'], `FLOW-ROM lands on $${hex(regPad, 4)} (INX, RTS) and comes back`, x => x.verdict === 'fail' && others(x, x.hw === '$FF' ? 'vid' : 'novid', [9]) && one(x, 9) && x.records[0].registers.includes('X') && x.records[0].pad === `$${hex(regPad, 4)}`],
    [11, ['novid', 'vid'], `FLOW-ROM lands on a BRK at $${hex(brkPad, 4)}`, x => x.verdict === 'fail' && x.outcome === 'crash in FLOW-ROM' && x.brk?.section === 9 && x.brk.address === `$${hex(brkPad, 4)}` && x.brk.pass === 13],
    [12, ['novid', 'vid'], 'a BRK in PTR-RAM, outside FLOW-ROM', x => x.verdict === 'fail' && x.outcome === 'crash' && x.brk?.section === 3 && x.brk.pass === 14],
    [22, ['novid'], 'PTR-RAM: the pointer\'s high byte read with D5 0 read as 1, on one first read', x => x.verdict === 'fail' && others(x, 'novid', [3]) && one(x, 3) && x.records[0].wrong.join() === 'first' && /^first read: address A13 0 read as 1 /.test(x.records[0].kind)],
    [23, ['novid'], 'OPND-RAM: the operand\'s high byte read with D4 0 read as 1, on one first read', x => x.verdict === 'fail' && others(x, 'novid', [5]) && one(x, 5) && x.records[0].wrong.join() === 'first' && /^first read: address A12 0 read as 1 /.test(x.records[0].kind)],
    [13, ['vid'], 'bit 0 flipped in one VIA read', x => x.verdict === 'fail' && x.devices === 'fail' && x.core === 'clean' && others(x, 'vid', [10]) && one(x, 10) && x.records[0].flipped === 0x01],
    [14, ['vid'], 'bit 0 flipped in one BANK read', x => x.verdict === 'fail' && x.devices === 'fail' && x.core === 'clean' && others(x, 'vid', [14]) && one(x, 14) && /^\$F[0-9A-F]$/.test(x.records[0].bank)],
    [15, ['novid'], 'one character of the report changed on the wire', x => x.verdict === 'fail' && x.damaged_lines === 1 && has(x, /damaged output/)],
    [16, ['novid'], 'one character of the report lost on the wire', x => x.verdict === 'fail' && x.damaged_lines === 1 && has(x, /damaged output/)],
    [17, ['novid'], 'the first ROM sum off by one', x => x.verdict === 'fail' && has(x, /ROM sums differ/) && others(x, 'novid', [])],
    [18, ['novid'], 'a code byte changed after the last pass', x => x.verdict === 'fail' && has(x, /K1 .*the program changed/) && others(x, 'novid', [])],
    [19, ['novid'], 'one OPND-ROM chance too many', x => x.verdict === 'fail' && has(x, /section 4 \(OPND-ROM\): \d+ chances/) && mismatchesIn(x, 4) === 0],
    [20, ['novid', 'vid'], 'the CPU stops (STP) in FLOW-ROM', x => x.verdict === 'fail' && x.outcome === 'crash in FLOW-ROM' && !x.brk],
    [21, ['novid', 'vid'], 'the CPU stops (STP) in OPND-RAM, outside FLOW-ROM', x => x.verdict === 'invalid' && x.outcome === 'stopped'],
    [24, ['novid', 'vid'], 'a jump into BASIC ($C000) in RMW: what BASIC prints reaches serial, video or not', x => x.verdict === 'fail' && x.outcome === 'crash' && has(x, /crash outside FLOW-ROM/)],
    [25, ['novid'], 'bit 0 flipped in one RTC read', x => x.verdict === 'fail' && x.devices === 'fail' && x.core === 'clean' && others(x, 'novid', [11]) && one(x, 11) && x.records[0].flipped === 0x01],
    [26, ['novid'], 'bit 0 flipped in one CF read', x => x.verdict === 'fail' && x.devices === 'fail' && x.core === 'clean' && others(x, 'novid', [12]) && one(x, 12) && x.records[0].flipped === 0x01],
    [27, ['vid'], 'bit 0 flipped in one VDP read', x => x.verdict === 'fail' && x.devices === 'fail' && x.core === 'clean' && others(x, 'vid', [13]) && one(x, 13) && x.records[0].flipped === 0x01]
  ]
  // After the end mark: the checker puts IO_MODE back as the BIOS set it at boot ($01 with a serial console, $00 with
  // video), and returns to BASIC, which says OK on serial when serial is its console. The oracle and every other case
  // stop at the end mark, so only these see what the checker leaves behind.
  const prg28 = assemble(join(PROOF, 'inject28.prg'), { SEED: '$ACE1', PASSES: P, INJECT: 28 })
  for (const [v, want, end] of [['novid', '01', 'I 01~[0-9A-F]{2}\\r\\n\\r\\nOK'], ['vid', '00', 'I [0-9A-F]{2}~[0-9A-F]{2}\\r\\n']]) {
    const raw = await emulate(prg28, { video: v === 'vid', timeout: '600s', maxCycles: 100e6, exitOn: end })
    writeFileSync(join(PROOF, `inject28.${v}.txt`), raw, 'latin1')
    const x = verdictOf(raw, v, prg28)
    const io = /\r\nI ([0-9A-F]{2})~/.exec(raw)?.[1]
    const ok = v === 'novid' ? /I 01~[0-9A-F]{2}\r\n\r\nOK/.test(raw) : true
    results.push({ case: `inject 28, ${v}: IO_MODE restored to $${want}${v === 'novid' ? ', and BASIC says OK on serial' : ''}`, pass: x.verdict === 'clean' && io === want && ok, got: `${x.verdict}; IO_MODE after the run $${io ?? '??'}${v === 'novid' ? (ok ? ', OK on serial' : ', no OK on serial') : ''}` })
  }
  const jobs = CASES.flatMap(([n, cfgs, what, ok]) => cfgs.map(v => ({ n, v, what, ok })))
  const built = await pool([...new Set(jobs.map(j => j.n))], 8, async (n) => assemble(join(PROOF, `inject${n}.prg`), { SEED: '$ACE1', PASSES: P, INJECT: n }))
  const prgOf = Object.fromEntries([...new Set(jobs.map(j => j.n))].map((n, i) => [n, built[i]]))
  const outs = await pool(jobs, 8, async (j) => {
    const raw = await emulate(prgOf[j.n], { video: j.v === 'vid', timeout: '600s', maxCycles: 100e6 })
    writeFileSync(join(PROOF, `inject${j.n}.${j.v}.txt`), raw, 'latin1')
    return raw
  })
  jobs.forEach((j, i) => {
    const x = verdictOf(outs[i], j.v, prgOf[j.n])
    let pass = false
    try { pass = !!j.ok(x) } catch { pass = false }
    results.push({ case: `inject ${j.n}, ${j.v}: ${j.what}`, pass, got: `${x.verdict} (${x.outcome}): ${[...x.invalid, ...x.failures].join('; ')}${x.records.length ? ` | ${x.records.slice(0, 2).map(y => `${y.section} ${y.kind}`).join('; ')}` : ''}` })
  })

  // Through the loader cart, as at step 10: the oracle is the clean build's cart run, and the decoder must read
  // $C000-$FFFF from the cart. Inject 3's wrong address lands on $C000-$FFFF, so A13 fits only against the cart's bytes.
  const cleanCart = await emulateCart(cleanPrg, { timeoutMs: 600000 })
  writeFileSync(join(PROOF, 'clean.cart.txt'), cleanCart, 'latin1')
  const cartOracle = oracleOf(cleanCart)
  const cartCfg = (prg) => ({ seedName: 'A', passes: P, hw: 0xFF, cart: true, k0: fileSum(prg), oracle: cartOracle })
  const sameAsCart = (x, secs) => Object.keys(cartOracle.sections).map(Number).filter(n => !secs.includes(n))
    .every(n => x.sections[n] && x.sections[n].chances === cartOracle.sections[n].chances && x.sections[n].fails === cartOracle.sections[n].fails && x.sections[n].sum === cartOracle.sections[n].sum)
  {
    const x = check(cleanCart, cartCfg(cleanPrg))
    results.push({ case: 'clean, through the cart', pass: x.valid && x.verdict === 'clean' && /K$/.test(x.rom_sums ?? ''), got: `${x.verdict}: ${x.rom_sums} ${[...x.invalid, ...x.failures].join('; ')}` })
  }
  for (const [n, what, ok] of [
    [1, 'D5 flipped in one PTR-ROM first read, through the cart', x => x.verdict === 'fail' && sameAsCart(x, [2]) && one(x, 2) && x.records[0].flipped === 0x20],
    [3, 'A13 wrong on one OPND-ROM first read, through the cart', x => x.verdict === 'fail' && sameAsCart(x, [4]) && one(x, 4) && x.records[0].address.some(a => a.startsWith('A13 '))]
  ]) {
    const raw = await emulateCart(prgOf[n], { timeoutMs: 600000 })
    writeFileSync(join(PROOF, `inject${n}.cart.txt`), raw, 'latin1')
    const x = check(raw, cartCfg(prgOf[n]))
    let pass = false
    try { pass = !!ok(x) } catch { pass = false }
    results.push({ case: `inject ${n}, cart: ${what}`, pass, got: `${x.verdict} (${x.outcome}): ${[...x.invalid, ...x.failures].join('; ')}${x.records.length ? ` | ${x.records.slice(0, 2).map(y => `${y.section} ${y.kind}`).join('; ')}` : ''}` })
  }

  // The host's own rules, on edited copies of the clean output
  const base = clean.novid.raw
  const cutAfter = (ch, k) => {                              // the checker sends '*' and '.' only as markers
    let i = base.indexOf('CHECKER ')
    for (let seen = 0; seen < k; seen++) i = base.indexOf(ch, i + 1)
    return base.slice(0, i + 1)
  }
  const relined = (re, f) => base.replace(re, (line) => withSum(f(line.replace(/~[0-9A-F]{2}$/, ''))))
  const damage = (re) => base.replace(re, (line) => line.replace(/([0-9A-F!])~/, (m, d) => `${d === '0' ? '1' : '0'}~`))
  // Three PTR-ROM mismatches, reported consistently in C 02, T and three R lines; with C 02 damaged if asked
  const withMismatches = (spoil) => {
    let t = base.replace(/^C 02 [^\r]*/m, (l) => withSum(l.replace(/~[0-9A-F]{2}$/, '').replace(/^(C 02 \S+) 00000000 /, '$1 00000003 ')))
    t = t.replace(/^T [^\r]*/m, withSum('T 00000003'))
    const recs = ['R 02 0003 C012 9F 8F 8F 12 B1', 'R 02 0005 D134 3E 1E 1E 34 B1', 'R 02 0009 E256 7B 5B 5B 56 B1'].map(withSum).join('\r\n') + '\r\n'
    t = t.replace(/^K1 /m, recs + 'K1 ')
    return spoil ? t.replace(/^(C 02 [^\r]*?)([0-9A-F])~/m, (m, a, d) => `${a}${d === '0' ? '1' : '0'}~`) : t
  }
  const [cartLo, cartHi] = romSums(true).map(v => hex(v, 4))
  const HOST = [
    ['cut after the 8th \'.\'', cutAfter('.', 8), x => x.verdict === 'invalid' && x.outcome === 'stopped'],
    ['cut after the 9th \'*\'', cutAfter('*', 9), x => x.verdict === 'fail' && x.outcome === 'crash in FLOW-ROM'],
    ['the 8th \'.\', then the BIOS banner', cutAfter('.', 8) + '\r\nAC6502 BIOS v2.2\r\n', x => x.verdict === 'invalid' && x.outcome === 'reset'],
    ['the 8th \'.\', then bytes the checker never sends', cutAfter('.', 8) + 'Q@#', x => x.verdict === 'fail' && x.outcome === 'crash'],
    ['the 8th \'.\', then a line cut off', cutAfter('.', 8) + 'P 00', x => x.verdict === 'invalid' && x.outcome === 'stopped'],
    ['the end mark, then BASIC\'s OK', base + '\r\nOK\r\n', x => x.verdict === 'clean'],
    ['the end mark, then the loader cart\'s prompt and NAKs', base + '\r\nXMODEM RX READY\r\n\x15\x15', x => x.verdict === 'clean'],
    ['the 3rd \'*\', BASIC\'s error, and the checker run again', cutAfter('*', 3) + '\r\n?SYNTAX ERROR IN 10\r\nOK\r\nRUN\r\n' + base.slice(base.indexOf('\r\nCHECKER ')), x => x.verdict === 'fail' && x.outcome === 'crash in FLOW-ROM' && has(x, /started again/)],
    ['the 3rd \'.\', BASIC\'s error, and the checker run again', cutAfter('.', 3) + '\r\n?SYNTAX ERROR IN 10\r\nOK\r\nRUN\r\n' + base.slice(base.indexOf('\r\nCHECKER ')), x => x.verdict === 'fail' && x.outcome === 'crash' && has(x, /started again/)],
    ['the seed changed', relined(/^S [^\r]*/m, l => l.replace('S ACE1', 'S 5EED')), x => x.verdict === 'invalid'],
    ['the hardware changed', relined(/^S [^\r]*/m, l => l.replace('H 7F', 'H 7E')), x => x.verdict === 'invalid'],
    ['K0 changed', relined(/^K0 [^\r]*/m, () => 'K0 1234'), x => x.verdict === 'invalid'],
    ['the M line: the same wrong sums twice', relined(/^M [^\r]*/m, () => 'M 1111 2222 1111 2222 A'), x => x.verdict === 'fail' && has(x, /same wrong sums twice/)],
    ['the M line: the cart\'s sums, with no cart', relined(/^M [^\r]*/m, () => `M ${cartLo} ${cartHi} ${cartLo} ${cartHi} K`), x => x.verdict === 'invalid' && x.invalid.some(m => /a cart is in/.test(m))],
    ['a C line damaged', base.replace(/^C 05 (\S+)/m, (l, c) => `C 05 ${c.slice(0, -1)}${c.at(-1) === '0' ? '1' : '0'}`), x => x.verdict === 'fail' && x.damaged_lines === 1 && x.output_only],
    ['the K1 line damaged', damage(/^K1 [^\r]*/m), x => x.verdict === 'fail' && x.outcome === 'completed' && x.output_only],
    ['the T line damaged', damage(/^T [^\r]*/m), x => x.verdict === 'fail' && x.outcome === 'completed' && x.output_only],
    ['the end mark damaged', damage(/^!~21/m), x => x.verdict === 'fail' && x.outcome === 'completed' && x.output_only],
    ['an XOFF among the markers of a finished run', cutAfter('.', 3) + '\x13' + base.slice(cutAfter('.', 3).length), x => x.verdict === 'fail' && x.outcome === 'completed' && !x.output_only && has(x, /bytes the checker never sends/)],
    ['a P line with 5 mismatches, then a stop with nothing after', cutAfter('.', 8) + withSum('P 0008 00000005') + '\r\n', x => x.verdict === 'fail' && has(x, /5 mismatches were reported before it stopped/) && has(x, /after the failures above/) && !x.output_only],
    ['a damaged line, then a stop with nothing after', cutAfter('.', 8) + 'P 0008 0000000~00\r\n*.', x => x.verdict === 'fail' && has(x, /damaged output/) && has(x, /after the failures above/) && x.output_only],
    ['3 mismatches in section 2 (C, T and 3 records), and C 02 damaged', withMismatches(true), x => x.verdict === 'fail' && !x.output_only && has(x, /3 mismatches were reported/)],
    ['the same, with C 02 intact', withMismatches(false), x => x.verdict === 'fail' && !x.output_only && has(x, /section 2 \(PTR-ROM\): 3 mismatches/)],
    ['a mismatch added to section 6 and T', relined(/^C 06 [^\r]*/m, l => l.replace(/ 00000000 /, ' 00000001 ')).replace(/^T [^\r]*/m, withSum('T 00000001')), x => x.verdict === 'fail' && has(x, /records, but T/)]
  ]
  // The host stopping a run: cut after a '*' half a second after the last marker (still running: invalid), or five
  // seconds after it (the checker had stopped: a crash in FLOW-ROM)
  for (const [ms, what, ok] of [[500, 'Ctrl-C between a \'*\' and its \'.\', 0.5 s after the last progress', x => x.verdict === 'invalid' && x.outcome === 'stopped'],
    [5000, 'Ctrl-C after a \'*\', 5 s after the last progress', x => x.verdict === 'fail' && x.outcome === 'crash in FLOW-ROM']]) {
    const x = check(cutAfter('*', 9), { ...cfgOf('novid', cleanPrg), hostStop: { by: 'Ctrl-C', lastProgressMs: ms } })
    results.push({ case: `host: ${what}`, pass: !!ok(x), got: `${x.verdict} (${x.outcome}): ${[...x.invalid, ...x.failures].join('; ')}` })
  }
  for (const [what, raw, ok] of HOST) {
    const x = check(raw, cfgOf('novid', cleanPrg))
    let pass = false
    try { pass = !!ok(x) } catch { pass = false }
    results.push({ case: `host: ${what}`, pass, got: `${x.verdict} (${x.outcome}): ${[...x.invalid, ...x.failures].join('; ')}` })
  }
  writeFileSync(join(BUILD, 'PROOF.json'), JSON.stringify({ when: new Date().toISOString(), source_sha256: sha256(join(CHECKER, 'checker.asm')),
    host_sha256: sha256(fileURLToPath(import.meta.url)), passes: P, results }, null, 2) + '\n')
  for (const x of results) console.log(`${x.pass ? 'PASS' : 'FAIL'}  ${x.case}\n      ${x.got}`)
  const failed = results.filter(x => !x.pass).length
  console.log(`\n${results.length - failed} of ${results.length} pass`)
  if (failed) process.exit(1)
}

// ---- The FLOW-ROM sweep: what a 0 read as 1 in a pad's high byte does, in every one of a pass's 64 transfers -------
async function sweep () {
  notFrozen('sweep')
  makePads()
  const dir = join(BUILD, 'sweep')
  mkdirSync(dir, { recursive: true })
  const SP = 4
  const tracePrg = assemble(join(dir, 'trace.prg'), { SEED: '$ACE1', PASSES: SP, INJECT: 98, INJ_PASS: 1 })
  const trace = [...(await emulate(tracePrg, { video: false, timeout: '600s', maxCycles: 60e6 })).matchAll(/\[([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})\]/g)]
    .map(m => ({ cnt: parseInt(m[1], 16), hi: parseInt(m[2], 16), lo: parseInt(m[3], 16), shape: SHAPES[parseInt(m[4], 16)] }))
  if (trace.length !== 64) throw new Error(`the trace has ${trace.length} transfers, not 64`)
  const cleanPrg = assemble(join(dir, 'clean.prg'), { SEED: '$ACE1', PASSES: SP })
  const oracle = {}
  for (const v of ['novid', 'vid']) oracle[v] = oracleOf(await emulate(cleanPrg, { video: v === 'vid', timeout: '600s', maxCycles: 60e6 }))
  const jobs = []
  for (const t of trace) for (let b = 0; b < 8; b++) if (!(t.hi & (1 << b))) jobs.push({ ...t, bit: b })
  const prgs = await pool(jobs, 8, async (j) => assemble(join(dir, `c${hex(j.cnt)}b${j.bit}.prg`), { SEED: '$ACE1', PASSES: SP, INJECT: 99, INJ_PASS: 1, INJ_CNT: `$${hex(j.cnt)}`, INJ_OR: `$${hex(1 << j.bit)}` }))
  const runs = await pool(jobs.flatMap((j, i) => ['novid', 'vid'].map(v => ({ i, v }))), 8, async ({ i, v }) => {
    const raw = await emulate(prgs[i], { video: v === 'vid', timeout: '600s', maxCycles: 60e6 })
    writeFileSync(prgs[i].replace(/\.prg$/, `.${v}.txt`), raw, 'latin1')
    const x = check(raw, { seedName: 'A', passes: SP, hw: v === 'vid' ? 0xFF : 0x7F, cart: false, k0: fileSum(prgs[i]), oracle: oracle[v] })
    const cls = x.verdict === 'clean' ? 'came back, nothing wrong (missed)'
      : x.verdict === 'invalid' ? `INVALID: ${x.invalid.join('; ')}`
        : x.output_only ? `OUTPUT ONLY (close would repeat it): ${x.failures.join('; ')}`
        : x.outcome === 'crash in FLOW-ROM' ? `crash in FLOW-ROM${x.brk ? ' (BRK)' : ''}`
          : x.outcome === 'completed' && x.records.some(y => y.section === 'FLOW-ROM') ? 'came back with registers wrong (caught)'
            : `other: ${x.outcome}: ${x.failures.slice(0, 2).join('; ')}`
    return { i, v, cls }
  })
  const results = jobs.map((j, i) => ({ cnt: hex(j.cnt), pad: `$${hex(j.hi)}${hex(j.lo)}`, shape: j.shape, bit: `D${j.bit}`,
    misread: `$${hex(j.hi | (1 << j.bit))}${hex(j.lo)}`, novid: runs.find(x => x.i === i && x.v === 'novid').cls, vid: runs.find(x => x.i === i && x.v === 'vid').cls }))
  const tally = (v) => results.reduce((m, x) => { const k = x[v].replace(/ \(BRK\)$/, ''); m[k] = (m[k] ?? 0) + 1; return m }, {})
  const disagree = results.filter(x => x.novid.replace(/ \(BRK\)$/, '') !== x.vid.replace(/ \(BRK\)$/, ''))
  const summary = { when: new Date().toISOString(), source_sha256: sha256(join(CHECKER, 'checker.asm')), transfers: 64, misreads: jobs.length,
    no_video: tally('novid'), video: tally('vid'), video_and_no_video_disagree: disagree.length, results }
  writeFileSync(join(BUILD, 'SWEEP.json'), JSON.stringify(summary, null, 1) + '\n')
  console.log(JSON.stringify({ misreads: jobs.length, no_video: summary.no_video, video: summary.video, disagree: disagree.length }, null, 2))
  for (const x of disagree.slice(0, 10)) console.log(`  disagree: ${JSON.stringify(x)}`)
}

// ---- On the ACE ---------------------------------------------------------------------------------------------------
async function run (step, seedName, { label, hw, cart }) {
  checkFrozen()
  const cfg = runConfig(step, seedName, { hw, cart })
  const { Ace } = await import(ACE_LIB)
  const built = buildInfo()
  const prgFile = join(BUILD, `checker-${seedName}.prg`)
  if (sha256(prgFile) !== built.programs[seedName].sha256) throw new Error(`${prgFile} isn't the build in BUILD.json`)
  const prg = readFileSync(prgFile)
  const started = new Date()
  const stamp = started.toISOString().replace(/[:.]/g, '-').slice(0, 19)
  const dir = join(LOGS, `step${step}-${stamp}-${seedName}${label ? '-' + label.replace(/\W+/g, '_') : ''}`)
  mkdirSync(dir, { recursive: true })
  const rawFile = join(dir, 'raw.txt')
  writeFileSync(rawFile, '')
  const ace = Ace.open()
  let ended = 'the end mark'
  let stoppedAt = 0
  let lastProgressAt = 0
  // Ctrl-C stops the run and still checks and saves what came (twice quits at once). caffeinate keeps the Mac awake
  // until this process ends: a Mac that sleeps mid-run damages the output.
  // progress.json beside raw.txt: the checker's last progress, and when and how the host stopped the run, kept up as
  // the run goes, so that `check --save` can tell a run the host cut (a second Ctrl-C, a closed terminal) from a crash.
  const progressFile = join(dir, 'progress.json')
  const mark = { last_progress: null, stopped: null, by: null }
  let markWritten = 0
  const writeMark = (force) => {
    if (!force && Date.now() - markWritten < 500) return
    writeFileSync(progressFile, JSON.stringify(mark) + '\n')
    markWritten = Date.now()
  }
  let interrupted = false
  let interruptedBy = 'Ctrl-C'
  const onSignal = (by) => () => {
    if (interrupted) {
      mark.stopped = new Date().toISOString()
      mark.by = interruptedBy
      writeMark(true)
      process.exit(130)
    }
    interrupted = true
    interruptedBy = by
    mark.stopped = new Date().toISOString()
    mark.by = by
    writeMark(true)
    console.log(`\n${by}: stopping, then checking and saving what came (again quits at once)`)
  }
  const handlers = { SIGINT: onSignal('Ctrl-C'), SIGHUP: onSignal('a closed terminal'), SIGTERM: onSignal('a terminate signal') }
  for (const [sig, h] of Object.entries(handlers)) process.on(sig, h)
  try { spawn('caffeinate', ['-i', '-w', String(process.pid)], { detached: true, stdio: 'ignore' }).unref() } catch {}
  try {
    const onBlock = (n, of) => { if (n === of || n % 8 === 0) process.stdout.write(`\r  block ${n}/${of}`) }
    if (cfg.cart) {
      console.log('waiting for the loader cart\'s NAK (power on or reset the ACE now if it isn\'t waiting) ...')
      await ace.waitFor(buf => buf.includes(0x15), 600000)
      await ace.xmodemSend(prg, onBlock)                       // the cart calls the program as soon as it has it
    } else {
      ace.write([0x18, 0x18, 0x18])
      await sleep(2000)
      ace.write('\r')
      await sleep(800)
      ace.drain()
      await ace.load(prg, { onBlock })                         // LOAD over XMODEM
      if (interrupted) throw new Error('Ctrl-C during the upload: RUN not typed; the ACE is at BASIC')
      ace.drain()
      await ace.type('RUN\r')
    }
    // From here nothing is cleared: every byte goes to raw.txt as it comes.
    console.log(`\nrunning (about 13 minutes; '*' and '.' mark each pass)`)
    // Silence is timed on the checker's progress (pass markers and good lines), not on bytes: the loader cart's NAKs,
    // its XMODEM prompt and BASIC's OK aren't the checker running.
    let saved = 0
    let quietSince = Date.now()
    let lastProgress = -1
    stoppedAt = Date.now()
    lastProgressAt = Date.now()
    const deadline = Date.now() + 45 * 60000
    for (;;) {
      if (ace.rx.length > saved) {
        appendFileSync(rawFile, ace.rx.subarray(saved))
        saved = ace.rx.length
      }
      const pr = parse(ace.rx.toString('latin1'))
      const progress = pr.stars + pr.dots + pr.lines.length
      if (progress !== lastProgress) {
        lastProgress = progress
        quietSince = Date.now()
        lastProgressAt = quietSince
        mark.last_progress = new Date(quietSince).toISOString()
        writeMark(false)
        process.stdout.write(`\r  ${pr.dots} passes `)
      }
      if (pr.h.done) break
      if (interrupted) { ended = interruptedBy; stoppedAt = Date.parse(mark.stopped); break }
      if (Date.now() - quietSince > 30000) { ended = 'no progress from the checker for 30 s'; break }
      if (Date.now() > deadline) {
        ended = 'the 45-minute deadline'
        stoppedAt = Date.now()
        mark.stopped = new Date(stoppedAt).toISOString()
        mark.by = ended
        break
      }
      await sleep(250)
    }
    await sleep(300)                                           // the end mark's own line end
    if (ace.rx.length > saved) appendFileSync(rawFile, ace.rx.subarray(saved))
  } finally {
    ace.close()
    for (const [sig, h] of Object.entries(handlers)) process.off(sig, h)
    writeMark(true)
  }
  const hostStop = mark.stopped && mark.by ? { by: mark.by, lastProgressMs: stoppedAt - lastProgressAt } : null
  const x = check(readFileSync(rawFile, 'latin1'), { ...cfg, hostStop })
  const summary = { step: cfg.step, seed: seedName, label: label ?? '', parts: cfg.parts, hw_expected: `$${hex(cfg.hw)}`,
    cart: cfg.cart, started: started.toISOString(), finished: new Date().toISOString(), ended_on: ended,
    ...provenance(seedName), ...x }
  writeFileSync(join(dir, 'summary.json'), JSON.stringify(summary, null, 2) + '\n')
  report(summary)
  console.log(`\nsaved ${dir}`)
}

function report (x) {
  console.log(`\nstep ${x.step}, seed ${x.seed}: ${x.verdict.toUpperCase()} (${x.outcome})${x.hw ? `, HW ${x.hw}` : ''}; core ${x.core}, devices ${x.devices}`)
  for (const p of x.invalid) console.log(`  invalid: ${p}`)
  for (const p of x.failures) console.log(`  fail: ${p}`)
  for (const p of x.anomalies) console.log(`  note: ${p}`)
  if (x.output_only) console.log('  note: every failure is damaged output: BUILDUP.md repeats this run once before it counts')
  for (const [n, s] of Object.entries(x.sections)) {
    if (!s.chances && Number(n) >= 10) continue
    console.log(`  ${String(n).padStart(2)} ${s.name.padEnd(9)} chances ${String(s.chances).padStart(9)}  mismatches ${String(s.fails).padStart(5)}  sum ${s.sum}`)
  }
  for (const [k, n] of Object.entries(x.kinds)) console.log(`  ${String(n).padStart(4)} x ${k}`)
  for (const r of x.records.slice(0, 12)) console.log(`  R ${r.section} pass ${r.pass} ${r.address}: ${r.kind}`)
  if (x.records.length > 12) console.log(`  ... ${x.records.length - 12} more records in summary.json`)
}

// ---- Freezing ---------------------------------------------------------------------------------------------------------
// Everything a run's verdict depends on: the programs, the sources they came from (this file included: the rules
// live here), the oracle, the proof and the sweep. BUILDUP.md: after the first run nothing changes in place.
const FROZEN = join(BUILD, 'FROZEN.json')
function frozenFiles () {
  return {
    'checker/build/checker-A.prg': join(BUILD, 'checker-A.prg'),
    'checker/build/checker-B.prg': join(BUILD, 'checker-B.prg'),
    'checker/checker.asm': join(CHECKER, 'checker.asm'),
    'checker/pads.py': join(CHECKER, 'pads.py'),
    'bu.mjs': fileURLToPath(import.meta.url),
    'checker/build/oracle-A.txt': join(BUILD, 'oracle-A.txt'),
    'checker/build/oracle-B.txt': join(BUILD, 'oracle-B.txt'),
    'checker/build/oracle-A-cart.txt': join(BUILD, 'oracle-A-cart.txt'),
    'checker/build/oracle-B-cart.txt': join(BUILD, 'oracle-B-cart.txt'),
    'checker/build/PROOF.json': join(BUILD, 'PROOF.json'),
    'checker/build/SWEEP.json': join(BUILD, 'SWEEP.json'),
    'checker/build/bios-2.2.0.bin': BIOS,
    'checker/build/CartReads-1M.crt': CART,
    'checker/build/BUILD.json': join(BUILD, 'BUILD.json'),
    'PICOVDP/tools/lib/ace.mjs': ACE_LIB                     // the serial library `run` drives the ACE with
  }
}

function freeze () {
  if (existsSync(FROZEN)) throw new Error(`${FROZEN} exists: a frozen build changes only by an amendment (BUILDUP.md)`)
  const built = buildInfo()
  const proof = JSON.parse(readFileSync(join(BUILD, 'PROOF.json'), 'utf8'))
  const sweepResult = JSON.parse(readFileSync(join(BUILD, 'SWEEP.json'), 'utf8'))
  if (built.source_sha256 !== sha256(join(CHECKER, 'checker.asm')) || built.pads_sha256 !== sha256(join(CHECKER, 'pads.py'))) {
    throw new Error('checker.asm or pads.py changed after the build: run build, oracle, prove and sweep again')
  }
  for (const s of Object.keys(SEEDS)) {
    if (sha256(join(BUILD, `checker-${s}.prg`)) !== built.programs[s].sha256) throw new Error(`checker-${s}.prg isn't the build in BUILD.json`)
  }
  if (!proof.results.every(x => x.pass)) throw new Error('PROOF.json has a failing case')
  if (proof.source_sha256 !== built.source_sha256) throw new Error('PROOF.json was made from another checker.asm')
  if (proof.host_sha256 !== sha256(fileURLToPath(import.meta.url))) throw new Error('PROOF.json was made by another bu.mjs: run prove again')
  if (sweepResult.source_sha256 !== built.source_sha256) throw new Error('SWEEP.json was made from another checker.asm: run sweep again')
  for (const s of Object.keys(SEEDS)) {
    const o = parse(readFileSync(join(BUILD, `oracle-${s}.txt`), 'latin1'))
    if (o.h.K0 !== parseInt(built.programs[s].k0, 16)) throw new Error(`oracle-${s}.txt isn't this build's`)
  }
  const files = Object.fromEntries(Object.entries(frozenFiles()).map(([k, f]) => [k, sha256(f)]))
  // A copy of every frozen file, so that one changed by accident can be put back rather than amended
  for (const [k, f] of Object.entries(frozenFiles())) {
    const copy = join(BUILD, 'frozen', k)
    mkdirSync(dirname(copy), { recursive: true })
    copyFileSync(f, copy)
  }
  const record = { frozen: new Date().toISOString(), version: BANNER, passes: PASSES,
    seeds: Object.fromEntries(Object.entries(SEEDS).map(([k, v]) => [k, `$${hex(v, 4)}`])),
    programs: built.programs, proof: `${proof.results.filter(x => x.pass).length} of ${proof.results.length}`,
    sweep: { misreads: sweepResult.misreads, no_video: sweepResult.no_video, video: sweepResult.video }, files }
  writeFileSync(FROZEN, JSON.stringify(record, null, 2) + '\n')
  console.log(`- **Frozen:** ${record.frozen.slice(0, 16).replace('T', ' ')} UTC, checker ${BANNER}, ${PASSES} passes a run.`)
  for (const s of Object.keys(SEEDS)) {
    const x = built.programs[s]
    console.log(`- **Seed ${s} (\`$${x.seed}\`):** \`${x.file}\`, ${x.bytes} bytes, K0 \`${x.k0}\`, SHA-256 \`${x.sha256}\``)
  }
  console.log(`- **Proof:** ${record.proof} (\`checker/build/PROOF.json\`). **Sweep:** ${sweepResult.misreads} misreads (\`SWEEP.json\`).`)
  console.log('- **Every file a verdict depends on,** by SHA-256, in `checker/build/FROZEN.json`:')
  for (const [k, h] of Object.entries(files)) console.log(`  - \`${k}\`: \`${h.slice(0, 16)}…\``)
  console.log('- Copies of them are in `checker/build/frozen/`. `run`, `check --save` and `close` refuse to work if any of them')
  console.log('  changes; `build`, `oracle`, `prove` and `sweep` refuse to run at all. A change after this point is an amendment.')
}

// Before a run, a saved check or a close: the frozen files are unchanged. Returns the freeze record, or null before
// the freeze (a run then is only a trial: `close` counts none made before the freeze).
function checkFrozen () {
  if (!existsSync(FROZEN)) {
    console.log('note: not frozen yet (no checker/build/FROZEN.json): BUILDUP.md counts no run until it is')
    return null
  }
  const record = JSON.parse(readFileSync(FROZEN, 'utf8'))
  const changed = Object.entries(frozenFiles()).filter(([k, f]) => !existsSync(f) || sha256(f) !== record.files[k]).map(([k]) => k)
  if (changed.length) throw new Error(`changed since the freeze (${record.frozen}): ${changed.join(', ')}. Put the frozen copy back from checker/build/frozen/, or write an amendment (BUILDUP.md).`)
  return record
}

// What made a run, and under which freeze, for its summary: `close` counts only runs made after the freeze, by the
// frozen program and the frozen bu.mjs.
function provenance (seedName) {
  const built = buildInfo().programs[seedName]
  const frozen = existsSync(FROZEN) ? JSON.parse(readFileSync(FROZEN, 'utf8')).frozen : null
  return { program: { file: built.file, sha256: built.sha256, k0: built.k0, seed: built.seed },
    host_sha256: sha256(fileURLToPath(import.meta.url)), frozen }
}

// ---- Closing a step ---------------------------------------------------------------------------------------------------
function close (step, start, end, note) {
  if (!Number.isFinite(start) || !Number.isFinite(end)) throw new Error('give the step\'s VCC at TP1-TP2: --start V --end V')
  const frozen = checkFrozen()
  if (!frozen) throw new Error('not frozen: BUILDUP.md counts no run, and closes no step, until the checker is frozen')
  const lastClose = (n) => {
    const f = existsSync(LOGS) ? readdirSync(LOGS).filter(d => d.startsWith(`close-step${n}-`)).sort() : []
    return f.length ? JSON.parse(readFileSync(join(LOGS, f.at(-1)), 'utf8')) : null
  }
  // Only the runs since this step was last closed: a step repeated in a later sitting starts afresh
  const since = lastClose(step)?.closed ?? ''
  const all = existsSync(LOGS) ? readdirSync(LOGS).filter(d => d.startsWith(`step${step}-`) && existsSync(join(LOGS, d, 'summary.json')))
    .map(d => ({ dir: d, ...JSON.parse(readFileSync(join(LOGS, d, 'summary.json'), 'utf8')) })).filter(x => x.started > since) : []
  // Only runs made after the freeze, by the frozen program for their seed and the frozen bu.mjs
  const counts = (x) => x.started > frozen.frozen && x.frozen === frozen.frozen && x.host_sha256 === frozen.files['bu.mjs'] &&
    x.program?.sha256 === frozen.programs[x.seed]?.sha256
  const runs = all.filter(counts)
  const problems = []
  const notes = []
  const ignored = all.filter(x => !counts(x)).map(x => x.dir)
  if (ignored.length) notes.push(`not counted (before the freeze, or not the frozen program and bu.mjs): ${ignored.join(', ')}`)
  // Each seed's last valid run decides. One whose only failures are damaged output decides nothing alone: it is
  // repeated once with the same seed (BUILDUP.md, Decision rules). If an earlier valid run of that seed at this step
  // was output-only too, the damage recurred, and it counts as a failure.
  const decide = (s) => {
    const mine = runs.filter(x => x.seed === s && x.valid).sort((x, y) => x.started.localeCompare(y.started))
    const last = mine.at(-1)
    if (!last) { problems.push(`no valid run of seed ${s} yet`); return null }
    if (last.output_only && !mine.slice(0, -1).some(x => x.output_only)) {
      problems.push(`seed ${s}'s run failed only on damaged output: repeat it once (BUILDUP.md, Decision rules)`)
      return null
    }
    const forgiven = mine.slice(0, -1).filter(x => x.output_only).map(x => x.dir)
    return { dir: last.dir, verdict: last.verdict, outcome: last.outcome, failures: last.failures, repeated_after: forgiven,
      ...(last.output_only ? { note: 'damaged output again, after a repeat' } : {}) }
  }
  const a = decide('A')
  const b = decide('B')
  if (Math.abs(end - start) > 0.05) problems.push(`VCC moved ${(end - start).toFixed(3)} V during the step (more than 0.05 V): check the supply and repeat`)
  const base = String(step) === '0' ? start : lastClose(0)?.vcc.start ?? null
  if (base === null) notes.push('no base VCC yet: step 0 compares this step\'s with its own when it closes')
  else if (Math.abs(start - base) > 0.10) problems.push(`VCC ${start} V is ${(start - base).toFixed(3)} V from the base's ${base} V (more than 0.10 V): check the supply and repeat`)
  if (String(step) === '0') {
    const m1 = lastClose(-1)
    if (m1) notes.push(`step -1's VCC was ${m1.vcc.start} V, ${(m1.vcc.start - start).toFixed(3)} V from the base's${Math.abs(m1.vcc.start - start) > 0.10 ? ': more than 0.10 V, so the supply moved between them' : ''}`)
  }
  const verdict = problems.length ? 'not closed' : (a.verdict === 'fail' || b.verdict === 'fail') ? 'FAIL' : 'clean'
  const record = { step: String(step), closed: new Date().toISOString(), parts: STEPS[step]?.parts ?? '', vcc: { start, end, base },
    runs: { A: a, B: b }, verdict, problems, notes, note: note ?? '' }
  console.log(JSON.stringify(record, null, 2))
  if (problems.length) { console.log(`\nstep ${step} not closed:\n  ${problems.join('\n  ')}`); process.exit(1) }
  const stamp = record.closed.replace(/[:.]/g, '-').slice(0, 19)
  writeFileSync(join(LOGS, `close-step${step}-${stamp}.json`), JSON.stringify(record, null, 2) + '\n')
  if (!existsSync(STEPS_MD)) {
    writeFileSync(STEPS_MD, '# STEPS: one row per step closed (bu.mjs close)\n\n| Step | Closed (UTC) | Parts | VCC start → end | Run A | Run B | Step | Note |\n|---|---|---|---|---|---|---|---|\n')
  }
  const cell = (x) => `${x.verdict}${x.failures.length ? `: ${x.failures[0].replace(/\|/g, '/')}${x.failures.length > 1 ? ` (+${x.failures.length - 1})` : ''}` : ''}${x.repeated_after.length ? ` (a repeat: ${x.repeated_after.length} run${x.repeated_after.length > 1 ? 's' : ''} before it failed only on damaged output)` : ''}`
  appendFileSync(STEPS_MD, `| ${step} | ${record.closed.slice(0, 16).replace('T', ' ')} | ${record.parts} | ${start} → ${end} V | ${cell(a)} | ${cell(b)} | **${verdict}** | ${(note ?? '').replace(/\|/g, '/')} |\n`)
  console.log(`\nstep ${step}: ${verdict}; STEPS.md has its row`)
}

// ---- Commands -----------------------------------------------------------------------------------------------------
const [cmd, ...args] = process.argv.slice(2)
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined }
const hwOpt = () => opt('--hw') === undefined ? undefined : parseInt(opt('--hw'), 16)
const cartOpt = () => args.includes('--cart') ? true : undefined
if (cmd === 'build') build()
else if (cmd === 'oracle') await oracle()
else if (cmd === 'prove') await prove()
else if (cmd === 'sweep') await sweep()
else if (cmd === 'run') await run(args[0], args[1], { label: opt('--label'), hw: hwOpt(), cart: cartOpt() })
else if (cmd === 'check') {
  // With --save, the summary goes beside the raw file, as `run` would have written it (for a run stopped some other
  // way, so that `close` sees it). The start time comes from the run's folder name.
  if (args.includes('--save')) checkFrozen()
  const cfg = runConfig(args[1], args[2], { hw: hwOpt(), cart: cartOpt() })
  const stamp = /-(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})-/.exec(dirname(args[0]))
  // progress.json, if `run` left one: a run the host stopped (a second Ctrl-C, a closed terminal) is judged as such
  const markFile = join(dirname(args[0]), 'progress.json')
  const mark = existsSync(markFile) ? JSON.parse(readFileSync(markFile, 'utf8')) : null
  const hostStop = mark?.stopped && mark.by && mark.last_progress ? { by: mark.by, lastProgressMs: Date.parse(mark.stopped) - Date.parse(mark.last_progress) } : null
  const summary = { step: cfg.step, seed: args[2], label: opt('--label') ?? '', parts: cfg.parts, hw_expected: `$${hex(cfg.hw)}`,
    cart: cfg.cart, started: stamp ? `${stamp[1]}T${stamp[2]}:${stamp[3]}:${stamp[4]}.000Z` : statSync(args[0]).mtime.toISOString(),
    checked: new Date().toISOString(), ended_on: hostStop ? `${hostStop.by} (from progress.json)` : 'checked afterwards',
    ...provenance(args[2]), ...check(readFileSync(args[0], 'latin1'), { ...cfg, hostStop }) }
  report(summary)
  if (args.includes('--save')) {
    writeFileSync(join(dirname(args[0]), 'summary.json'), JSON.stringify(summary, null, 2) + '\n')
    console.log(`\nsaved ${join(dirname(args[0]), 'summary.json')}`)
  }
} else if (cmd === 'close') close(args[0], Number(opt('--start')), Number(opt('--end')), opt('--note'))
else if (cmd === 'freeze') freeze()
else if (cmd) {
  console.error('usage: node bu.mjs build | oracle | prove | sweep | run STEP A|B [--label TEXT] [--hw HH] [--cart] |\n' +
    '       check FILE STEP A|B [--hw HH] [--cart] [--save] | close STEP --start V --end V [--note TEXT] | freeze')
  process.exit(2)
}
