# The ACE SD Adapter 1.1 on the ACE: notes

The session's entry is in [`../../LOG.md`](../../LOG.md). These are the readings behind it, in the order taken.

## Tools in this folder

| File | What it does |
|---|---|
| `k33.mjs` | `line`, `format`, `identify`, `write`/`check`/`roundtrip SET`, `savecheck NEW SET INDEX`, `export SET`: the BIOS's own commands over the serial mirror, every command appended to `runs.jsonl` |
| `prog.mjs` | A four-line program typed, `SAVE`d, `NEW`ed, `LOAD`ed, `LIST`ed and `RUN` |
| `rawread.mjs` | Read Sectors (`$20`) through the registers from a BASIC program: status, error, polls, the sector's byte sum |
| `write-card.sh` | (Mac, `sudo`) the cffs image to the 4 GB card, read back and compared |
| `card-round.sh` | (Mac, `sudo`) the SanDisk's first 256 MB read twice, file set B added on `DISK 1` with cffs, written back and compared |
| `identify-d7-open.txt` | The 512 IDENTIFY bytes read while D7 was open: every byte with bit 7 set |

A file set is five files, `<SET>0`–`<SET>4`: 128 and 700 bytes and 4 KB and 16 KB from a seeded xorshift, and 512
bytes of `$01 $02 … $80 $FE $FD … $7F $00 $FF $55 $AA` repeated. `k33.mjs export SET` writes them out.

## D7 open (first power-on)

| Reading | Value | Meaning |
|---|---|---|
| `PEEK(781)` (`HW_PRESENT`) | 247 (`$F7`) | storage not found |
| `PEEK(886)+256*PEEK(887)` (`CF_PROBE_POLLS`) | 30000 | the probe's limit: never ready |
| `PEEK(888)` (`CF_PROBE_STAT`) | 208 (`$D0`) | `$50` with D7 set: BSY seen for ever |
| `$8C00`–`$8C07` | `$80 $80 $80 $80 $80 $80 $E0 $D0` | each value with D7 set |
| `POKE 35842,2^V` read back, V = 0–7, then 0 | 129 130 132 136 144 160 192 128, 128 | bits 0–6 right, D7 always 1 |
| `POKE 35847,236` (`$EC`) | status `$D8` | IDENTIFY taken |
| `POKE 35847,108` (`$6C`) | status `$D8` | taken as `$EC`: D7 high on the way in too |

The path is J1 pin 3 → U1 pin 10 (A8), U1 pin 14 (B8) → R20 and the Pico 2's pin 10 (GP7). The owner found the open
joint between U1 pin 14 and the Pico's pin 10 and reflowed both ends. After: `HW=$FF`, 0 polls, first status `$50`;
1 2 4 8 16 32 64 128 0 85 170 read back as written; `$6C` gives status `$51`, error `$04`.

## The 4 GB card against the SanDisk 16 GB

| Order | Card | At insertion | After |
|---|---|---|---|
| 1 | 4 GB | D2 on | `SAVE "FROMBI"` → `?SAVE ERROR`; IDENTIFY then on the built-in drive, 1 error; 20 sector reads all from the built-in drive (sums 0 where the card holds set B); D2 off |
| 2 | SanDisk 16 GB | D2 on | IDENTIFY: SD card, 31,115,264 sectors (15,193 disks); 20 reads and two `DIR`s, no error, still the medium |
| 3 | 4 GB | D2 off | IDENTIFY on the built-in drive, no new error |

The firmware starts a card at 400 kHz and reads its CSD and CID (CRC checked) before going to 12.5 MHz; a sector that
fails every try restarts the card from scratch. The 4 GB card had also given an I/O error on the Mac before any
writes, and the first `dd` to it failed with "Resource busy" (macOS's FSKit FAT driver held the partition open after
the unmount) yet left its partition table gone.

IDENTIFY's sector count is the medium's whole 1 MB disks × 2,048: the card itself has 31,116,288 sectors.

## Busy times (IDENTIFY words 128–133)

| After | Longest busy | Longest SD write | Longest built-in write |
|---|---|---|---|
| the built-in drive's tests | 2,785 µs | 0 | 2,785 µs |
| the SanDisk's tests | 6,503 µs | 5,601 µs | 2,785 µs |
| the card-to-built-in save and set B | 6,503 µs | 5,601 µs | 2,791 µs |
| 2 MHz, from power-on: sets C and B read, `FORMAT` DISK 2, set D, a program | 13,429 µs | 13,429 µs | 0 |
| 2 MHz: card pulled, `FROM2M` and set E on the built-in drive, set A read | 13,429 µs | 13,429 µs | 2,790 µs |
| 2 MHz: card back, `FROMBI2` saved to it | 13,429 µs | 13,429 µs | 2,790 µs |

At 2 MHz the files are sets D (the card's `DISK 2`) and E (the built-in drive's `DISK 1`); `FROM2M` is D4 saved to the
built-in drive's `DISK 1` after the card was pulled, and `FROMBI2` is `PROG` from the built-in drive saved to the card's
`DISK 2`.

The BIOS waits about 850 ms at 1 MHz and 430 ms at 2 MHz.
