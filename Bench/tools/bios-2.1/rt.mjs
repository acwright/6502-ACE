// CF round trip on CF disk 1: ROM $C000-$FFFF (16 KB) through a file and back into RAM $2000-$5FFF,
// compared on the Mac with BIOS 2.1.0's image (BASIC loops are far too slow on the ACE).
//   node rt.mjs mkzero           BSAVE the (already zeroed) RAM $2000-$5FFF as ZERO, and check it is zeros
//   node rt.mjs save NAME        BSAVE 49152,16384,"NAME" on disk 1
//   node rt.mjs check NAME LABEL BLOAD ZERO (stale-proofing, spot-checked), BLOAD NAME, XMODEM it back, compare
//   node rt.mjs del NAME | dir
import { appendFileSync, readFileSync } from 'node:fs'
import { Ace } from '../../../../AC6502-FORGE/bench/lib/ace.mjs'

// rel/BIOS.bin was the v2.1.0 release asset (991ba3c2…), downloaded beside this script for the session.
const ROM = readFileSync(new URL('./rel/BIOS.bin', import.meta.url)).subarray(0x4000) // $C000-$FFFF
const RAM = 8192
const LEN = 16384
const [cmd, name, ...rest] = process.argv.slice(2)
const ace = Ace.open()
const t0 = Date.now()
const secs = () => ((Date.now() - t0) / 1000).toFixed(1)
try {
  switch (cmd) {
    case 'mkzero': {
      const ram = await ace.bsave(RAM, LEN)
      const nonzero = ram.filter((b) => b !== 0).length
      console.log(`RAM $2000-$5FFF over XMODEM: ${ram.length} bytes, ${nonzero} non-zero`)
      if (ram.length !== LEN || nonzero) throw new Error('RAM is not zeroed; not saving ZERO')
      console.log(await ace.query(`DISK 1:BSAVE ${RAM},${LEN},"ZERO"`, 60000))
      console.log(await ace.query('DISK 1:DIR', 15000))
      break
    }
    case 'save':
      console.log(`save ${name}: ${JSON.stringify(await ace.query(`DISK 1:BSAVE 49152,${LEN},"${name}"`, 60000))} (${secs()} s)`)
      console.log(await ace.query('DISK 1:DIR', 15000))
      break
    case 'check': {
      const z = await ace.query(`DISK 1:BLOAD ${RAM},"ZERO"`, 60000)
      // ROM offsets with non-zero bytes, spread across the 16 KB: all must read 0 after ZERO
      const spots = [0, 1, 2, 3, 0x1000, 0x2000, 0x3000, 0x3ff0].map((o) => { let i = o; while (!ROM[i]) i++; return i })
      const zs = await ace.query(spots.map((o) => `PRINT PEEK(${RAM + o})`).join(':'), 10000)
      const zeroed = zs.trim().split(/\s+/).every((v) => v === '0')
      const tl = Date.now()
      const l = await ace.query(`DISK 1:BLOAD ${RAM},"${name}"`, 60000)
      const loadS = (Date.now() - tl) / 1000
      const got = await ace.bsave(RAM, LEN)
      const bad = []
      for (let i = 0; i < LEN; i++) if (got[i] !== ROM[i]) bad.push([0xc000 + i, ROM[i], got[i]])
      const rec = {
        at: new Date().toISOString(), label: rest.join(' '), file: name, zeroLoad: z.trim(), zeroed,
        bload: l.trim(), bloadSeconds: loadS, received: got.length, differing: bad.length,
        first: bad.slice(0, 16).map(([a, w, g]) => `$${a.toString(16).toUpperCase()} want $${hex(w)} got $${hex(g)}`),
        flipped: bad.reduce((m, [, w, g]) => m | (w ^ g), 0),
      }
      console.log(JSON.stringify(rec, null, 1), `(${secs()} s)`)
      appendFileSync(new URL('./rt.jsonl', import.meta.url), JSON.stringify(rec) + '\n')
      if (!zeroed) console.log('WARNING: ZERO did not clear RAM, so this check could pass on a stale copy')
      break
    }
    case 'del':
      console.log(await ace.query(`DISK 1:DEL "${name}"`, 30000))
      console.log(await ace.query('DISK 1:DIR', 15000))
      break
    case 'dir':
      console.log(await ace.query('DISK 1:DIR', 15000))
      break
    default:
      console.error('usage: node rt.mjs mkzero | save NAME | check NAME LABEL | del NAME | dir')
      process.exitCode = 2
  }
} finally {
  ace.close()
}

function hex(n) { return n.toString(16).toUpperCase().padStart(2, '0') }
