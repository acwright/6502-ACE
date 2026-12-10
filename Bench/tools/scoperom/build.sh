#!/bin/sh
# build.sh: assemble the scope ROM with ca65 and ld65 (the BIOS's toolchain), make the emulator-only fake image, check
# both, and record their hashes (SCOPEROM.md, *The proof before burning*).
#   scoperom.bin       build B: the image to burn
#   scoperom-fake.bin  build B with two fill bytes changed ($D780 = $F7, a D5 flip; $E340 = $F3, a D4 flip).
#                      For AC6502-EMULATOR only: never burned.
# Run from anywhere. Writes only into this directory.
set -eu
cd "$(dirname "$0")"

mkdir -p build
ca65 -g -l build/scoperom.lst -o build/scoperom.o scoperom.asm
ld65 -C scoperom.cfg -m build/scoperom.map -Ln build/scoperom.lbl --dbgfile build/scoperom.dbg -o scoperom.bin \
  build/scoperom.o

node -e '
const fs = require("fs")
const img = Buffer.from(fs.readFileSync("scoperom.bin"))
img[0xD780 - 0x8000] = 0xF7
img[0xE340 - 0x8000] = 0xF3
fs.writeFileSync("scoperom-fake.bin", img)
'

node imagecheck.mjs scoperom.bin burn build/scoperom.lbl
node imagecheck.mjs scoperom-fake.bin fake build/scoperom.lbl

shasum -a 256 scoperom.bin scoperom-fake.bin | tee SHA256SUMS
