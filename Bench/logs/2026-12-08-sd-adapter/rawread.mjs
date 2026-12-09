// Read Sectors ($20) straight through the adapter's registers from a BASIC program, one
// sector at a time: status, error, polls until BSY cleared, and the sector's byte sum.
// Reads only. node rawread.mjs FIRST_LBA COUNT
import { appendFileSync } from 'node:fs'
import { Ace } from '../../../Tools/bench/lib/ace.mjs'

const [first = 2049, count = 20] = process.argv.slice(2).map(Number)
const ace = Ace.open()
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const prog = [
  'NEW',
  `10 FOR K=0 TO ${count - 1}:L=${first}+K`,
  '20 POKE 35842,1:POKE 35843,L AND 255:POKE 35844,INT(L/256) AND 255:POKE 35845,INT(L/65536):POKE 35846,224:POKE 35847,32',
  '30 T=0',
  '40 S=PEEK(35847):T=T+1:IF S>127 AND T<3000 THEN 40',
  '50 E=PEEK(35841):C=0',
  '60 IF (S AND 8)=0 THEN 80',
  '70 FOR I=1 TO 512:C=C+PEEK(35840):NEXT',
  '80 PRINT L;S;E;T;C',
  '90 NEXT',
]
for (const l of prog) {
  await ace.type(`${l}\r`)
  await sleep(250)
}
ace.drain()
await ace.type('POKE 774,PEEK(774)OR2:RUN\r')
await ace.waitFor(/\r\nOK\r\n/, 30000 + count * 15000)
const out = ace.rx.toString('latin1').replace(/\r/g, '')
ace.close()
const rows = out
  .split('\n')
  .map((s) => s.trim().split(/\s+/).map(Number))
  .filter((r) => r.length === 5 && r.every(Number.isFinite))
for (const [l, s, e, t, c] of rows) {
  console.log(`LBA ${l}: status $${s.toString(16)} error $${e.toString(16)} polls ${t} sum ${c}`)
}
appendFileSync(new URL('runs.jsonl', import.meta.url), `${JSON.stringify({ at: new Date().toISOString(), command: 'rawread', first, count, rows })}\n`)
