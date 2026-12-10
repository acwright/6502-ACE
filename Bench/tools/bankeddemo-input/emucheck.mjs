#!/usr/bin/env node
// BankedDemo (2026-11-21): check a BankedDemo DIAG image's input handling in AC6502-EMULATOR.
//
//   node emucheck.mjs IMAGE.crt [--vdp picovdp|tms9918a]
//
// Runs the emulator headless and realtime with its debug server, feeds serial
// through stdin, presses joystick 1 and keys through `6502 dbg input`, and counts
// the `S xx p` / `J xx p` lines the DIAG build prints. Each check prints PASS or
// FAIL with the lines it saw.
import { spawn, execFileSync } from 'node:child_process'

const image = process.argv[2]
const vdp = process.argv.includes('--vdp') ? process.argv[process.argv.indexOf('--vdp') + 1] : 'picovdp'
const SIDE = process.env.SIDE ?? 'b' // side b is VIA port B, joystick 1, which BankedDemo reads
const PORT = String(47000 + Math.floor(Math.random() * 900))
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const emu = spawn('6502', ['run', '--headless', '--realtime', '--console', 'video', '--vdp', vdp,
  '--cart', image, '--debug', '--debug-port', PORT, '--timeout', '120s'], { stdio: ['pipe', 'pipe', 'pipe'] })
let out = ''
emu.stdout.on('data', (d) => { out += d.toString('latin1') })
const dbg = (cmd, ...args) => execFileSync('6502', ['dbg', cmd, ...args, '--port', PORT], { encoding: 'utf8' })

let mark = 0
const since = () => out.slice(mark).split(/\r?\n/).filter((l) => /^[SJ] [0-9A-F]{2} \d$/.test(l))
const begin = () => { mark = out.length }
let failed = 0
// After a step the bank register's shadow ($3A) must name the picture ($3F): ShowPicture draws from the bank in
// A, and a DIAG build once drew bank $0A, blank flash, for every step (a white screen on the ACE, 2026-11-21).
function bankOK() {
  const b = [...dbg('mem', '0x3A', '6').matchAll(/\b[0-9A-F]{2}\b/gi)].map((m) => parseInt(m[0], 16))
  return b.length >= 6 && b[b.length - 6] === b[b.length - 1] ? '' : ` (bank/picture ${JSON.stringify(dbg('mem', '0x3A', '6').trim())})`
}
function check(name, lines, want) {
  const bank = lines.length ? bankOK() : ''
  const ok = JSON.stringify(lines) === JSON.stringify(want) && !bank
  if (!ok) failed++
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}: ${lines.join(' | ') || '(nothing)'}${ok ? '' : `   wanted ${want.join(' | ')}${bank}`}`)
}

process.on('exit', () => emu.kill())
emu.on('exit', (code) => { if (!finished) { console.error(`emulator exited early (${code}): ${err}`); process.exit(2) } })
let err = ''
emu.stderr.on('data', (d) => { err += d })
let finished = false
await sleep(4000) // boot to the gallery
// Serial: one byte, one step; `,` back one.
begin(); emu.stdin.write('A'); await sleep(1500)
check('serial A steps once', since(), ['S 41 1'])
begin(); emu.stdin.write(','); await sleep(1500)
check('serial , steps back once', since(), ['S 2C 0'])

// Stick: BankedDemo takes the step when the stick comes back to center, so a push
// held for a second steps nothing while held and exactly once on release.
begin(); dbg('input', 'joystick', '--side', SIDE, 'right'); await sleep(1000)
check('stick right, held 1 s: no step while held', since(), [])
begin(); dbg('input', 'joystick', '--side', SIDE); await sleep(1000)
check('stick right released: one step', since(), ['J 7F 1'])
begin(); dbg('input', 'joystick', '--side', SIDE, 'left'); await sleep(300); dbg('input', 'joystick', '--side', SIDE); await sleep(1000)
check('stick left, short push, steps back once', since(), ['J BF 0'])

// Keyboard: a key typed at the machine's own keyboard steps the gallery.
begin(); dbg('input', 'type', 'B'); await sleep(1500)
check('keyboard B steps once', since(), ['S 42 1'])

if (process.env.RAW) console.log(JSON.stringify(out))
finished = true
emu.kill()
console.log(failed ? `${failed} failed` : 'all passed')
process.exit(failed ? 1 : 0)
