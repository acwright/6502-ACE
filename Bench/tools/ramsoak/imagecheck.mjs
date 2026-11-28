#!/usr/bin/env node
// imagecheck.mjs: the checks build.sh makes on each soak image before it is hashed.
//   node imagecheck.mjs <image> bios|pages <labels>
// Fails (exit 1) on the first thing that isn't as RAMSOAK.md lays the image out.
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const checker = join(here, '..', 'checker', 'build')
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

check(img.length === 0x8000, `is ${img.length} bytes, not 32768`)

// $8000-$A0FF: under IO, then the BRK page.
for (let a = 0x8000; a < 0xA100; a++) if (at(a) !== 0) { check(false, `${hex(a)} is not $00`); break }

// $C000-$FFF9: the table.
if (kind === 'bios') {
  const bios = readFileSync(join(checker, 'bios-2.2.0.bin'))
  for (let a = 0xC000; a < 0xFFFA; a++) if (at(a) !== bios[a - 0x8000]) { check(false, `${hex(a)} differs from BIOS 2.2.0`); break }
} else {
  for (let a = 0xC000; a < 0xFFFA; a++) if (at(a) !== a >> 8) { check(false, `${hex(a)} is not its page number`); break }
}

// The vectors, into the soak's own code only.
for (const [v, name] of [[0xFFFA, 'OnNmi'], [0xFFFC, 'Start'], [0xFFFE, 'OnIrq']]) {
  const t = word(v)
  check(t >= 0xA100 && t <= 0xBFFF, `vector ${hex(v)} points at ${hex(t)}, outside $A100-$BFFF`)
  check(t === labels[name], `vector ${hex(v)} is ${hex(t)}, not ${name}`)
}

// The kernel's master copy at $A100 (it runs at $0800): ROMREADS byte for byte, as in both checker programs.
const KM = 0xA100
for (const seed of ['A', 'B']) {
  const prg = readFileSync(join(checker, `checker-${seed}.prg`))   // no load-address header: offset 0 is $0800
  for (let a = 0x09A5; a <= 0x09C0; a++) {
    if (at(KM + a - 0x0800) !== prg[a - 0x0800]) { check(false, `${hex(a)} differs from checker-${seed}.prg`); break }
  }
}
check(at(KM + 0x1C1) === 0x60, '$09C1 is not RTS')
check(at(KM + 0x1E3) === 0x20 && word(KM + 0x1E4) === labels.RrMiss, '$09E3 is not JSR RrMiss')
check(at(KM + 0x1E6) === 0x80 && ((0x09E8 + ((at(KM + 0x1E7) << 24) >> 24)) & 0xFFFF) === 0x09B9, '$09E6 is not BRA $09B9')
check(labels.RomReads === 0x09A5 && labels.KStart === 0x0800, 'the kernel labels are not at their run addresses')

// Everything the soak runs is in $A100-$BFFF.
for (const name of ['Start', 'PassLoop', 'RecordMiss', 'OnNmi', 'OnIrq', 'HexB']) {
  check(labels[name] >= 0xA100 && labels[name] <= 0xBFFF, `${name} is at ${hex(labels[name])}`)
}

if (bad) process.exit(1)
console.log(`${imagePath}: ok (${kind}; ROMREADS matches checker-A.prg and checker-B.prg; vectors ${hex(word(0xFFFA))} ${hex(word(0xFFFC))} ${hex(word(0xFFFE))})`)
