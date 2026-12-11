# RAMRIG firmware

This is the firmware for RAMRIG (`../RAMRIG.md`): an Arduino Mega 2560 and a 74HC00 replay, cycle for cycle, the bus
that the ACE's U7 sees while the ACE runs `scoperom.bin` at 2 MHz, with an AS6C62256 on a breadboard as the RAM under
test. The Mega checks every read of `$3B` and `$3C`, takes the 6502's miss path when one reads wrong, pulses PA0's
stand-in as the VIA would, and sends a status line over USB once a minute.

Status, 2026-11-28: all four builds are built and proven in simulation (`PROOF.md`, every check passes). The bench check
ran on 2026-11-28 with the normal and inject builds (`../../logs/2026-11-28-ramrig/BC`, `BCi`). Afterwards, the dump was
paced (below), the proof rerun and the normal build flashed again.

## The files

| File | What it is |
|---|---|
| `gen.py` | Writes `ramrig.S` for one build. The replay is generated: each stretch of the 6502's bus is described once, and `gen.py` schedules the AVR instructions into it, eight clocks a bus cycle, and stops if they don't fit. |
| `busmodel.py` | The W65C02S bus model: the bus U7 sees while scoperom's loop runs, dummy cycles included. It covers only the loop's 18 opcodes and is checked against every Harte case for them. `gen.py` takes the loop's bytes and labels from it; `rigcheck.py` compares the firmware's bus with it. |
| `rigcheck.py` | The proof. It runs each build's `.hex` in a cycle-accurate ATmega2560 interpreter, with the 74HC00 and an ideal or faulty SRAM around it, rebuilds every bus cycle from the pins, checks it, and writes `PROOF.md`. |
| `riglog.py` | Logs the rig's status lines from `/dev/cu.usbmodem*` with UTC times. |
| `Makefile` | Builds every build, runs the proof, and holds the upload command. |
| `PROOF.md` | The proof's results, written by `rigcheck.py`. |
| `build/<build>/` | Each build's output: `ramrig.S` (the source), `ramrig.map.json` (the segments, slots and constants, for the proof), `ramrig.elf`, `ramrig.lst` (avr-gcc's listing), `ramrig.dis` (the disassembly) and `ramrig.hex` (the bytes to flash). |
| `build/emu-session/` | An empty home folder for AC6502-EMULATOR while `busmodel.py` drives it. |

`rigcheck.py` also reads `../scoperom/watch.py` (its pulse classes), and both `gen.py` and `busmodel.py` read
`../scoperom/scoperom.bin` and `../scoperom/build/scoperom.lbl`. None of those is changed.

## Building

Needs Python 3 and PlatformIO's AVR toolchain (`~/.platformio/packages/toolchain-atmelavr`). The firmware is plain
assembly with no Arduino core and no C runtime, so `make` calls avr-gcc directly rather than through `pio`.

    make                        # all four builds
    make BUILDS=normal          # one build
    make clean

| Build | Size | What it does |
|---|---|---|
| `normal` | 5,726 bytes | The replay, for the runs. |
| `inject` | 5,870 bytes | The replay, with one `$3C` read in 80 passes treated as wrong, for the bench self-test. |
| `fixed` | 1,928 bytes | Phase 2, A2: every cycle reads `$003C`. |
| `alternate` | 2,208 bytes | Phase 2, A2b: the cycles read `$003B` and `$003C` by turns. |

### The build settings

The build is chosen by `gen.py --build normal|inject|fixed|alternate` (the Makefile passes it). Everything else is a
constant near the top of `gen.py`, and changing one means rebuilding and rerunning the proof:

- `PASSES_PER_LINE = 464`: passes between status lines in `normal` and `inject` (464 × 258,768 cycles × 500 ns =
  60.04 s).
- `INJ_EVERY = 80` and `INJ_PAGE = 0xD7`: `inject` treats the `$3C` read at `$D7`/Y `$00` as wrong once every 80
  passes (10.4 s), the first in pass 1. It flips D5 and D0 by turns, so the pulses alternate 99 cycles (the D5 path)
  and 51 (the other bits' path). It never writes the RAM.
- `UNROLL = 2`: MissWait's passes unrolled in each miss path, which gives the miss bookkeeping its room.
- `DUMP_GAP_LOOPS = 4000`: the dump's pace. After each `RL` line the transmit ring empties, and then 1 ms passes.
  At full speed, a long dump lost whole 128-byte blocks between the Mega's USB chip (the 16U2) and the Mac (bench,
  2026-11-28). Only the dump waits.
- `P2_CYCLES`: the phase-2 block, 16 cycles (`fixed`) or 32 (`alternate`). `P2_BLOCKS` follows from it: the blocks in
  60 s.

The Makefile's own settings: `BIN` (the toolchain's `bin` folder), `BUILDS` (which builds `make` makes) and `PORT`
(the Mega's port, for the upload).

## Proving

    make proof                  # or: python3 rigcheck.py

This takes about 100 s and writes `PROOF.md`. It exits with 1 if any check fails. It needs node and a built
AC6502-EMULATOR beside this repository (`../AC6502-EMULATOR/out/cli/index.js` from the top of AC6502-ACE) for the cross-check of the bus model's instruction
flow, the Harte records in `AC6502-EMULATOR/test-suites/harte`, and avr-libc's headers from the toolchain (the
interpreter's register addresses are checked against them).

`--only clean|faults|inject` runs one phase-1 scenario, and `--no-emulator` leaves out the emulator cross-check. Either
one adds a failing SKIPPED check, so a `PROOF.md` from such a run never reads as a whole proof.

`python3 busmodel.py --validate` runs the Harte check alone, and `python3 busmodel.py --trace 2` prints a summary of
two passes.

## Flashing (bench only)

The Mega's bootloader takes the upload over USB at 115,200 baud:

    make flash-normal PORT=/dev/cu.usbmodemXXXX

which runs

    ~/.platformio/packages/tool-avrdude/avrdude -C ~/.platformio/packages/tool-avrdude/avrdude.conf \
      -p atmega2560 -c wiring -P /dev/cu.usbmodemXXXX -b 115200 -D -U flash:w:build/normal/ramrig.hex:i

`flash-inject`, `flash-fixed` and `flash-alternate` do the same for the other builds. The phase-2 builds go on only
after phase 1 has failed on the bench, as `RAMRIG.md` orders the runs.

## The pin map

From `RAMRIG.md`, *The wiring*:

| Mega pin | Port bit | Signal | To |
|---|---|---|---|
| D22–D29 | PA0–PA7 | A0–A7 | RAM pins 10, 9, 8, 7, 6, 5, 4, 3 |
| D37, D36, D35, D34, D33, D32, D31 | PC0–PC6 | A8–A14 | RAM pins 25, 24, 21, 23, 2, 26, 1 |
| D30 | PC7 | A15 | RAM pin 20 (`/CE`) |
| A0–A7 (D54–D61) | PF0–PF7 | D0–D7 | RAM pins 11, 12, 13, 15, 16, 17, 18, 19 |
| D53 | PB0 | `PHI2` | 74HC00 pins 10 and 12 |
| D52 | PB1 | `RWB` | 74HC00 pins 4, 5 and 9 |
| D51 | PB2 | PA0's stand-in | the scope's CH4 |
| D13 | PB7 | the on-board LED | toggles once a pass |
| 5V, GND | — | supply | RAM 28 and 14, 74HC00 14 and 7 |

The 74HC00, from *The circuit is the ACE's*:

| RAM pin | Signal | On the rig |
|---|---|---|
| 20 `/CE` | `A15` | the Mega's PC7 |
| 22 `/OE` | `RB` = NAND(`RWB`, `PHI2`) | the 74HC00's pin 8 (inputs 9 `RWB`, 10 `PHI2`) |
| 27 `/WE` | `WB` = NAND(`PHI2`, `/RWB`) | the 74HC00's pin 11 (inputs 12 `PHI2`, 13 `/RWB`) |
| — | `/RWB` = NAND(`RWB`, `RWB`) | the 74HC00's pin 6 (inputs 4, 5), to pin 13 |

Gate A (pins 1, 2, 3) is unused: tie pins 1 and 2 to GND. The firmware turns off JTAG (so PF4–PF7 are port pins) and
every pull-up, so the data port floats like a bus when the Mega isn't driving it.

## The bus cycle

One bus cycle is eight clocks of 62.5 ns. Each clock is a slot:

| Slot | What happens there |
|---|---|
| 0 | `out PORTB`: PHI2 low, `RWB` for the new cycle |
| 1 | `out PORTA`: A0–A7 |
| 2 | `out PORTC`: A8–A15 (A15 is the RAM's `/CE`) |
| 3 | after a cycle the Mega drove: `out DDRF,$00`, the data port released |
| 4 | `out PORTB`: PHI2 high, so `RB` or `WB` falls through the 74HC00 |
| 5 | when the Mega drives (a write, or a "ROM" or VIA read): `out DDRF,$FF`; PA0's edges |
| 6 | the guarded drive of the page byte's "ROM" read |
| 7 | `in PINF` on the checked reads, which latches the pins 94 ns after PHI2 rose |

Slots not listed hold the bookkeeping, or a `nop`, so every path takes exactly eight clocks a cycle. Each timed
instruction in `ramrig.S` carries a comment naming its segment, cycle and slot, and the proof checks that it runs
there.

## The status lines

The Mega sends them at 1,000,000 baud, 8N1, over USB. After a reset it sends a banner: `RR normal start v1.0` (or
`RR inject start v1.0 inject=80`, `RR fixed start v1.0 block=16`, `RR alternate start v1.0 block=32`).

Phase 1 (`normal`, `inject`), once a minute:

    RR normal n=464 r=14966784 sb=00 sc=00 j9=FF l=0 t=861 q=T b=0 c=0 B=0 C=0 d=0 f=-

| Field | Meaning |
|---|---|
| `n` | passes since the reset |
| `r` | `$3B` and `$3C` reads checked (32,256 a pass) |
| `sb`, `sc` | sticky: every bit seen wrong in a `$3B` read, and in a `$3C` read, in hex |
| `j9` | the 6502's own sticky record (the VIA's ORB, J9 on the ACE): `FF` until a miss's bit is cleared |
| `l` | missed reads whose log entry was overwritten before the pause counted it (mod 256); see below |
| `t` | the previous pause's length, µs (`0` in the first line) |
| `q` | why the line was sent: `T` the minute, `Q` a request, `D` a request for the log |
| `b`, `c` | wrong `$3B` reads and wrong `$3C` reads since the reset |
| `B`, `C` | the same, per bit, D0 first (`0` when all eight are 0) |
| `d` | wrong reads since the line before |
| `f` | the first of those: page, Y, the `$3B` read, the `$3C` read, in hex (`-` if none; `?` if there were 1,024 or more, so the log has overwritten it) |

Any byte sent to the Mega asks for a line at the end of the pass in progress (`q=Q`). A `D` asks for a line and then
the log (`q=D`): the last 1,024 misses, oldest first, one `RL <page>,<Y>,<$3B read>,<$3C read>` each, then `RL end`.
The dump is paced at about 1.1 ms a line, so a full log takes about 1.2 s. That's within `riglog.py`'s 5 s wait, but
longer than the 32.8 ms the pause's timer can count, so the `t=` after a dump of more than about 25 entries is wrong.
The dump is meant for a run's end.

A read the 6502's `cmp` wouldn't notice (a wrong page that holds the right byte) is still counted. It's logged with a
mark and counted at the next pause. If more than 1,024 misses arrive in a minute, a marked entry can be overwritten
before that, and `l` counts it.

Phase 2 (`fixed`, `alternate`), once a minute:

    RR fixed n=7500000 r=120000000 sb=00 sc=00 t=713 q=T c=0 d=0

`n` is blocks, `r` reads checked, `sb` and `sc` the sticky bits of the `$3B` and `$3C` reads (`sb` stays `00` in
`fixed`, which never reads `$3B`), `t` the previous pause, `c` the wrong reads since the reset and `d` those since the
line before. Phase 2 keeps no per-bit counts and no log, takes no request byte, never pulses PA0's stand-in (it stays
high) and leaves the LED off.

Each line is a pause in the bus: PHI2 low, `RB` and `WB` high, the Mega not driving, no port written, and the replay
resumes exactly where it stopped. In the proof the pauses were 0.86–1.2 ms with few misses, 1.8 ms with an empty
dump, 3.4–3.5 ms after many bits had failed (the per-bit counts are longer), 26.2 ms with a paced dump of 19 entries (7.4 ms before the pacing), and
0.71–0.77 ms in phase 2.

## Logging

    python3 riglog.py --out ../../logs/<date>-ramrig/T1/riglog.log --minutes 60 --dump

Each line goes into the log after its UTC time. A line with new misses (`d` above 0) is also printed with `MISS` in
front. `--final` asks for one more line at the end, and `--dump` for a line and the log. Phase 2 takes no request, so
use neither with it. Ctrl-C ends the log at any time.

Opening the port resets the Mega (the USB chip pulses its reset on DTR), so the rig's count starts when `riglog.py`
starts, with the banner. `--port` names the port when more than one `/dev/cu.usbmodem*` is present.

`riglog.py` uses pyserial if it imports, and otherwise opens the port with termios and sets the speed with macOS's
`IOSSIOSPEED`. It doesn't use node-serialport, which reads nothing on this Mac. `python3 riglog.py --selftest` runs it
against a pty with a fake rig on the other side. It passes under `/usr/bin/python3` (termios) and
`~/.platformio/penv/bin/python` (pyserial 3.5).

## What the proof leaves out

`PROOF.md` lists these at its end:
- the minute's 464 passes end to end, and phase 2's 7,500,000 or 3,750,000 blocks: the countdowns were set from
  outside;
- a per-pattern count wrapping its low 16 bits: set from outside;
- more than 1,024 misses in a minute (`l` above 0);
- analog behaviour: gate delays, edge rates, ringing and the RAM's access time.

Author: A.C. Wright.
