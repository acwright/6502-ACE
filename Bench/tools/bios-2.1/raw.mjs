import { Ace } from '../../../../AC6502-FORGE/bench/lib/ace.mjs'
const [text, secs = '3'] = process.argv.slice(2)
const a = Ace.open()
try {
  a.drain()
  await a.type(text.replace(/\\r/g, '\r'))
  await new Promise((r) => setTimeout(r, Number(secs) * 1000))
  console.log(JSON.stringify(a.rx.toString('latin1')))
} finally { a.close() }
