#!/usr/bin/env node
// The GPIO Card's 65C22 on the ACE's bus slot (J18), at IO 6 ($9400) with the ACE's own VIA
// switched off (IO6 open on SW69): 6502-DEV's dev-via test, the same .prg, run as on the DEV.
// Each run: every read-back register (DDRB, DDRA, T1LL, T1LH, SR) written and read with every
// value, 80 passes (102,400 writes); then timer 1 read twice, 8 cycles apart, 256 times; then
// timer 1 run out and its IFR bit 6 read. A pass: 80 passes, 0 wrong, 0 pairs not 8, IFR bit 6.
//
//   node via.mjs [RUNS]      loads dev-via.prg once over XMODEM, then SYS 2060 RUNS times (default 12)
//
// The .prg is 6502-DEV Firmware/DB Controller/bench/build/dev-via.prg (source bench/programs/dev-via.asm);
// its results block is at $08CB-$08DF (dev-via.lbl). Each run is appended to runs.jsonl here.

import { appendFileSync, readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { Ace } from '../../../Tools/bench/lib/ace.mjs'

// --prg FILE.prg: another build of the same layout, such as ace-via.asm here (for the ACE's own VIA, U2, whose
// ports carry the keyboard encoders: no DDR writes). The results block's address comes from the .lbl beside it.
const args = process.argv.slice(2)
const prgAt = args.indexOf('--prg')
const PRG = prgAt >= 0 ? args.splice(prgAt, 2)[1] : '/Users/acwright/Developer/Kicad/6502-DEV/Firmware/DB Controller/bench/build/dev-via.prg'
const LBL = readFileSync(PRG.replace(/\.prg$/, '.lbl'), 'utf8')
const RESULTS = parseInt(/^al ([0-9A-F]+) \.results$/m.exec(LBL)[1], 16)
const SIZE = 21 // results .. done
const OFF = { misses: 0, passes: 2, timingMisses: 4, offCount: 6, offs: 7, lastDiff: 15, ifr: 16, done: 20 }
const runs = Number(args[0] ?? 12)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const data = readFileSync(PRG)
const sha = createHash('sha256').update(data).digest('hex')
const ace = Ace.open()

async function line(text, timeoutMs = 30000) {
  ace.drain()
  await ace.type(`POKE 774,PEEK(774)OR2:${text}\r`)
  await ace.waitFor(/\r\nOK\r\n/, timeoutMs)
  const out = ace.rx.toString('latin1').replace(/\r/g, '')
  ace.drain()
  return out.slice(out.indexOf('\n') + 1).replace(/\nOK\n$/, '').trim()
}

try {
  console.log(`${PRG.split('/').pop()} ${data.length} bytes, sha256 ${sha.slice(0, 16)}..., results at $${RESULTS.toString(16)}`)
  await line('POKE 774,2')
  console.log(`HW_PRESENT: ${await line('PRINT PEEK(781)')}`)
  // a 65C22 answering at IO 6: T1LL ($9406) written and read back; the ports aren't touched
  const probe = await line('POKE 37894,85:A=PEEK(37894):POKE 37894,170:PRINT A;PEEK(37894)')
  console.log(`T1LL written 85 then 170, read back: ${probe}`)
  if (probe.trim().split(/\s+/).map(Number).join() !== '85,170') throw new Error('no 65C22 answering at IO 6')
  ace.drain()
  await ace.type('NEW\r')
  await sleep(500)
  ace.drain()
  await ace.type('LOAD\r')
  await ace.waitFor((buf) => buf.includes(0x15), 15000)
  await ace.xmodemSend(data)
  await sleep(1500)
  ace.drain()
  for (let run = 1; run <= runs; run++) {
    const t0 = Date.now()
    await line('SYS 2060', 120000)
    const ms = Date.now() - t0
    const out = await line(`FOR I=0 TO ${SIZE - 1}:PRINT PEEK(${RESULTS}+I);:NEXT`)
    const b = out.trim().split(/\s+/).map(Number)
    const w = (o) => b[o] | (b[o + 1] << 8)
    const r = {
      run,
      misses: w(OFF.misses),
      passes: w(OFF.passes),
      timingMisses: w(OFF.timingMisses),
      offs: b.slice(OFF.offs, OFF.offs + Math.min(b[OFF.offCount], 8)),
      lastDiff: b[OFF.lastDiff],
      ifr: b[OFF.ifr],
      done: b[OFF.done],
      ms,
    }
    r.ok = r.done === 0xa5 && r.passes === 80 && r.misses === 0 && r.timingMisses === 0 && (r.ifr & 0x40) !== 0
    console.log(`run ${run}: ${r.passes} passes, ${r.misses} read back wrong; timer pairs not 8: ${r.timingMisses}` +
      `${r.offs.length ? ` (${r.offs.join(', ')})` : ''}, last ${r.lastDiff}; IFR $${r.ifr.toString(16)}; ${r.ok ? 'PASS' : 'FAIL'} (${ms} ms)`)
    appendFileSync(new URL('runs.jsonl', import.meta.url), `${JSON.stringify({ at: new Date().toISOString(), prg: PRG.split('/').pop(), prgSha256: sha, ...r })}\n`)
  }
} finally {
  ace.close()
}
