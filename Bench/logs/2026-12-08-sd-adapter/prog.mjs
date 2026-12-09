// A BASIC program typed in, SAVEd, NEWed, LOADed and LISTed again (K33's SAVE/LOAD check).
import { appendFileSync } from 'node:fs'
import { Ace } from '../../../Tools/bench/lib/ace.mjs'
const name = process.argv[2] ?? 'PROG'
const ace = Ace.open()
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
async function line(text, t = 30000) {
  ace.drain(); await ace.type(`POKE 774,PEEK(774)OR2:${text}\r`)
  await ace.waitFor(/\r\nOK\r\n/, t); const out = ace.rx.toString('latin1').replace(/\r/g, ''); ace.drain()
  return out.slice(out.indexOf('\n') + 1).replace(/\nOK\n$/, '').trim()
}
const program = ['10 REM K33 ACE SD ADAPTER', '20 FOR I=1 TO 10:PRINT I*I;:NEXT:PRINT', '30 A$="SAVED ON " + "' + name + '"', '40 PRINT A$']
await line('NEW')
for (const l of program) { await ace.type(`${l}\r`); await sleep(300) }
ace.drain()
const before = await line('LIST')
const saved = await line(`SAVE "${name}"`)
await line('NEW')
const empty = await line('LIST')
const loaded = await line(`LOAD "${name}"`)
const after = await line('LIST')
const ran = await line('RUN')
ace.close()
const ok = before === after && empty === '' && !saved.includes('ERROR') && !loaded.includes('ERROR')
console.log(`LIST before:\n${before}\nSAVE: ${saved || '(nothing)'}\nLIST after NEW: ${empty || '(empty)'}\nLOAD: ${loaded || '(nothing)'}\nLIST after LOAD:\n${after}\nRUN:\n${ran}\n${ok ? 'PASS' : 'FAIL'}`)
appendFileSync(new URL('runs.jsonl', import.meta.url), JSON.stringify({ at: new Date().toISOString(), command: 'prog', name, before, saved, empty, loaded, after, ran, ok }) + '\n')
process.exit(ok ? 0 : 1)
