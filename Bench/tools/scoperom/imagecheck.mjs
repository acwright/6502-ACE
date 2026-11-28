#!/usr/bin/env node
// imagecheck.mjs: the checks build.sh makes on each scope ROM image before it is hashed (SCOPEROM.md, *The image*).
//   node imagecheck.mjs <image> burn|fake <labels>
// Fails (exit 1) on anything that isn't as SCOPEROM.md lays the image out.
import { readFileSync } from 'node:fs'

const [imagePath, kind, labelPath] = process.argv.slice(2)
const img = readFileSync(imagePath)
const at = (a) => img[a - 0x8000]
const word = (a) => at(a) | (at(a + 1) << 8)
const labels = Object.fromEntries(
  readFileSync(labelPath, 'utf8').split('\n').filter(Boolean)
    .map((l) => l.split(' ')).map(([, hex, name]) => [name.replace(/^\./, ''), parseInt(hex, 16)]))
const hex = (n, w = 4) => '$' + n.toString(16).toUpperCase().padStart(w, '0')
let bad = 0
const check = (ok, what) => { if (!ok) { console.error(`${imagePath}: ${what}`); bad++ } }
const fill = (from, to, value, what) => {
  for (let a = from; a <= to; a++) if (at(a) !== value) { check(false, `${hex(a)} is ${hex(at(a), 2)}, not ${what}`); return }
}

check(img.length === 0x8000, `is ${img.length} bytes, not 32768`)

// $8000-$9FFF under IO, and the unused space: $FF.
fill(0x8000, 0x9FFF, 0xFF, '$FF (under IO)')
fill(0xA200, 0xBEFF, 0xFF, '$FF (unused)')
fill(0xFF00, 0xFFF9, 0xFF, '$FF (page $FF below the vectors)')

// The identity table.
for (let i = 0; i < 256; i++) if (at(0xBF00 + i) !== i) { check(false, `Ident ${hex(0xBF00 + i)} is not ${hex(i, 2)}`); break }

// The pages: each byte holds its page number, but for the fake image's two changed bytes.
const fake = new Map([[0xD780, 0xF7], [0xE340, 0xF3]])
let changed = 0
for (let a = 0xC000; a <= 0xFEFF; a++) {
  const want = kind === 'fake' && fake.has(a) ? fake.get(a) : a >> 8
  if (at(a) !== want) { check(false, `${hex(a)} is ${hex(at(a), 2)}, not ${hex(want, 2)}`); break }
  if (at(a) !== a >> 8) changed++
}
check(changed === (kind === 'fake' ? 2 : 0), `${changed} page bytes differ from their page number`)

// The vectors, into the ROM's own code.
for (const [v, name] of [[0xFFFA, 'OnNmi'], [0xFFFC, 'Reset'], [0xFFFE, 'OnIrq']]) {
  const t = word(v)
  check(t >= 0xA000 && t <= 0xA1FF, `vector ${hex(v)} points at ${hex(t)}, outside $A000-$A1FF`)
  check(t === labels[name], `vector ${hex(v)} is ${hex(t)}, not ${name}`)
}

// The loop runs at $0200 and fits in that page; its labels must all be there.
for (const name of ['Pass', 'RefRead', 'Page', 'Read', 'Next', 'Strobe', 'Miss', 'StoreOther', 'StoreProbe', 'Rise', 'RiseStore']) {
  const a = labels[name]
  check(a !== undefined && a >= 0x0200 && a <= 0x02FF, `${name} is at ${a === undefined ? 'nowhere' : hex(a)}, not in $0200-$02FF`)
}
check(labels.Ident === 0xBF00, `Ident is at ${hex(labels.Ident ?? 0)}, not $BF00`)

// The crash handler: stz $9401 (PA0 held low), then STP.
const irq = labels.OnIrq
check([0x9C, 0x01, 0x94, 0xDB].every((b, i) => at(irq + i) === b), `OnIrq at ${hex(irq)} is not stz $9401, stp`)

if (bad) process.exit(1)
console.log(`${imagePath}: ${kind} image checks out`)
