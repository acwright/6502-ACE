#!/usr/bin/env node
// The ACE SD Adapter's bench test (K33 / F8) on the ACE, over its serial console with the
// BIOS's serial mirror. Everything goes through the stock BIOS's own commands.
//
//   node k33.mjs line 'BASIC LINE'        one line, what it printed
//   node k33.mjs format                   FORMAT the current disk (answers Y)
//   node k33.mjs identify                 IDENTIFY through the registers: model, firmware, words 128-137
//   node k33.mjs write NAME [--disk N]    write the file set: each file's bytes over XMODEM (BLOAD addr),
//                                         then BSAVE addr,len,"name"
//   node k33.mjs check NAME [--disk N]    read the file set back: BLOAD addr,"name", then BSAVE addr,len over
//                                         XMODEM, compared with the bytes written
//   node k33.mjs roundtrip NAME [--disk N]  write, then check
//
// NAME is a set's one-letter prefix: its files are NAME0..NAME4, each made from a seed
// derived from NAME, so a later check (another session, another medium, cffs on the Mac)
// regenerates the same bytes. The port is ACE_PORT or the first /dev/cu.usbserial-*.
// Each command's result is appended to runs.jsonl beside this file.

import { appendFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Ace } from '../../../Tools/bench/lib/ace.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
const ADDR = 0x1000                     // $1000-$4FFF: above BASIC after NEW, below its strings
const IO_MODE = 774
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

/** The file set: sizes chosen to cover a part sector, whole sectors and many sectors. */
export const SIZES = [128, 700, 512, 4096, 16384]

/** xorshift32 bytes from a seed. */
function bytes(seed, n) {
  let x = seed >>> 0 || 1
  const out = Buffer.alloc(n)
  for (let i = 0; i < n; i++) {
    x ^= x << 13; x >>>= 0
    x ^= x >>> 17
    x ^= x << 5; x >>>= 0
    out[i] = x & 0xff
  }
  return out
}

/** The pattern file: every data line low and high on its own, then $00/$FF and $55/$AA runs. */
function pattern(n) {
  const out = Buffer.alloc(n)
  const base = [1, 2, 4, 8, 16, 32, 64, 128, 0xfe, 0xfd, 0xfb, 0xf7, 0xef, 0xdf, 0xbf, 0x7f, 0, 0xff, 0x55, 0xaa]
  for (let i = 0; i < n; i++) out[i] = base[i % base.length]
  return out
}

export function fileSet(name) {
  const letter = name.toUpperCase().charCodeAt(0)
  return SIZES.map((size, i) => ({
    name: `${name.toUpperCase()}${i}`,
    size,
    data: i === 2 ? pattern(size) : bytes(letter * 1000 + i * 7919 + 1, size),
  }))
}

async function line(ace, text, timeoutMs = 20000) {
  ace.drain()
  await ace.type(`POKE ${IO_MODE},PEEK(${IO_MODE})OR2:${text}\r`)
  const out = await ace.waitFor(/\r\nOK\r\n/, timeoutMs).then(() => ace.rx.toString('latin1'))
  ace.drain()
  // drop the echo of the line typed
  const start = out.indexOf('\n')
  return out.slice(start + 1).replace(/\r/g, '').replace(/\nOK\n$/, '').trimEnd()
}

async function setDisk(ace, disk) {
  if (disk === undefined) return
  const out = await line(ace, `DISK ${disk}`)
  if (out.includes('ERROR')) throw new Error(`DISK ${disk}: ${out}`)
}

async function bloadXmodem(ace, data) {
  ace.drain()
  await ace.type(`BLOAD ${ADDR}\r`)
  await ace.waitFor((buf) => buf.includes(0x15), 15000)   // the BIOS's NAK
  await ace.xmodemSend(data)
  await ace.waitFor(/OK\r\n/, 10000)
  await sleep(200)
  ace.drain()
}

async function writeSet(ace, name, disk) {
  await setDisk(ace, disk)
  const results = []
  for (const f of fileSet(name)) {
    const t0 = Date.now()
    await bloadXmodem(ace, f.data)
    const out = await line(ace, `BSAVE ${ADDR},${f.size},"${f.name}"`)
    results.push({ file: f.name, size: f.size, saved: !out.includes('ERROR'), printed: out, ms: Date.now() - t0 })
    console.log(`write ${f.name} ${f.size}: ${out.includes('ERROR') ? out : 'saved'}`)
  }
  return results
}

async function checkSet(ace, name, disk) {
  await setDisk(ace, disk)
  const results = []
  for (const f of fileSet(name)) {
    const out = await line(ace, `BLOAD ${ADDR},"${f.name}"`)
    let back = null
    if (!out.includes('ERROR')) {
      ace.drain()
      back = await ace.bsave(ADDR, f.size)
      await ace.waitFor(/OK\r\n/, 10000).catch(() => {})
      await sleep(200)
      ace.drain()
    }
    let wrong = null
    if (back) {
      wrong = 0
      for (let i = 0; i < f.size; i++) if (back[i] !== f.data[i]) wrong++
      if (back.length !== f.size) wrong += Math.abs(f.size - back.length)
    }
    const ok = back !== null && wrong === 0
    results.push({ file: f.name, size: f.size, loaded: !out.includes('ERROR'), printed: out, wrongBytes: wrong, ok })
    console.log(`check ${f.name} ${f.size}: ${ok ? 'right' : out.includes('ERROR') ? out : `${wrong} bytes wrong`}`)
  }
  return results
}

async function identify(ace) {
  // IDENTIFY, then the first 276 bytes (words 0-137) through the data register
  const out = await line(ace, 'POKE 35847,236:FOR I=1 TO 30:NEXT:S=PEEK(35847):FOR I=1 TO 276:PRINT PEEK(35840);:NEXT:PRINT:PRINT S', 120000)
  const lines = out.trim().split('\n')
  const status = Number(lines.at(-1))
  const b = lines.slice(0, -1).join(' ').trim().split(/\s+/).map(Number)
  const word = (i) => b[2 * i] | (b[2 * i + 1] << 8)
  const dword = (i) => word(i) + word(i + 1) * 65536
  const str = (a, z) => Array.from({ length: z - a }, (_, k) => String.fromCharCode(b[2 * (a + k) + 1], b[2 * (a + k)])).join('').trim()
  // the rest of the 512 bytes, so the controller leaves DRQ
  await line(ace, 'FOR I=1 TO 236:X=PEEK(35840):NEXT', 60000)
  return {
    statusAfterCommand: status,
    model: str(27, 47),
    firmware: str(23, 27),
    serial: str(10, 20),
    sectors: dword(60),
    longestBusyUs: dword(128),
    longestSdWriteUs: dword(130),
    longestBuiltInWriteUs: dword(132),
    medium: word(134) === 1 ? 'SD card' : word(134) === 2 ? 'built-in drive' : word(134),
    disks: word(135),
    errors: dword(136),
  }
}

async function format(ace) {
  ace.drain()
  await ace.type(`POKE ${IO_MODE},PEEK(${IO_MODE})OR2:FORMAT\r`)
  await ace.waitFor('(Y/N)', 10000)
  await ace.type('Y')
  await ace.waitFor(/\r\nOK\r\n/, 20000)
  const out = ace.rx.toString('latin1').replace(/\r/g, '')
  ace.drain()
  return out.trim()
}

function options(args) {
  const flags = new Map()
  const positional = []
  for (let i = 0; i < args.length; i++) {
    if (args[i].startsWith('--')) flags.set(args[i].slice(2), args[++i])
    else positional.push(args[i])
  }
  return { flags, positional }
}

async function main() {
  const [command, ...rest] = process.argv.slice(2)
  const { flags, positional } = options(rest)
  const disk = flags.has('disk') ? Number(flags.get('disk')) : undefined
  if (command === 'export') {
    // the file set's bytes, for comparing with what cffs reads off the card
    for (const f of fileSet(positional[0])) writeFileSync(join(flags.get('out') ?? '.', `${f.name}.bin`), f.data)
    return
  }
  const ace = Ace.open()
  const record = { at: new Date().toISOString(), command, args: rest }
  let ok = true
  try {
    switch (command) {
      case 'line':
        record.printed = await line(ace, positional.join(' '), 60000)
        console.log(record.printed)
        break
      case 'format':
        await setDisk(ace, disk)
        record.printed = await format(ace)
        console.log(record.printed)
        ok = !record.printed.includes('ERROR')
        break
      case 'identify':
        record.identify = await identify(ace)
        console.log(JSON.stringify(record.identify, null, 1))
        break
      case 'write':
        record.write = await writeSet(ace, positional[0], disk)
        ok = record.write.every((r) => r.saved)
        break
      case 'check':
        record.check = await checkSet(ace, positional[0], disk)
        ok = record.check.every((r) => r.ok)
        break
      case 'roundtrip':
        record.write = await writeSet(ace, positional[0], disk)
        record.check = await checkSet(ace, positional[0], undefined)
        ok = record.write.every((r) => r.saved) && record.check.every((r) => r.ok)
        break
      case 'savecheck': {
        // memory at ADDR (a file loaded before, from the other medium) saved as NEW, then
        // memory cleared over XMODEM, NEW loaded back and compared with the set's file:
        //   savecheck NEW SET INDEX
        const [newName, set, index] = positional
        const f = fileSet(set)[Number(index)]
        const saved = await line(ace, `BSAVE ${ADDR},${f.size},"${newName}"`)
        await bloadXmodem(ace, Buffer.alloc(f.size))
        const loaded = await line(ace, `BLOAD ${ADDR},"${newName}"`)
        ace.drain()
        const back = await ace.bsave(ADDR, f.size)
        await ace.waitFor(/OK\r\n/, 10000).catch(() => {})
        let wrong = 0
        for (let i = 0; i < f.size; i++) if (back[i] !== f.data[i]) wrong++
        record.savecheck = { newName, from: f.name, size: f.size, saved, loaded, wrongBytes: wrong }
        ok = !saved.includes('ERROR') && !loaded.includes('ERROR') && wrong === 0
        console.log(`${newName} (from ${f.name}, ${f.size} bytes): ${saved || 'saved'}; ${loaded || 'loaded'}; ${wrong} bytes wrong`)
        break
      }
      default:
        throw new Error(`no command ${command}`)
    }
  } finally {
    ace.close()
  }
  record.ok = ok
  appendFileSync(join(HERE, 'runs.jsonl'), `${JSON.stringify(record)}\n`)
  if (['write', 'check', 'roundtrip', 'format', 'savecheck'].includes(command)) console.log(ok ? 'PASS' : 'FAIL')
  process.exit(ok ? 0 : 1)
}

main().catch((error) => {
  console.error(`k33: ${error.message}`)
  process.exit(1)
})
