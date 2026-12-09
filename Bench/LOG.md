# Bench log

Every bench session on the ACE, newest first, one entry per session. Each entry gives the machine and its boards,
the parts that matter with their date codes or lots, the jumpers and switches, the clock, the ROM, the program, the
result, the session's log folder, and a one-line conclusion. A session that used a board from another AC6502
repository says so, and that repository's `Bench/LOG.md` has a pointer back here.

What the sessions found together is in the findings: [2MHZ.md](2MHZ.md) (2 MHz, 2026-11-09 to 2026-11-11),
[ALLIANCE-RAM.md](ALLIANCE-RAM.md) (the Alliance RAM's read fault, 2026-11-21 to 2026-11-28) and [INPUT.md](INPUT.md)
(the keyboards and joysticks, 2026-11-21 and 22). How the folders and tools are laid out is in [README.md](README.md).
The tools that write new entries are in `Tools/bench/`.

**The board and parts these entries name:**
- **The ACE:** the ACE Board Rev 1.0 with the ACE RAM Patch Rev 1.1 soldered in U12 and U13's place, change 8's SID
  wire, the BAT85 stack under U3, the 10k pull-ups and the 10 µF at J19.
  The build notes' changes went in over the weeks these entries cover: change 8's SID wire on 2026-11-21, so the
  entries before that date are of an ACE whose ARMSID runs on a fixed 1 MHz. U14 held its own 74HC00, `63ANVHK E4`,
  until 2026-11-10, then the 74HCT00 `18ANHYM G4` until the RAM work of 2026-11-23 on.
- **U7, the 32 KB RAM:** the Alliance AS6C62256-55PCN date code 2303, lot CU35010B0862G ("the 2303"); the Alliance
  AS6C62256-55PCN date code 2625, lot CU38037B05W1G ("the 2625", first used on 2026-11-27); and the Hitachi
  HM62256LP-70 marked JAPAN 0432 03225993 ("the Hitachi").
- **U14, the 74HC00 that makes `RB` (pin 8, the RAM's `/OE`) and `WB`:** the TI SN74HC00N `54AG5VM G4`; also the TI
  74HC00 `63ANVHK E4` and the TI 74HCT00 `18ANHYM G4`.
- **U4, the ACIA:** a Rockwell R6551AP; a Rockwell R65C51P2 was tried once (2026-11-10).
- **U1:** a WDC W65C02S6TPG-14 marked A6F180.2 2349G002 ("the first CPU"). The second CPU, used once, has the same
  markings.
- **The other chips named:** U2 the VIA (W65C22N), U3 the PICO9918 PRO video card, U6 the ATmega keyboard controller,
  U8 the ROM socket (an AT28C256), U9 the ARMSID, U15 the banked RAM (AS6C4008), U18 the RTC (DS1511Y), U20 the video
  card's select (74HC138), U21 and U22 the bank latches (74HC573).

---

## 2026-12-09 · romreads at 2 MHz: Alliances on the ACE Alliance RAM Patch 1.0 and directly in U7
<!-- bench session: logs/2026-12-09-alliance-patch/ -->

- **Machine:** ACE: the ACE Board Rev 1.0, with the ACE RAM Patch Rev 1.1; the ACE Alliance RAM Patch Rev 1.0, in U7's socket, C1 fitted, for the runs labelled B; out for the runs labelled A; the ACE SD Adapter Bottom Rev 1.1, with the Top 1.1 and the SanDisk 16 GB card, on J21 for B1-A4; the ACE CF Adapter Rev 1.0, with its CompactFlash card, on J21 in the SD Adapter's place for A5 on
- **Parts:** U7 in turn (each moved 2026-12-09): the ACE Alliance RAM Patch 1.0 carrying an Alliance AS6C62256 date code 2309, never used on the bench before (owner's pick), for B1-B2; the 2309 directly in U7 for A1-A2; the 2625 (AS6C62256-55PCN, lot CU38037B05W1G) directly in U7 for A3-A6, then on the patch for B3-B4, then directly in U7 again for A7 on; U14 TI SN74HC00N 54AG5VM G4; U1 W65C02S6TPG-14 A6F180.2 (the first CPU); J21 in turn: the ACE SD Adapter for B1-A4, the ACE CF Adapter 1.0 with its card for A5-A8, the ACE SD Adapter again for A9 on (each moved 2026-12-09)
- **Supply:** the ACE's own brick; not measured (no meter at the bench; owner: 5.1x V as always)
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed; VGA connected
- **Clock:** 2 MHz
- **ROM:** BIOS 2.2.0
- **Program:** `romreads`
- **Result**, run by run in order:
  - `romreads` ×13: 0 failures (B1), 0 failures (B2), 0 failures (A1), 0 failures (A2), 0 failures (A3), 0 failures (A4), 32 failures (A5), 25 failures (A6), 0 failures (B3), 0 failures (B4), 19 failures (A7), 8 failures (A8), 0 failures (A9)
  - By setup: the 2309 on the patch, the SD Adapter on J21: B1, B2. The 2309 directly in U7: A1, A2. The 2625
    directly, the SD Adapter: A3, A4, and A9 at the end. The 2625 directly, the CF Adapter 1.0 and its card on J21: A5,
    A6, then A7, A8. The 2625 on the patch, the CF Adapter: B3, B4. Every miss was on page `$DF`. Two runs were stopped
    before they finished and started again (A7, A9); neither left a record.
- **Log:** [`logs/2026-12-09-alliance-patch/`](logs/2026-12-09-alliance-patch/)
- **Conclusion:** NT-A, run with `romreads` in place of the scope ROM, counts (owner): with the CF Adapter on J21 the
  2625 missed directly in U7 before and after, and not on the patch, so the patch stays for now as a way to run an
  Alliance in the ACE; it runs the ACE at 2 MHz with no harm seen. Also seen and not explained: with the SD Adapter on
  J21 neither Alliance missed directly. The investigation is on hold until it's explained on paper (owner,
  2026-12-09; [ALLIANCE-RAM.md](ALLIANCE-RAM.md#nt-a-as-run-2026-12-09)). Afterwards the owner put the Hitachi back
  in U7, the ACE's standard configuration.

## 2026-12-09 · The GPIO Card on the ACE's slot and on the Backplane: the timer counts right
<!-- bench session: logs/2026-12-09-gpio-card/ -->

- **Machine:** the ACE, with the ACE SD Adapter on J21 as in the 2026-12-08 entry below. Three setups: (a) a GPIO
  Card Rev 1.0 from 6502-COB, its J2 shunt at `$9400` (IO 6), nothing on its ports, in J17, the ACE's card slot; (b)
  the same card on a Backplane Rev 1.0 from 6502-COB, on a ribbon from J18 (`BUS`); (c) no card, the ACE's own VIA
  (U2). J17 and J18 carry the same 40 nets.
- **Parts:** U7 the Hitachi.
- **Supply:** the ACE's own brick; not measured.
- **Jumpers and switches:** for (a) and (b) IO6 open on SW69, so U2 leaves `$9400` to the card; for (c) every
  position closed.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.2.0 (the reset vector the ACE reports, 46645, is 2.2.0's). `HW=$FF` in both setups: the BIOS found
  the card's 65C22 at IO 6.
- **Program:** 6502-DEV's `dev-via` test, the same `.prg` the DEV ran (`Firmware/DB Controller/bench/build/dev-via.prg`,
  SHA-256 `c49c9ef1…`), loaded over XMODEM and started with `SYS 2060` twelve times in each setup by `via.mjs`. Each
  run writes and reads back DDRB, DDRA, T1LL, T1LH and SR with every value, 80 passes (102,400 writes), then reads
  timer 1 twice, 8 cycles apart, 256 times, then lets timer 1 run out and reads its flag. For (c), `ace-via.asm`
  here: the same program without the DDRA and DDRB writes, because U2's ports carry the keyboard encoders and the
  joystick ports (61,440 writes a run; the timer loop instruction for instruction). Before each setup's runs, T1LL
  written and read back showed a 65C22 at IO 6.
- **Result:** (a) 12 runs of 12 pass: 80 passes, 0 read back wrong, every timer pair 8 apart (3,072 of 3,072), IFR
  `$40`. (b) the same, 12 of 12. (c) the same, 12 of 12. On the DEV on 2026-12-08 the same card on this Backplane
  read 9 for 256 of 256 pairs, and 8 in the DEV Board's own slot (6502-DEV `Bench/logs/2026-12-08-dbc-sitting1/`).
- **Log:** [`logs/2026-12-09-gpio-card/`](logs/2026-12-09-gpio-card/)
- **Conclusion:** with a 65C02 driving the bus, the GPIO Card, the Backplane, the ribbon and the ACE's own VIA count
  right; the DEV's extra count is the DB Controller's (6502-DEV's next work, owner, 2026-12-09).

## 2026-12-08 · The ACE SD Adapter 1.1: bring-up and its bench test
<!-- bench session: logs/2026-12-08-sd-adapter/ -->

- **Machine:** the ACE with the ACE SD Adapter Bottom 1.1 and Top 1.1 (JLCPCB Y105 and Y106, surface-mount parts
  assembled; the Pico 2 on header pins and the stacking headers fitted by the owner) on J21 (`STORAGE`), in place of
  the ACE CF Adapter. VGA, and the serial port to the Mac. The two boards stand 11 mm apart, measured by the owner,
  as the CAD data and the M3 × 11 standoffs have it.
- **Parts:** U7 the Hitachi. The Pico 2, serial `21DC2B091916CBF9`. SD cards: a SanDisk 16 GB microSDHC (the card
  the firmware was tested with on a Pico 2 rig) and an old SanDisk 4 GB SDHC.
- **Firmware:** the Pico 2 held an old media-rig build ("SCP Controller 0.1.0") and was flashed over its USB with
  `picotool load -x -f` to ASDA Controller 1.0.0 (`ASDA Controller.uf2`, SHA-256 `ddfd0be6…`), with the adapter off
  the ACE. Its banner then read 1.0.0.
- **Supply:** the ACE's own brick; not measured.
- **Jumpers and switches:** every position of SW69 closed.
- **Clock:** 1 MHz; then 2 MHz, the can changed by the owner, from 2026-12-09 (the same sitting, after the GPIO Card
  entry above).
- **ROM:** BIOS 2.2.0 (reset vector 46645).
- **Program:** BASIC typed over the serial mirror (`POKE 774,2`): the stock BIOS's `FORMAT`, `SAVE`, `LOAD`, `DIR`,
  `DISK`, `BLOAD` and `BSAVE`, and the adapter's registers by `POKE` and `PEEK`. `k33.mjs` sends each file's bytes over
  XMODEM (`BLOAD addr`), saves them (`BSAVE addr,len,"name"`), loads them back and sends them out over XMODEM
  (`BSAVE addr,len`) to be compared; five files a set, 128, 700 and 512 bytes (a pattern that takes each data line low
  and high alone), 4 KB and 16 KB. `prog.mjs` types a program, `SAVE`s, `NEW`s, `LOAD`s and compares the `LIST`s.
  `rawread.mjs` reads sectors through the registers. On the Mac, cffs and `dd` (with `sudo`). Also 6502-PICOVDP's
  `acectl info` through the mirror, its first run on a real ACE: STAT4–STAT6 172 16 191, reset vector 46645.
- **Result:**
  - **First power-on:** both LEDs lit together for the lamp test, but the BIOS didn't find storage: `HW=$F7`, the
    probe gave up after 30,000 polls, its first status `$D0`. Every register read had D7 set (1→129 … 64→192, 0→128),
    and command `$6C` was taken as `$EC`: D7 was open in both directions between the bus and the Pico. The owner found
    the open joint between U1 pin 14 (B8) and the Pico 2's pin 10 (GP7) and reflowed both ends. Then `HW=$FF`, the
    probe ready at its first poll (0 polls, status `$50`), every bit round-trips, and `$6C` is refused (`$51`, error
    `$04`). IDENTIFY: model "AC6502 ACE SD Adapter", firmware 1.0.0.
  - **The built-in drive, no card:** `FORMAT`; the five files written and read back byte for byte; a program through
    `SAVE`, `NEW`, `LOAD` and `RUN`; `DISK 16` lists `DISK 0`'s files and a file saved on `DISK 16` shows on `DISK 0`.
    Longest busy 2.8 ms; 0 errors.
  - **The 4 GB card:** it started (D2 on), failed its first sector access every try and the restart after it, and on
    a second insertion didn't start at all. The SanDisk 16 GB passed in the same slot between the two. The 4 GB card
    had also given an I/O error on the Mac. It is set aside; the adapter is not at fault.
  - **The SanDisk 16 GB:** IDENTIFY 15,193 disks; `FORMAT`; the five files byte for byte; the program; a program
    loaded from the built-in drive saved to the card, and a file loaded from the card saved to the built-in drive after
    the card was pulled (0 bytes wrong); D2 on with the card in and off when pulled, and the next command used the
    other medium. Longest SD write 5.6 ms, longest busy 6.5 ms; no new error.
  - **cffs, both ways:** the card's first 256 MB read on the Mac (two reads agree): cffs lists the ACE's files and its
    five are byte for byte what went in; the two programs detokenize to the listings. Then cffs added five files to
    `DISK 1` of that image, written back to the card (read back identical), and the ACE read all five byte for byte.
  - **At 2 MHz (2026-12-09), the SanDisk in:** powered on with the card in, `HW=$FF` and the probe ready at its first
    poll. The files written at 1 MHz read back byte for byte, both media's (the card's sets from the ACE and from
    cffs, the built-in drive's first set). New writes at 2 MHz: `FORMAT`, five files each on the card and the built-in
    drive, byte for byte; a program saved, loaded and run; a file loaded from the card saved to the built-in drive
    after the card was pulled (0 bytes wrong), and a program loaded from the built-in drive saved to the card after it
    went back in; D2 off and on with the card; `DISK 17` lists `DISK 1` on the built-in drive. Longest SD write
    13.4 ms, longest built-in write 2.8 ms (the BIOS waits about 430 ms at 2 MHz); 0 errors.
- **Log:** [`logs/2026-12-08-sd-adapter/`](logs/2026-12-08-sd-adapter/)
- **Conclusion:** after the reflow of D7's joint, the adapter's bench test passes at 1 MHz and 2 MHz on the built-in
  drive and an SD card. Left: the scope check of read hold at 2 MHz, reads with the Pico 2 held in reset, and the SD
  clock at 25 MHz.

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

## 2026-11-23 · The EEPROM to BIOS 2.2.0

- **Machine:** no machine: U8's AT28C256, out of the ACE, in the TL866II+.
- **Parts:** U8's AT28C256.
- **Program:** `minipro`: written, verified, and read back to the image twice.
- **Result:** BIOS 2.1.0 → 2.2.0, SHA-256 `ff71d418…`, every read-back matching.
- **Log:** none; the reads are binary and stay on the bench machine.
- **Conclusion:** the ACE runs BIOS 2.2.0 from here on, the release every later entry names.

## 2026-11-23 · The one-wire fix at 2 MHz, the supply voltage, and the banked RAM

- **Machine:** the ACE as on 2026-11-22, with U7's pin 22 bent out and clipped either to U14 pin 6 (inverted `RWB`,
  the one-wire fix) or to U14 pin 8 (`RB`, as built). The 1 MB Flash Cart (6502-VCS) in J17 with
  `CartReads-1M.crt`. Every card on, SW69-6 closed.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB build (6502-VCS).
- **Parts:** the 2303 in U7. U14 in turn: the 74HCT00 `18ANHYM G4`; the 74HC00 `54AG5VM G4`; the 74HC00
  `63ANVHK E4`.
- **Supply:** first the ACE's own brick; from 07:02 UTC a bench supply clipped on J19, set for 4.58, 4.96–5.00, 5.12,
  5.17 and 5.24 V at TP1–TP2; for `bankreads`, the brick again (5.12 V at TP1–TP2).
- **Jumpers and switches:** J1 at 2 MHz; every SW69 position closed.
- **Clock:** 2 MHz.
- **ROM:** BIOS 2.1.0, with the cart's loader.
- **Program:** the soak runner (`soak.mjs`): the write check, `step4d` and `check-ram`, then `step4d` alone for the
  voltage runs, then `bankreads`.
- **Result,** in order:

  | UTC | Setup | Result |
  |---|---|---|
  | 04:30–05:30 | the one-wire fix, 74HCT00 | 36 rounds clean: 7,178,040 writes checked, `step4d` 0, `check-ram` 0 |
  | 05:43 | the one-wire fix, `54AG5VM G4` | one round clean |
  | 05:49 | the one-wire fix, `63ANVHK E4` | one round clean |
  | 05:56 | as built, `63ANVHK E4` | the write check and `check-ram` clean; `step4d` **85** |
  | 07:02 | as built, 4.58 V | `step4d` 0, 0, 0 (one run lost to a knock) |
  | 07:13 | as built, 4.96–5.00 V | `step4d` 0, 0, 0 |
  | 07:18 | as built, 5.12 V, no CF card | `step4d` **4,717, 4,656, 5,384** |
  | 07:29 | the one-wire fix, 5.12 V | clean in three rounds |
  | 07:35 | as built, 5.12 V, CF card in | `step4d` 0, then **49** |
  | 07:39 | as built, 5.12 V, CF card in, hands off | `step4d` **114, 64, 50, 48, 53, 63, 64, 93** |
  | 07:47 | the one-wire fix, 5.12 V, no CF card | clean |
  | 07:54, 08:00 | the one-wire fix, 5.24 V, without and with the CF card | clean |
  | 08:07 | as built, 5.17 V, no CF card | `step4d` 21, 23, 27, 25, 29, 34, 28 |
  | 08:53 | as built, the brick, 5.12 V: `bankreads` | the controls 21,291; the loop from main RAM 146; from either banked window 0 |
  | 09:00 | the one-wire fix, the same | 0 in every condition |

  Two starts are void and filed with the rest: 07:27 (no CF card found) and the runner's crash at 5.00 V.
- **Log:** [`logs/2026-11-23-soak/`](logs/2026-11-23-soak/), one folder a soak
- **Conclusion:** as built, the fault depends steeply on VCC (none at 5.00 V, thousands a run at 5.12 V); the one-wire
  fix read clean in every setup tried, up to 5.24 V; the banked RAM didn't show the fault where the main RAM did.
  The ACE moved to the Hitachi on 2026-11-28, and the one-wire fix was dropped then ([ALLIANCE-RAM.md](ALLIANCE-RAM.md)).

## 2026-11-22 · The one-wire fix, soaked for three hours at 1 MHz

- **Machine:** the ACE as on 2026-11-21, U7's pin 22 bent out and clipped to U14 pin 6 (the one-wire fix). Everything
  on: the write check read `HW_PRESENT` `FF` every round. The CF card in, the 1 MB Flash Cart (6502-VCS) in J17 with
  `CartReads-1M.crt`, verified on the Flash Helper Rev 1.0 (6502-VCS) first.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB build, and the Flash Helper Rev 1.0 (both 6502-VCS).
- **Parts:** the 2303 in U7; the 74HCT00 `18ANHYM G4` in U14.
- **Jumpers and switches:** J1 at 1 MHz; every SW69 position closed.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.1.0 (ROM sum `6A2F 2D`, checked every round), with the cart's loader.
- **Program:** `soak.mjs`, unattended, 23:38 to 02:28 UTC: the write check (every part that takes its byte late,
  each write followed by one of 252 opcodes), `step4d` (the `VIAON` build) and `check-ram`, round after round.
- **Result:** 53 rounds. The write check: 10,567,670 writes, 0 errors. `step4d`: 0 in 848 passes. `check-ram`: 0.
  No hang, no reset. The first start is void: the runner lost the write check's first line and chose the wrong
  `step4d` build ([`soak-2026-11-22T23-22-08-VOID_runner_lost_H_line/`](logs/2026-11-22-soak/)).
- **Log:** [`logs/2026-11-22-soak/`](logs/2026-11-22-soak/) (`SOAK.md` lists every round; `serial.raw` is everything
  the ACE sent)
- **Conclusion:** the one-wire fix lost no write in this setup at 1 MHz.

## 2026-11-22 · The joysticks and the keyboard encoder's ports

- **Machine:** the ACE as on 2026-11-21, with Wizards Lab on the ROM Cart, then BASIC, then BankedDemo on the 512 KB
  Flash Cart (6502-VCS). Joystick 1 a RetroRadionics Arcader at one point.
- **Other boards:** the ROM Cart Rev 1.0a (the AT28C256 build) and the Flash Cart Rev 1.0, 512 KB build (both 6502-VCS).
- **Parts:** U6, the ATmega1284 keyboard controller, reprogrammed in the TL866II+ between steps, from the firmware
  the ACE had (`87aa80b2…`, from 2026-11-21) to builds G1 to G4 and diagnostic builds with counters.
- **Jumpers and switches:** every SW69 position closed.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.1.0.
- **Program:** by hand: keys typed on the ACE keyboard and the PS/2 keyboard while a stick was held, counted on the
  screen; the diagnostic builds' counters read with F12.
- **Result:**
  - Joystick 1 grounds the keyboard matrix's code lines on PORT B, so a key typed with a stick held arrived wrong,
    and a held stick shorted an ATmega output.
  - The first fix (G1) lost about a third of the PS/2 keyboard's bytes. The counters showed the bytes corrupted on
    arrival, and builds that changed one thing at a time found why: PORT B idling as pulled-up inputs let the PS/2
    clock line see false edges. Rejecting those edges (G2) made it clean.
  - G3 counts a held key as the explanation for a read-back that doesn't match; G4 checks the sticks before each row
    of the matrix sweep. With G4: no stray keys with a stick moved, Wizards Lab and BankedDemo working, `:` typed.
- **Log:** [`logs/2026-11-22-joystick-ports/`](logs/2026-11-22-joystick-ports/): the fuse reads after every write.
  The flash and EEPROM reads, and the firmware images, are binary and stay on the bench machine.
- **Conclusion:** fixed in the keyboard controller's firmware, as [INPUT.md](INPUT.md) says; the KEH and IB Controllers,
  6502-COB's and 6502-VCS's copies, take the same change.

## 2026-11-21 · The 1 MB cart's reads: the CF card, the RAM and the cart

- **Machine:** the ACE with the build notes' change 8 (the SID on J1's clock, fitted that day), the `/INT` diode, the
  PICOVDP, SW69-6 open (the VIA off), the VGA unplugged. The 1 MB Flash Cart (6502-VCS) in J17 with
  `CartReads-1M.crt`, verified on the Flash Helper Rev 1.0 (6502-VCS) first.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB build, and the Flash Helper Rev 1.0 (both 6502-VCS).
- **Parts:** U7 the 2303, or the Hitachi (runs 9–10); the 74HCT00 `18ANHYM G4` in U14; the ARMSID in U9 or out; the
  Promaster 128 MB CF card or a SanDisk Ultra II 2 GB.
- **Jumpers and switches:** J1 at 1 MHz; SW69-6 open, the rest closed.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.1.0, with the cart's loader.
- **Program:** `step4d` through `daemon.mjs`, 16 passes a run; failing at 50 or more, clean at 0.
- **Result:** full ACE 2,271; ARMSID out 1,467; ARMSID, CF card and adapter out 0, 0; the adapter back, no card 0; the
  card back 1,415; ARMSID back, no card 0; full ACE with the SanDisk 2,865; the Hitachi in U7 0, 0; the 2303 back 668;
  100 pF from D5 to ground at J18 1,628. Then U7's pin 22 clipped to U14 pin 6 (the one-wire fix) in run 1's setup: 0.
  One start with the clip is void (the Promaster in and IO6 closed, so not the failing setup).
- **Log:** [`logs/2026-11-21-cart-reads/`](logs/2026-11-21-cart-reads/)
- **Conclusion:** the reads failed only with the Alliance in U7, a CF card and the 1 MB cart together: the cart was
  cleared, and the fault is the ACE's. Two days later the CF card was found not to be needed (2026-11-23).

## 2026-11-21 · The serial mirror, and the ARMSID at 2 MHz

- **Machine:** the ACE with the build notes' change 8 (the SID on J1's clock).
- **Parts:** the ARMSID in U9.
- **Jumpers and switches:** every SW69 position closed.
- **Clock:** 1 MHz for the mirror; 2 MHz for the ARMSID.
- **ROM:** a BIOS 2.x build from `main` at `9227e24`, for the mirror check; then 2.1.0 again, read back twice
  (`991ba3c2…`).
- **Program:** acectl's serial library: `POKE 774,2`, a 300-line print loop, 100 rounds of two mirrored bytes then a
  serial write, a 20-line paste with the mirror on. At 2 MHz, `SOUND` by hand.
- **Result:** the mirror was off at boot and silent; `POKE 774,2` answered over serial; the print loop arrived whole
  and in order; the 100 rounds arrived as `WXY` each, none overwritten; the paste listed back exactly; `POKE 774,0`
  and a reset turned it off. At 2 MHz the BIOS found the ARMSID and `SOUND` played an octave up.
- **Log:** none kept.
- **Conclusion:** the serial mirror works on the ACE, and with change 8 an ARMSID follows the CPU's clock at 2 MHz.

## 2026-11-21 · BankedDemo's input

- **Machine:** the ACE with the PICOVDP, BankedDemo on the 512 KB Flash Cart (6502-VCS), the ACE keyboard and a PS/2
  keyboard, joystick 1.
- **Other boards:** the Flash Cart Rev 1.0, 512 KB build (6502-VCS).
- **Parts:** U6, the ATmega1284 keyboard controller, swapped between the firmware the ACE had (F0, read back first
  and found to match its build exactly) and the fix (F1), each read back after writing.
- **Jumpers and switches:** every SW69 position closed, but IO6 open for step 3.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.1.0.
- **Program:** BankedDemo as shipped, a diagnostic build printing each step over serial, the fixed demo, and its
  diagnostic build; serial input sent by the session's script, the rest typed and counted by eye.
- **Result:** with the old firmware and demo, the ACE keyboard did nothing, the stick stepped twice a push, and `A`
  followed by Return over serial stepped twice. The firmware fix alone brought the keyboard back (A/B/A: dead, works,
  dead); the demo fix alone cleared all three; with both, every key, push and byte stepped once. A `BREAK IN 10`
  seen in BASIC afterwards was explained, not a fault of the fix.
- **Log:** [`logs/2026-11-21-bankeddemo-input/`](logs/2026-11-21-bankeddemo-input/): the session's serial log, and a
  dry run against the emulator. The chip reads and firmware images are binary and stay on the bench machine.
- **Conclusion:** three causes, both fixes shipped ([INPUT.md](INPUT.md)).

## 2026-11-19 · The DS1511Y's pins 2, 3, 21 and 25

- **Machine:** no machine: the DS1511Y from U18, out of its socket.
- **Program:** by eye.
- **Result:** the module has no physical pin at 2, 3, 21 or 25; the package leaves those positions empty.
- **Log:** none.
- **Conclusion:** a DS1501 adapter can tie pins 21 and 25 to ground and fit its crystal always, with no jumpers,
  whichever RTC goes in the socket.

## 2026-11-12 · BIOS 2.1.0: the SID probe, the CF probe at 1 and 2 MHz, and the keyboard settle delay

- **Machine:** the ACE, every card fitted, the Promaster 128 MB CF card.
- **Parts:** U8's AT28C256, reprogrammed with BIOS 2.1.0 before the session; the 74HCT00 `18ANHYM G4` in U14.
- **Jumpers and switches:** every SW69 position closed, then IO7 open (the ARMSID disabled); J1 at 1 MHz, then 2 MHz.
- **Clock:** 1 MHz, then 2 MHz.
- **ROM:** BIOS 2.1.0, `991ba3c2…`, read back three times after writing; 2.0.2 before.
- **Program:** acectl's serial library: `HW_PRESENT` and the CF probe's poll count read after every boot, with the
  bytes set to `$FF` first; a CF round trip (16 KB of ROM saved to the card and loaded back, compared on the Mac);
  `JOY(1)` and `JOY(2)` read in a loop while a keyboard was kept busy.
- **Result:**
  - The SID probe: ARMSID enabled, `HW_PRESENT` `$FF` on 10 of 10 boots (5 power-on, 5 RESET); IO7 open, `$BF` on
    10 of 10.
  - The CF probe at 1 MHz: the Promaster ready in 433.6–433.9 ms, against a 3.0 s limit. At 2 MHz: found on 6 of 6
    boots, 429.8–430.2 ms.
  - The round trip: 0 bytes differing whichever clock wrote or read the files.
  - The settle delay: every `JOY()` read 255 while either keyboard was busy (1,500 and 600 reads at 1 MHz, 1,200 of
    each at 2 MHz).
  - One serial hang, back at 1 MHz after several XMODEM sends: deaf until RESET, not seen again in the checks after.
  - A direct `GOTO` or `GOSUB` typed at the prompt did nothing (filed as 6502-BIOS issue #3).
- **Log:** [`logs/2026-11-12-bios/`](logs/2026-11-12-bios/): `boots.jsonl` (each boot), `rt.jsonl` (the round trip),
  `joy.jsonl` (the keyboard check)
- **Conclusion:** BIOS 2.1.0 passed on the ACE at both clocks.

## 2026-11-11 · The Flash Carts at 1 MHz with the 74HCT00, the other writes, and an R65C51P2

- **Machine:** the ACE, the VGA unplugged. A Flash Cart in J17 with the loader for the cart runs.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB and 512 KB builds (6502-VCS); for 13:00, a Serial Card Rev 1.0
  (6502-COB) at IO5.
- **Parts:** the 2303 in U7; the 74HCT00 `18ANHYM G4` in U14. At 13:00 the Serial Card held an R65C51P2 with JP2 and
  JP3 closed (1 MΩ across XTLI–XTLO, 22 pF from XTLI to ground), and the ACE's own IO5 was disabled.
- **Jumpers and switches:** J1 at 1 MHz; SW69-6 open, but closed for 12:10.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.0.x, with the cart's loader for the cart runs.
- **Program:** `step4d` (through `daemon.mjs`); 6502-ACE `Tests/check-ram.mjs` and `hctwrites`; `aciareads` and
  `loadloop.mjs`.
- **Result:**

  | UTC | What | Result |
  |---|---|---|
  | 11:18–11:39 | the 1 MB cart, `step4d` ×16 | 1,134 rising to 2,298 a run: no change from before the 74HCT00 |
  | 11:40–11:59 | the 512 KB cart, `step4d` ×8 | 0 in all eight |
  | 12:10–12:29 | no cart, SW69-6 closed: the banked RAM, the RTC's memory, the CF card | 0 failures in each |
  | 13:00–13:12 | the R65C51P2 on the Serial Card | 6.3 million register reads and 100 XMODEM loads, 0 errors |
  | 16:29–16:39 | the 1 MB cart after an ultrasonic clean, `step4d` ×8 | 1,016 rising to 2,505: no change |

- **Log:** [`logs/2026-11-11-1mhz/`](logs/2026-11-11-1mhz/)
- **Conclusion:** the 74HCT00 didn't cure the 1 MB cart's reads, and the clean didn't either; every other part that
  takes a write did so cleanly; the R65C51P2 runs with the crystal parts the ACE's own Y1 lacks.

## 2026-11-10 · The read fault at 2 MHz: the RAM, U14 and a soak

- **Machine:** the ACE with no cart, from 20:30 UTC the VGA unplugged for most runs. Between the ACE's runs the same
  serial cable went to the KIM (its own entry in 6502-KIM).
- **Parts:** U7 the 2303 or the Hitachi; U14 the 74HC00 `63ANVHK E4` (the ACE's own), the 74HC00 `54AG5VM G4`, or
  the 74HCT00 `18ANHYM G4`; U4 the R6551AP, or an R65C51P2 for one try.
- **Jumpers and switches:** J1 at 2 MHz; SW69-6 open, the rest closed (closed for 18:29).
- **Clock:** 2 MHz, but 1 MHz for the CF round trip at 18:54.
- **ROM:** BIOS 2.0.x.
- **Program:** `romreads` (2,048 passes a run), `cfinit`, `aciareads`, `ramwrites`.
- **Result,** each a pair of runs unless said:

  | UTC | Change | `romreads` |
  |---|---|---|
  | 17:09–17:28 | from power-on, J1 just moved to 2 MHz | 39, 9, 5, 5 |
  | 17:33–18:00 | J1's shunt reseated; the capture box off; shaded from the sun | 1; 0; 0, 0, 0 |
  | 20:30 | the 2303 back in U7 after the KIM | 97, 102 |
  | 20:51 | the Hitachi | 0, 0 |
  | 21:06 | the 2303 again | 1,023, 1,010 |
  | 21:27 | the 2303 not reseated, after a power cycle; pressed, then released | 10 in 1,024 passes |
  | 21:34 | the VGA unplugged | 787, 550 |
  | 21:46 | the VGA back in | 521, 460 |
  | 22:01–22:31 | the Hitachi, VGA out: six runs | 0 in all six |
  | 22:32 | the 2303, U14 `63ANVHK E4` | 108, 65 |
  | 23:06 | U14 `54AG5VM G4` | 0, 0 |
  | 23:19 | U14 `63ANVHK E4` back | 157, 110 |
  | 23:44 | U14 the 74HCT00 | 0, 0 |
  | 00:15–01:11 | the 74HCT00, six `romreads` and six `ramwrites`, alternating | all 0: about 200 million pointer reads, 66 million bytes written and read back |

  Also: with an R65C51P2 in U4 there was no serial at all, and the R6551AP refitted read 0 wrong in `aciareads`. The
  CF card's `DIR` showed D2 read as 0 in names: the USB CF reader on the Mac had written them so (its pin 50 bent into
  pin 49's hole). A SanDisk card written on the Mac and run from the ACE at 1 MHz read back clean (`romreads` card
  build, 0).
- **Log:** [`logs/2026-11-10-2mhz/`](logs/2026-11-10-2mhz/), with each run's console output in `console/` and the two
  soaks' one-line summaries (`soak-ACE-*.summary`)
- **Conclusion:** at 2 MHz the read fault needs both an Alliance in U7 and an early-releasing 74HC00 lot in U14:
  change either and it stops ([2MHZ.md](2MHZ.md)). The rate of one pair wanders by a factor of ten with power cycles
  and refitting, so only A/B/A within minutes counts.

## 2026-11-10 · The 1 MB cart's reads: the bisection's first state, a cold cart, and the tap test

- **Machine:** the ACE as on 2026-11-09, the 1 MB Flash Cart (6502-VCS) in J17 with `CartReads-1M.crt`, the CF card in.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB and 512 KB builds (6502-VCS).
- **Parts:** the 2303 in U7; the 74HC00 `63ANVHK E4` in U14.
- **Jumpers and switches:** SW69-6 open, the rest closed; J1 at 1 MHz, and at 2 MHz for the no-cart runs.
- **Clock:** 1 MHz; 2 MHz for the runs with no cart.
- **ROM:** BIOS 2.0.x, and BIOS 1.6 for three runs; the cart's loader.
- **Program:** `step4d` through `daemon.mjs`; `aciareads`, `romreads` and `loadloop.mjs` with no cart.
- **Result:**
  - From power-on, `step4d` rose from 20 to 733 a run over 23 minutes.
  - No cart, 2 MHz: `romreads` 1,275, every bad read at page `$DF` with D5 read as 1; under BIOS 1.6, 1,027.
    `aciareads` 0 at 1 and 2 MHz. 100 XMODEM loads under BIOS 1.6 at 2 MHz: no replayed input, no errors.
  - The cart cooled outdoors and put in cold: 1,019 in its first run, then 0 in seven.
  - Hands off 1; the cart tapped 559, and 542 hands off after; the 512 KB cart 0 hands off and 0 tapped.
  - After the owner reflowed the 1 MB cart's U5–U7 and its flash chips: 2,247.
- **Log:** [`logs/2026-11-10-cart-bisection/`](logs/2026-11-10-cart-bisection/), with the runners' console output in
  `console/`
- **Conclusion:** the bare ACE fails at 2 MHz with the cart's own signature, so the fault is on the ACE's data bus,
  and the 1 MB cart only tips it over at 1 MHz. The bisection by parts was set aside for `romreads` at 2 MHz.

## 2026-11-09 · The 1 MB cart's reads: steps 1 to 6

- **Machine:** the ACE with the PICOVDP, the CF card in, and a Flash Cart in J17 with the loader for steps 3 on.
- **Other boards:** the Flash Cart Rev 1.0, 1 MB and 512 KB builds (6502-VCS), each programmed on the Flash Helper
  Rev 1.0 (6502-VCS) with `CartReads-1M.crt` or `CartReads-512K.crt` and verified.
- **Parts:** the 2303 in U7; the 74HC00 `63ANVHK E4` in U14.
- **Jumpers and switches:** J1 at 1 MHz; every SW69 position closed, but positions 4 and 6 set as each run says.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.0.x, and the cart's loader.
- **Program:** `romreads`, `openbus`, `cartreads`, `step4`, `step4b`, `sweep`, `step4d`.
- **Result:**
  - Step 1: no cart, `romreads` 0 and 0, cold and after 20 minutes.
  - Step 2: the open bus reads the last byte on the bus, never `$FF`.
  - Step 3: with the loader, 4,393 bad reads at `$CFxx` and 186 at `$D7xx`, every one from the address with A13 (and
    sometimes A12) set.
  - Step 4: only `(zp),y` failed, and only with the pointer at `$3B`/`$3C` (4b) or a few other zero-page places (4c).
  - Step 4d: the CF card's select is a seesaw: connected, `$CF` fails; open, `$D7` fails.
  - Step 6: the 512 KB cart 0 in every run; the 1 MB cart straight after 768, 770, 828; after cleaning its fingers
    and reseating, 132, 1,653, 384. In today's KIM the same cart read 0 (6502-KIM's log, 2026-11-10).
- **Log:** [`logs/2026-11-09-cart-reads/`](logs/2026-11-09-cart-reads/)
- **Conclusion:** the bad reads need the 1 MB cart in this ACE, and the CPU latches the pointer byte with D5 set.

## 2026-11-09 · The Flash Cart on the ACE: BankedDemo, the bank test and a save

- **Machine:** the ACE with the PICOVDP, the CF card in.
- **Other boards:** the Flash Cart Rev 1.0, 512 KB and 1 MB builds (6502-VCS), programmed on the Flash Helper Rev 1.0
  (6502-VCS).
- **Parts:** the 2303 in U7; the 74HC00 `63ANVHK E4` in U14.
- **Jumpers and switches:** J1 at 1 MHz; every SW69 position closed.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.0.x.
- **Program:** BankedDemo on the 512 KB cart; the bank test (`BankTest-1M.crt`), then `ReadTwice` and `ReadModes`,
  on the 1 MB cart; the DOCS `flash-save` sample on the 512 KB cart. Their source is in 6502-VCS
  `Bench/tools/flash-cart-bringup/`.
- **Result:**
  - BankedDemo booted from the cart and showed all eight pictures in bank order; its input misbehaved (the
    2026-11-21 entry).
  - The bank test: every bank value `$00`–`$7F` answered with its own data, U2's 64 banks included; a few sums were
    off by a byte or two a run.
  - `ReadTwice`: 347 mismatches, every failed read `$FF` or the next read wrong; `ReadModes`: `(zp),y` failed,
    `abs,y` never did.
  - `flash-save`: `BEFORE $FF`, `AFTER $5A`, and after a power-off `BEFORE $5A`, as expected.
- **Log:** [`logs/2026-11-09-flash-cart/`](logs/2026-11-09-flash-cart/): the serial captures, the expected sums and
  the emulator's run
- **Conclusion:** both builds bank and save on the ACE. The odd sums started the read tests (the next entry).

## 2026-11-03 · The ACE RAM Patch Rev 1.1

- **Machine:** the ACE with the ACE RAM Patch Rev 1.1 in U12 and U13's place; first with some cards out, then with
  every card fitted.
- **Jumpers and switches:** every SW69 position closed.
- **Clock:** 1 MHz.
- **ROM:** BIOS 2.0.
- **Program:** 6502-ACE `Tests/check-ram.mjs`: 10 restarts reading `HW_PRESENT`, then three runs over every byte of all
  256 banks of both banked-RAM windows.
- **Result:** with every card fitted, `HW_PRESENT` `$FF` on all 10 restarts, and 0 failures in all three runs (12 of 12
  sections each). With fewer cards, `$77` every time and 0 failures.
- **Log:** [`logs/2026-11-03-ram-patch/`](logs/2026-11-03-ram-patch/)
- **Conclusion:** the RAM Patch Rev 1.1 works.
