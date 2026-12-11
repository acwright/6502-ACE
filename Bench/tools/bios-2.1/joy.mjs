// B5: N reads of JOY(1) and JOY(2); counts reads that are not 255.
// Typing during the run floods the input buffer, and the Kernal then drops serial output (ScFlooded), so the
// loop's PRINT may never arrive: on a timeout, Return (the typing must be spaces only, so the line does nothing
// and can't clear the variables), then read the counters back. I = N+1 proves they are this run's.
import { appendFileSync } from 'node:fs'
import { Ace } from '../../../../AC6502-FORGE/bench/lib/ace.mjs'
const [n = '300', ...label] = process.argv.slice(2)
const ace = Ace.open()
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
try {
  const t = Date.now()
  await ace.query('I=0:A=-1:B=-1', 5000)
  let out
  try {
    out = await ace.query(`A=0:B=0:FOR I=1 TO ${n}:J=JOY(1):K=JOY(2):A=A-(J<>255):B=B-(K<>255):NEXT:PRINT I;A;B;J;K`, Number(n) * 45 + 5000)
  } catch {
    await ace.type('\r')
    await sleep(2000)
    out = await ace.query('PRINT I;A;B;J;K', 10000)
  }
  const [i, a, b, j, k] = out.trim().split(/\s+/).map(Number)
  const rec = { at: new Date().toISOString(), label: label.join(' '), reads: Number(n), complete: i === Number(n) + 1, joy1Not255: a, joy2Not255: b, lastJoy1: j, lastJoy2: k, seconds: (Date.now() - t) / 1000 }
  console.log(JSON.stringify(rec))
  appendFileSync(new URL('./joy.jsonl', import.meta.url), JSON.stringify(rec) + '\n')
} finally { ace.close() }
