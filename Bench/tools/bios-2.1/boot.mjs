// ACE 2.1.0 bench round: one boot's readings.
//   node boot.mjs read LABEL     read HW_PRESENT, CF_PROBE_POLLS, CF_PROBE_STAT and log them
//   node boot.mjs arm            poke $FF into all four, so the next reading is from a boot that rewrote them
import { appendFileSync } from 'node:fs'
import { Ace } from '../../../../AC6502-FORGE/bench/lib/ace.mjs'

const [cmd, ...rest] = process.argv.slice(2)
const ace = Ace.open()
try {
  if (cmd === 'arm') {
    // Never clear HW_SC: the IRQ handler stops servicing the serial card and the ACE goes deaf.
    // Arm only the SID bit, opposite to the expected answer: `arm sid` ($BF), `arm nosid` ($FF).
    const expect = rest[0]
    if (expect !== 'sid' && expect !== 'nosid') throw new Error('arm needs sid or nosid')
    await ace.poke(0x030d, [expect === 'sid' ? 0xbf : 0xff])
    await ace.poke(0x0376, [0xff, 0xff, 0xff])
    const [hw, lo, hi, st] = [...(await ace.peek(0x030d)), ...(await ace.peek(0x0376, 3))]
    console.log(`armed: HW_PRESENT $${hex(hw)}  $0376-8 $${hex(lo)} $${hex(hi)} $${hex(st)}`)
  } else if (cmd === 'read') {
    const [hw] = await ace.peek(0x030d)
    const [lo, hi, st] = await ace.peek(0x0376, 3)
    const polls = lo + 256 * hi
    const rec = {
      at: new Date().toISOString(), label: rest.join(' '),
      hw: `$${hex(hw)}`, sid: !!(hw & 0x40), cf: !!(hw & 0x08),
      polls, ms: polls / 10, stat: `$${hex(st)}`,
    }
    console.log(`${rec.label}: HW_PRESENT ${rec.hw} (SID ${rec.sid ? 'set' : 'clear'}, CF ${rec.cf ? 'set' : 'clear'})  polls ${polls} (${rec.ms} ms at 1 MHz)  first status ${rec.stat}`)
    appendFileSync(new URL('./boots.jsonl', import.meta.url), JSON.stringify(rec) + '\n')
  } else {
    console.error('usage: node boot.mjs read LABEL | arm')
    process.exitCode = 2
  }
} finally {
  ace.close()
}

function hex(n) { return n.toString(16).toUpperCase().padStart(2, '0') }
