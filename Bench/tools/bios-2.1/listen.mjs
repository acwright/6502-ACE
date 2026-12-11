// Set IO_MODE to serial, then print whatever the ACE sends for N seconds (typing on its own keyboard echoes here).
import { Ace } from '../../../../AC6502-FORGE/bench/lib/ace.mjs'
const secs = Number(process.argv[2] ?? 45)
const a = Ace.open()
try {
  await a.type('\r')
  await new Promise((r) => setTimeout(r, 1000))
  await a.type('POKE 774,1\r')
  await new Promise((r) => setTimeout(r, 1000))
  a.drain()
  await new Promise((r) => setTimeout(r, secs * 1000))
  console.log(JSON.stringify(a.rx.toString('latin1')))
} finally { a.close() }
