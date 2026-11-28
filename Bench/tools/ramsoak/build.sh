#!/bin/sh
# build.sh: assemble both soak ROMs with ca65 and ld65 (the BIOS's toolchain), check them, and record their hashes.
#   ramsoak.bin        $C000-$FFF9 = BIOS 2.2.0's bytes, from the pinned checker/build/bios-2.2.0.bin (decision 7)
#   ramsoak-pages.bin  $C000-$FFF9 = each byte's own page number; kept for later, not for the first soaks
# Run from anywhere. Writes only into this directory.
set -eu
cd "$(dirname "$0")"

CHECKER=../checker/build
BIOS_SHA256=ff71d4182e9810932205645383e831dc50f5c2f84edeec5512dc42f351b62181   # checker/build/FROZEN.json

got=$(shasum -a 256 "$CHECKER/bios-2.2.0.bin" | cut -d' ' -f1)
if [ "$got" != "$BIOS_SHA256" ]; then
  echo "build.sh: $CHECKER/bios-2.2.0.bin is not the pinned image ($got)" >&2
  exit 1
fi

mkdir -p build
for v in bios pages; do
  if [ $v = bios ]; then out=ramsoak; pages=0; else out=ramsoak-pages; pages=1; fi
  ca65 -g -D PAGES=$pages --bin-include-dir "$CHECKER" -l build/$out.lst -o build/$out.o ramsoak.asm
  ld65 -C ramsoak.cfg -m build/$out.map -Ln build/$out.lbl --dbgfile build/$out.dbg -o $out.bin build/$out.o
  node imagecheck.mjs $out.bin $v build/$out.lbl
done

shasum -a 256 ramsoak.bin ramsoak-pages.bin | tee SHA256SUMS
