#!/usr/bin/env python3
"""Intel HEX -> a flash image the size of the chip, unused bytes $FF, as a TL866 read returns it.
   hex2bin.py IN.hex OUT.bin [SIZE]   (SIZE defaults to 131072, the ATmega1284's flash)"""
import sys
src, dst = sys.argv[1], sys.argv[2]
size = int(sys.argv[3]) if len(sys.argv) > 3 else 131072
image = bytearray(b'\xff' * size)
base = 0
for line in open(src):
    line = line.strip()
    if not line.startswith(':'):
        continue
    raw = bytes.fromhex(line[1:])
    count, addr, kind, data = raw[0], (raw[1] << 8) | raw[2], raw[3], raw[4:4 + raw[0]]
    if (sum(raw) & 0xff) != 0:
        sys.exit(f'bad checksum: {line}')
    if kind == 0:
        image[base + addr:base + addr + count] = data
    elif kind == 2:
        base = ((data[0] << 8) | data[1]) << 4
    elif kind == 4:
        base = ((data[0] << 8) | data[1]) << 16
    elif kind == 1:
        break
open(dst, 'wb').write(image)
