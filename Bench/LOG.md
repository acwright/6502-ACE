# Bench log

Every bench session on the ACE, newest first, one entry per session. Each entry gives the machine and its boards,
the parts that matter with their date codes or lots, the jumpers and switches, the clock, the ROM, the program, the
result, the session's log folder, and a one-line conclusion. A session that used a board from another AC6502
repository says so, and that repository's `Bench/LOG.md` has a pointer back here.

What the sessions of 2026-11-23 to 2026-11-28 found together is in [ALLIANCE-RAM.md](ALLIANCE-RAM.md). How the
folders and tools are laid out is in [README.md](README.md).

**The board and parts these entries name:**
- **The ACE:** the ACE Board Rev 1.0 with the ACE RAM Patch Rev 1.1 soldered in U12 and U13's place, change 8's SID
  wire, the BAT85 stack under U3, the 10k pull-ups and the 10 µF at J19.
- **U7, the 32 KB RAM:** the Alliance AS6C62256-55PCN date code 2303, lot CU35010B0862G ("the 2303"); the Alliance
  AS6C62256-55PCN date code 2625, lot CU38037B05W1G ("the 2625", first used on 2026-11-27); and the Hitachi
  HM62256LP-70 marked JAPAN 0432 03225993 ("the Hitachi").
- **U14, the 74HC00 that makes `RB` (pin 8, the RAM's `/OE`) and `WB`:** the TI SN74HC00N `54AG5VM G4`; also the TI
  74HC00 `63ANVHK E4` and the TI 74HCT00 `18ANHYM G4`.
- **U1:** a WDC W65C02S6TPG-14 marked A6F180.2 2349G002 ("the first CPU"). The second CPU, used once, has the same
  markings.
- **The other chips named:** U2 the VIA (W65C22N), U3 the PICO9918 PRO video card, U6 the ATmega keyboard controller,
  U8 the ROM socket (an AT28C256), U9 the ARMSID, U15 the banked RAM (AS6C4008), U18 the RTC (DS1511Y), U20 the video
  card's select (74HC138), U21 and U22 the bank latches (74HC573).

---

## 2026-11-28 · The RAM rig, run BRK: the 2625 alone, on the ACE's own supply

- **Machine:** no 6502 machine. The RAM rig is an Arduino Mega 2560 and the RAM on a breadboard, with one 74HC00. The
  Mega replays, cycle for cycle, the bus that the ACE's U7 sees while the ACE runs the scope ROM (the 2026-11-27
  entry), and checks every read of `$3B` and `$3C`. It is logged here because it tests the ACE's U7 bus. No board from
  an AC6502 repository was used.
- **Parts:** the 2625 as the RAM. The 74HC00 `54AG5VM G4`, borrowed from the ACE's U14 and wired as U14 is on the
  ACE. It went back into the ACE's U14 when the rig was taken down, the same day.
- **Supply:** the ACE's own power brick on the breadboard's rails: 5.20 V on the breadboard at power-on. The Mega ran
  on its own regulator from a 9 V adapter, its ground joined to the breadboard's. VCC wasn't read at the end (owner,
  2026-11-28: one reading for the series).
- **Jumpers and switches:** none on the rig.
- **Clock:** the Mega's 16 MHz, eight clocks to a bus cycle: a 2 MHz bus, PHI2 high for 250 ns.
- **ROM:** none. The Mega's firmware is the rig's normal build, SHA-256 `546ff8ad…`.
- **Program:** the replay, for 60 minutes. `riglog.py` logged the rig's status line every minute, and `watch.py`
  watched PA0's stand-in on the scope: CH1 PHI2 at the 74HC00's pin 10, CH2 D5 at the Mega's A5, CH3 D5 at the RAM's
  pin 17, CH4 PA0's stand-in at D51.
- **Result:** clean. 27,801 passes and 896,749,056 checked reads from 16:31:37.8 UTC, with no wrong read. The watcher
  captured no miss in 60 minutes, and 32 references.
- **Log:** [`logs/2026-11-28-ramrig/BRK/`](logs/2026-11-28-ramrig/BRK/)
- **Conclusion:** not seen on the rig on the ACE's supply. Afterwards the rig was taken down, and the investigation
  ended for now (owner, 2026-11-28).

## 2026-11-28 · The RAM rig, run T1: the 2625 alone

- **Machine:** the RAM rig, as in BRK above, with the Hitachi of the bench check swapped for the 2625.
- **Parts:** the 2625; the 74HC00 `54AG5VM G4`, borrowed from the ACE's U14.
- **Supply:** the Mega's 5 V header on the breadboard's rails: 4.97 V on the breadboard, read once for the series.
- **Jumpers and switches:** none on the rig.
- **Clock:** a 2 MHz bus, as in BRK.
- **ROM:** none. The Mega's normal build, `546ff8ad…`.
- **Program:** the replay, for 60 minutes, with `riglog.py` and `watch.py` as in BRK.
- **Result:** clean. 27,800 passes and 896,716,800 checked reads from 12:40:03.8 UTC, with no wrong read. No miss was
  captured in 60 minutes. The same chip with the same 74HC00 failed on the ACE in SCOPEROM's legs L4 and L4b.
- **Log:** [`logs/2026-11-28-ramrig/T1/`](logs/2026-11-28-ramrig/T1/)
- **Conclusion:** not seen on the rig. By the rule fixed before the run, the rig's next runs (the Hitachi, the 2625
  again, the 2303) weren't made.

## 2026-11-28 · The RAM rig: wiring and the bench check, with the Hitachi

- **Machine:** the RAM rig, wired in five stages (`wiring/bench.md`).
- **Parts:** the Hitachi as the RAM, as the control. The 74HC00 `54AG5VM G4`, pulled from the ACE's U14 for the rig on
  2026-11-28.
- **Supply:** the Mega's 5 V header: 4.97 V on the breadboard with the chips in.
- **Jumpers and switches:** none on the rig.
- **Clock:** a 2 MHz bus, PHI2 measured at 500.3 ns and high for 250.7 ns.
- **ROM:** none. The Mega ran the normal build (`ea83bbb4…`), then the inject build (`64df6faf…`), which treats one
  `$3C` read in 80 passes as wrong, to test the counting. After the dump was paced: inject `ab6c0c68…`, then normal
  `546ff8ad…`.
- **Program:** `probecheck.py`, `riglog.py` and `watch.py`.
- **Result:**
  - The first status line showed nearly every read wrong. On the scope, `RWB` never reached the 74HC00's pin 9, so the
    RAM's `/OE` never fell. The wiring was fixed and checked on the scope (`BC/diag/`). That run is kept as the
    record of the wiring fault (`BC/riglog-01.log`), not as a reading of the Hitachi.
  - Then 9 minutes with no miss: 4,166 passes and 134,378,496 checked reads.
  - D5's pattern on the rig matched SCOPEROM's leg L2 on the ACE in 189 of 190 cycles. The one difference is a dummy
    read of `$0250`, a byte that neither the scope ROM nor the rig writes.
  - The inject build counted its misses, set its record of failing bits, and pulsed PA0's stand-in as designed. Its
    dump of the miss log lost whole 128-byte blocks between the Mega and the Mac. After the dump was paced, it
    listed 18 of 18.
- **Log:** [`logs/2026-11-28-ramrig/`](logs/2026-11-28-ramrig/): `wiring/`, `BC/`, `BCi/`, and the session's
  scripts in `tools/`
- **Conclusion:** the rig replays the ACE's U7 bus as designed and counts misses correctly.

## 2026-11-27 · SCOPEROM: the read fault on the scope, at 2 MHz, legs L1 to L8

- **Machine:** the ACE as built, with the ACE CF Adapter and its card and the VGA cable in, and no cart in J17. The
  joysticks, the keyboard matrix header (J22) and the PS/2 keyboard were out, because they share the VIA's port
  lines.
- **Parts:** by leg, in the table below. U8 held the scope ROM on an AT28C256, in place of the BIOS EEPROM.
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed.
- **Clock:** 2 MHz.
- **ROM:** `scoperom.bin`, SHA-256 `a301ae63…`. No BIOS and no serial port; interrupts and the keyboard encoders off.
  From a loop copied into RAM, it reads every byte of pages `$C0`–`$FE` with `lda ($3B),y` and checks each. A miss
  pulls PA0 (J10 pin 4) low for a length that names the event, and holds that bit's J9 pin low until power-off.
- **Program:** `watch.py` on the Rigol over the network, one leg at a time: CH1 PHI2 at U1 pin 37, CH2 D5 at U1 pin
  28, CH3 D5 at U7 pin 17, CH4 PA0. Before L1, `probecheck.py` checked the probes under BIOS 2.2.0
  (`probecheck/`). Every leg started from power-on. L2, L6 and L8 ran to 60 minutes, L4 to 20 misses, and the owner
  ended L1 (55 minutes) and L4b (69 minutes); every leg after L4b ends at 60 minutes, misses or not.
- **Result:**

  | Leg | The change | U7 | U14 | U1 | VCC at TP1–TP2, start / end | Result | J9 |
  |---|---|---|---|---|---|---|---|
  | L1 | as built | the 2303 | `54AG5VM G4` | the first | 5.13 / 5.14 V | fail: 2 misses | D5 |
  | L2 | the Hitachi | the Hitachi | `54AG5VM G4` | the first | 5.16 / 5.15 V | clean: 60 minutes | none |
  | L4 | the second Alliance | the 2625 | `54AG5VM G4` | the first | 5.16 / 5.16 V | fail: 20 misses (1 on D5, 19 on D0) | D0, D5 |
  | L4b | L4 again, CH2 and CH3 on D0 (U1 pin 33, U7 pin 11) | the 2625 | `54AG5VM G4` | the first | 5.16 / 5.16 V | fail: 2 misses, both D0 read as 0 | D0 |
  | L6 | the 74HCT00 | the 2303 | `18ANHYM G4` | the first | 5.16 / 5.16 V | fail: 1 miss | D4 |
  | L8 | the second CPU | the 2303 | `54AG5VM G4` | the second | 5.16 / 5.16 V | fail: 18 misses (12 on D5, 6 on D4) | D4, D5 |

  - In every miss captured on the probed bit, the RAM drove the wrong value while PHI2 was high, and the RAM's pin and
    the CPU's pin agreed.
  - The returns to the as-built parts weren't run. L3 was skipped because the Hitachi already had its A/B/A from the
    build-up; L5, L7 and L9 by the owner's rule that a return follows only a clean change leg.
  - Four starts were void, and are filed beside the legs: L1's first (the watcher's arming), L6's first (the 2303
    seated one pin down, powered for about 3 minutes), and two of L8's (CH3 off D5).
- **Log:** [`logs/2026-11-27-scoperom/`](logs/2026-11-27-scoperom/), one folder a leg. The timing table is in
  `L4b/bench.md`.
- **Conclusion:** every leg with an Alliance in U7 failed, whichever Alliance, gate or CPU; the Hitachi's leg was
  clean.

## 2026-11-26 to 27 · The build-up, the VCC sweep on 0CFR

- **Machine:** the step called 0CFR. The base: U1, U7, U8, the ACIA U4 with U10 and Y1, the clock X1 and U5, the glue
  U11, U14, U16 and U19, U17 with the RAM Patch, and the reset parts on J18. Added to it: the RTC (U18), the ACE CF
  Adapter with its card in J21, and the 1 MB Flash Cart in J17. Everything else out.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB build (6502-VCS), holding `CartReads-1M.crt` and verified on the
  Flash Helper Rev 1.0 (6502-VCS) at the start of the sitting.
- **Parts:** the 2303 in U7, pin 22 in its socket; `54AG5VM G4` in U14; BIOS 2.2.0 in U8, verified by three
  read-backs.
- **Supply:** a bench supply (Wanptek TPS305) clipped to J19, the board's VCC header. Each level was set by the meter
  at TP1–TP2.
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed.
- **Clock:** 2 MHz.
- **ROM:** BIOS 2.2.0, with the cart's loader.
- **Program:** the build-up checker BU2, loaded through the cart's loader over XMODEM: two runs a visit, seed A
  (`$ACE1`) and seed B (`$5EED`), 2,048 passes each. From 4.95 V's first visit on, each run started seconds after a
  reset: by power-on, except that visit's run B, by the reset button.
- **Result**, two runs a visit:

  | Level | Visits, in order |
  |---|---|
  | 5.15 V | fail, fail; then clean, clean (the return) |
  | 5.05 V | fail, fail; fail, fail; fail, fail (a positive control after the return) |
  | 4.95 V | clean, clean; then fail, clean |
  | 4.85 V | fail, clean; then fail, fail |
  | 4.75 V | clean, clean; then clean, clean (4.71–4.74 V during the runs) |

- **Log:** [`logs/2026-11-24-buildup/`](logs/2026-11-24-buildup/): the folders from `step0cfr515-2026-11-26…` to
  `step0cfr505-2026-11-27…`, their `close-step0cfr…` files, and `STEPS.md`
- **Conclusion:** every level from 4.85 to 5.15 V failed. 4.75 V wasn't seen to fail in four runs, and runs at one
  level, with nothing moved, split between clean and fail.

## 2026-11-26 · The build-up, third sitting: the base alone again, then 0CFR

- **Machine:** first 0X, the base (as in the sweep's entry) and nothing else: the CF adapter empty in J21, no cart, no
  RTC. Then 0CFR, as in the sweep's entry.
- **Other boards:** for 0CFR, the Flash Cart Rev 1.0, 1 MB build (6502-VCS), verified on the Flash Helper Rev 1.0
  (6502-VCS) first.
- **Parts:** the 2303 in U7; `54AG5VM G4` in U14; BIOS 2.2.0 in U8.
- **Supply:** the ACE's own brick: 5.19 V at TP1–TP2.
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed.
- **Clock:** 2 MHz.
- **ROM:** BIOS 2.2.0.
- **Program:** the checker BU2, two runs a step, loaded through BASIC (0X) or the cart's loader (0CFR).
- **Result:** 0X, repeated unchanged from the night before: run A clean, run B failed on section 8's sum (STACK:
  `FBAC` against the oracle's `FAAC`). 0CFR: both runs failed (run A 74 mismatches, then a crash; run B 1,551 in
  ROMREADS).
- **Log:** [`logs/2026-11-24-buildup/`](logs/2026-11-24-buildup/): `step0x-2026-11-26T13…` (both runs) and
  `step0cfr-2026-11-26T14…`
- **Conclusion:** the base with the Alliance fails on its own, so no cart, CF card or RTC is needed for the fault.

## 2026-11-25 to 26 · The build-up, second sitting: down to the base

- **Machine:** by step, below. The base is as in the sweep's entry.
- **Other boards:** the Flash Cart Rev 1.0 in both builds (6502-VCS): the 1 MB, and the 512 KB holding
  `CartReads-512K.crt`. Each was verified on the Flash Helper Rev 1.0 (6502-VCS) before use, and the 512 KB after.
- **Parts:** the 2303 in U7, the Hitachi in 0CFRH; `54AG5VM G4` in U14; BIOS 2.2.0 in U8.
- **Supply:** the ACE's own brick: 5.16–5.18 V at TP1–TP2.
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed.
- **Clock:** 2 MHz.
- **ROM:** BIOS 2.2.0, with the cart's loader on cart steps.
- **Program:** the checker BU2, two runs a step.
- **Result**, by step in order:

  | Step | The machine | Step result |
  |---|---|---|
  | −1C | the full machine and the 1 MB cart | fail |
  | −1L | −1C with U15 out (U21 and U22 in) | fail |
  | L2 | −1L with U21 and U22 out too | fail (1 mismatch) |
  | L2 | again, unchanged | fail (1 mismatch) |
  | −1L | U21 and U22 back | fail |
  | −1L512 | −1L with the 512 KB cart | clean |
  | −1L | the 1 MB cart back | fail |
  | −1L512 | again | clean |
  | 0CFL | the base, the 1 MB cart, the CF adapter and card, U21 and U22 | clean |
  | 0CFLT | 0CFL with U9, U3 and a fresh U20, and the VGA cable | clean |
  | −1L | 0CFLT with U2, U6 and U18 | fail |
  | 0CFLV | 0CFLT with U2 and U6 | clean |
  | −1L | U18 back | fail |
  | 0CFLR | 0CFL with U18 | fail |
  | 0CFL | U18 out | clean |
  | 0CFLR | U18 back | clean |
  | 0CFLR | again, unchanged | fail |
  | 0CFR | 0CFLR with U21 and U22 out | fail |
  | 0CFRH | 0CFR with the Hitachi in U7 | clean |
  | 0CFR | the 2303 back | fail |
  | 0CFR512 | 0CFR with the 512 KB cart | fail |
  | 0CFR | the 1 MB cart back | fail |
  | 0CFRNC | 0CFR with the CF card out | fail |
  | 0CFR | the card back | fail |
  | 0CFRX | 0CFR with no cart | fail |
  | 0CFRXNC | 0CFRX with the CF card out | fail |
  | 0X | the base and the 2303 only | clean |

  - U20 (a 74HC138) was fitted backwards for 0CFLT's first start and powered for under 30 seconds. It was replaced,
    and that start isn't counted.
- **Log:** [`logs/2026-11-24-buildup/`](logs/2026-11-24-buildup/): the folders from `step-1c-2026-11-25T14…` to
  `step0x-2026-11-26T05…`, with `STEPS.md`
- **Conclusion:** the fault showed on every machine down to the base with the 2303 and the RTC, and on 0CFR the
  Hitachi was clean where the 2303 failed either side.

## 2026-11-24 · The build-up, first sitting: the positive control and the RAM's A/B/A

- **Machine:** by step, below.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB build (6502-VCS), checked, rewritten and checked again on the Flash
  Helper Rev 1.0 (6502-VCS).
- **Parts:** the 2303 in U7, pin 22 straightened and back in its socket; the Hitachi in −1H; `54AG5VM G4` in U14 for
  every step; BIOS 2.2.0 in U8, verified by three read-backs (SHA-256 `ff71d418…`).
- **Supply:** the ACE's own brick: 5.14–5.18 V at TP1–TP2.
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed. A 10k from J18 pin 3 (`RESB`) to VCC, and a
  reset button to GND.
- **Clock:** 2 MHz.
- **ROM:** BIOS 2.2.0, with the cart's loader on cart steps.
- **Program:** the checker BU2, frozen before the first run: two runs a step, 2,048 passes each.
- **Result**, by step in order:

  | Step | The machine | Step result |
  |---|---|---|
  | −1 | everything fitted, the VGA cable in, no cart | clean |
  | −1C | −1 with the 1 MB cart | fail |
  | −1H | −1C with the Hitachi in U7 | clean |
  | −1C | the 2303 back | fail |
  | −1H | the Hitachi again | clean |
  | −1NC | −1C with the CF card out of its adapter | clean |
  | −1C | the card back | fail |
  | 0CF | the base, the cart, the CF adapter and card | clean |
  | T1 | 0CF with U9, U3 with U20, and the VGA cable | clean |
  | L1 | T1 with U2 and U6 | clean |
  | L2 | L1 with U18 | clean |
  | −1C | L2 with U15, U21 and U22: the full machine | fail |
  | L2 | U15, U21 and U22 out | clean |
  | −1C | back in | fail |

  - −1C's first failures were ROMREADS mismatches, D5 and D4 read as 1.
  - Before −1C, the cart as found differed from its image at one byte, `$FD55E` (`$F5` for `$47`), in a sector that an
    earlier write test saves to RAM and writes back. The record reads it as almost certainly the read fault, written
    into the flash; which run did it isn't known. The cart was reprogrammed and verified, and read back unchanged after
    −1C.
- **Log:** [`logs/2026-11-24-buildup/`](logs/2026-11-24-buildup/): the folders from `step-1-2026-11-24T14…` to
  `step-1c-2026-11-25T00…`, `cart-verify/`, and `STEPS.md`
- **Conclusion:** the checker finds the fault on the full machine with the cart, and the RAM's A/B/A held: the 2303
  failed, the Hitachi was clean, the 2303 failed, the Hitachi was clean.

## 2026-11-24 · SCOPE: `RB` against PHI2, both 74HC00 lots

- **Machine:** the ACE as in the 2026-11-23 entry, the 2303 in U7 with pin 22 jumpered to U14 pin 8 (`RB`).
- **Parts:** U14 the 74HC00 `63ANVHK E4`, then the `54AG5VM G4`.
- **Jumpers and switches, clock, ROM:** as on 2026-11-23.
- **Program:** `rbcap.py` on the Rigol: CH1 PHI2 at U2 pin 25, CH2 `RB` at U7 pin 22, triggered on PHI2 falling, every
  trace saved.
- **Result:** `RB` crossed 2.5 V 7.88 ns after PHI2 with the `63ANVHK E4`, and 5.14 ns after it with the `54AG5VM G4`
  (at 1.4 V, 5.04 and 2.81 ns): within 0.2 ns of the night before. PHI2's high level read 5.12 V.
- **Log:** [`logs/2026-11-24-scope-rb/`](logs/2026-11-24-scope-rb/)
- **Conclusion:** the gates' delays repeat after hours and several refits.

## 2026-11-23 · SCOPE: `RB`'s timing, and `romreads` with three U14 chips and the one-wire fix

- **Machine:** the ACE at BASIC's prompt, every IO on, the CF card fitted, no cart. U7's pin 22 was bent out of its
  socket and jumpered: to U14 pin 8 (`RB`) as built, or to U14 pin 6 (inverted `RWB`) for the one-wire fix.
- **Parts:** the 2303 in U7. U14 in turn: the 74HC00 `63ANVHK E4`, the 74HC00 `54AG5VM G4`, the 74HCT00 `18ANHYM G4`.
- **Supply:** the ACE's own brick: 5.13–5.16 V at TP1–TP2.
- **Jumpers and switches:** J1 at 2 MHz (measured 2.000 MHz, 50% duty); every IO on.
- **Clock:** 2 MHz.
- **ROM:** BIOS 2.2.0.
- **Program:** on the Rigol, `delay.py`, `oe.py` and `pulse.py`: PHI2 to `RB`, and the RAM's `/OE`. On the ACE,
  `romreads` (2,048 passes) and `busmargin` (256 passes), loaded over serial.
- **Result:**

  | U14 | U7's `/OE` | `RB` after PHI2 falls, 2.5 V / 1.4 V | `romreads` failures |
  |---|---|---|---|
  | 74HC00 `54AG5VM G4` | `RB` (as built) | 5.06 / 2.72 ns | 45 |
  | 74HC00 `63ANVHK E4` | `RB` (as built) | 7.81 / 4.89 ns | 14 |
  | 74HCT00 `18ANHYM G4` | `RB` (as built) | 9.74 / 6.86 ns | 4 |
  | 74HC00 `54AG5VM G4` | the one-wire fix | — | 1; then 28 with CH2 off U7 pin 22; then 1 with it back |
  | 74HCT00 `18ANHYM G4` | the one-wire fix | — | 28, then 15; `busmargin` 0 |

  The `RB` delays were measured with PHI2 at U2 pin 25.
- **Log:** [`logs/2026-11-23-scope/`](logs/2026-11-23-scope/): the delay and `/OE` data, and the `romreads` and
  `busmargin` run logs
- **Conclusion:** `romreads` failed in every setup, the 74HCT00 and the one-wire fix included. The session's own
  review found its runs too few, and too often across a handled break, to rank the setups.
