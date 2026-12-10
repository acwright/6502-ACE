> **Archived 2026-11-28.** RAMRIG's record is now in AC6502-ACE `Bench/`: the bench check, T1 and BRK in `LOG.md`, their logs in `logs/2026-11-28-ramrig/`, the firmware generator and proof in `tools/ramrig/`, and what it found, with the runs kept for later, in `ALLIANCE-RAM.md`.
# RAMRIG: the Alliance RAM alone, on an Arduino Mega

**Status: ruled by the owner, 2026-11-28; all seven decisions closed (see *Rulings*). The firmware and its proof are
built (agent, 2026-11-28): `ramrig/`, all four builds, every check in `ramrig/PROOF.md` passing.**
**2026-11-28: the bench check passed with the Hitachi** (`logs/ramrig-2026-11-28/BC`, `BCi`): the replay matches SCOPEROM L2's D5 pattern, no miss in 9 minutes, and the inject build counted and pulsed as designed. One wiring fault (`RWB`) was found and fixed first. The dump lost 128-byte blocks over USB, so it's now paced (owner's ruling; proof rerun, all 103 pass; checked on the bench, 18 of 18). **T1 (the 2625), 12:40–13:41 UTC: clean, no miss in 60 minutes, 896,716,800 checked reads** (`logs/ramrig-2026-11-28/T1`). By the rule for a clean T1: stop and evaluate (*If T1 is clean*). The normal build (`546ff8ad…`) is on the Mega, and the 2625 is in the rig. The ACE's U14 (`54AG5VM G4`) was borrowed for the rig on 2026-11-28 and went back into U14 the same day, when the rig was taken down.** **BRK, the rig on the ACE's brick (5.20 V), 16:31–17:34 UTC: clean, no miss in 60 minutes, 896,749,056 checked reads** (`logs/ramrig-2026-11-28/BRK`; one run, owner's ruling). **The rig was taken down on 2026-11-28 and the investigation ended for now,** except NT-A on the ACE Alliance RAM Patch (PLAN.md P19); RAMRIG's other runs are kept as alternatives if NT-A fails. The theories review is in `logs/reviews/theories-2026-11-28/REPORT.md`; whether any of its new tests runs is the owner's call. The owner added the address question (below) and asked for the datasheets to be
checked (`RAM-DATASHEETS.md`, done 2026-11-27).

Where the build differs from this plan, the section says so in a note marked **As built (changed, 2026-11-28)**, with
the reason. `ramrig/README.md` describes the firmware as built.

This plan takes an Alliance AS6C62256 out of the ACE and puts it on a breadboard with an Arduino Mega 2560 and one
74HC00. The Mega doesn't run 6502 code. It replays, cycle for cycle, the bus that the ACE's U7 sees while the ACE runs
the scope ROM (`scoperom.bin`, SCOPEROM.md). It checks every read of the pointer bytes `$3B` and `$3C`, and it signals
a miss on a pin that behaves like the VIA's PA0. So SCOPEROM's watcher and scope setup work on the rig unchanged.

It stands apart from the other plans:
- **SCOPEROM.md** is finished for the 2 MHz series and closed for now (owner, 2026-11-27). The rig borrows its ROM's
  bus pattern, its watcher and its readings.
- **The ACE** stays as built. Chips borrowed for the rig go back to their places afterwards.
- **No EEPROM is burned and no BIOS is involved.**

## The goals

1. **Primary: does an Alliance AS6C62256 misread with no 6502, no ACE and no ROM,** when it's given the same bus cycles
   the ACE's U7 sees?
2. **If it does: capture the failing read** with SCOPEROM's probes and watcher, and read it the same way.
3. **Later, and only after a fail: change one bus condition at a time** (A/B/A) to find what the fault needs.

**What the outcomes mean:**
- **A fail is strong evidence.** The RAM gives wrong reads on its own, under clean, known timing.
- **A clean run is weak.** It means only "not seen on the rig" (A21). The rig's bus differs from a 6502's in ways
  listed below, and we don't know which conditions the fault needs.

## What the record says

The owner ranks the evidence (2026-11-27): first the scope data, then the strip-down data, both run under rigid
conditions. Everything else may be considered, but it comes third.

**First, the scope data (SCOPEROM, 2026-11-27, 2 MHz, no cart, no BIOS, no serial):**

| Leg | Change | Result | Bits |
|---|---|---|---|
| L1 | as built: Alliance 2303, 74HC00, the first W65C02S | fail | D5 |
| L2 | the Hitachi in U7 | clean, 60 min | none |
| L4, L4b | the second Alliance (2625, lot CU38037B05W1G, new) | fail | D0, D5 |
| L6 | the 74HCT00 in U14 | fail | D4 |
| L8 | the second W65C02S | fail | D4, D5 |

- **Every miss is the read of `$3C`,** the zero-page pointer's high byte, read right after its low byte `$3B`,
  which holds `$00`.
- **The key finding (the owner's headline):** on a bad read, the right byte comes out first, then one bit turns wrong
  33–38 ns after PHI2 rises, and the RAM drives it wrong until PHI2 falls. The rig should be able to show exactly that.
- **Every probed miss read R1.** The wrong value comes out of the RAM while it drives the read, and the CPU's pin and
  the RAM's pin agree.
  - D5's wrong 1s cross 2.5 V 37–38 ns after PHI2 rises at the CPU, and 34–38 ns at the RAM (L1, L4, and all 12 in
    L8).
  - D0's wrong 0s rise at 28 ns, then fall back at 33–36 ns (L4b).
- **The stored byte stays right:** the reads of `$3C` 16 cycles before and after a miss are correct.
- **Timing is recorded, not read** (L4b/bench.md, *Timing*).
  - On a failing `$3C` read, the correct bits came up at 27–28 ns in every leg.
  - The good `$3C` reads just before a miss came up at 39–43 ns at the RAM's pin in L4 and L8 (with the 74HC00), and
    at 27–28 ns in L6 (the 74HCT00). Five of L4's 114 were early too. Some cross 2.5 V early at the CPU's pin, then
    fall back: the "fall-back" in `RAM-DATASHEETS.md`.
  - In the reference captures, every `$3C` read came up early, at 25–28 ns.
  - In L2's references, the Hitachi's data came up at 41–51 ns. Both Alliance chips' references came up at 25–28 ns.

**Second, the strip-down data (the build-up, 2026-11-24 to 27, checker BU2):**
- **All 11 RAM-data misses were zero-page read-backs** with `$00` on the bus just before
  (`logs/reviews/whole-2026-11-27/REPORT.md`, F2, from `bu2_records.csv`).
- **The base with the Alliance fails on its own.**

**Third, everything else:**
- **The fault follows the RAM chip into another machine.** The ACE's Alliance 2303 failed on D4 in the KIM, and the
  KIM's own Alliance 2039 failed on D2. So it has been seen outside the ACE, but always in a 6502 machine.
- **The Hitachi HM62256LP-70 has never failed:** clean in 7 of 7 tries. Only L2 of those is in the scope data.

## The rig

### Parts
- **An Arduino Mega 2560** (on hand). Its ATmega2560 runs at 16 MHz, so one clock is 62.5 ns.
- **A solderless breadboard.** Keep the RAM and the 74HC00 side by side, and keep the wires to the Mega short.
- **The RAM under test,** on the breadboard. Check pin 1 at every insertion.
- **The ACE's own 74HC00, TI `54AG5VM G4`, borrowed from U14** (ruling 2), wired as on the ACE (below). It was in
  every failing scope leg but L6, so `RB`'s edges match the captures. It goes back in U14 after the rig runs.
- **Decoupling:** 100 nF across each chip's supply pins (RAM pins 28 and 14; 74HC00 pins 14 and 7), and 10 µF across
  the breadboard's supply rails.
- **Power:** a 7–12 V adapter on the Mega's barrel jack, with USB connected for the status lines (ruling 4).

### The circuit is the ACE's (Rev 1.0)

From the Rev 1.0 netlist (exported with `kicad-cli`, 2026-11-27):

| RAM pin | Signal | On the ACE | On the rig |
|---|---|---|---|
| 20 `/CE` | `A15` | U1 pin 25 | the Mega's PC7 |
| 22 `/OE` | `RB` = NAND(`RWB`, `PHI2`) | U14 pin 8 (inputs 9 `RWB`, 10 `PHI2`) | the rig's 74HC00, pins 8, 9, 10 |
| 27 `/WE` | `WB` = NAND(`PHI2`, `/RWB`) | U14 pin 11 (inputs 12 `PHI2`, 13 `/RWB`) | the rig's 74HC00, pins 11, 12, 13 |
| — | `/RWB` = NAND(`RWB`, `RWB`) | U14 pin 6 (inputs 4, 5), to pin 13 | the rig's 74HC00, pins 4, 5, 6 |

The rig's 74HC00 gate A (pins 1, 2, 3) makes the ROM's enable on the ACE. It's unused here: tie pins 1 and 2 to GND.

### The wiring

The Mega's full 8-bit ports A, B, C and F sit in the I/O space that `in` and `out` reach in one clock.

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

PB0–PB3 are also the ICSP header's SPI pins; nothing else uses them while the rig runs. The firmware disables JTAG on
PORTF and turns off every pull-up (`PUD`), so the data port floats like a bus when the Mega isn't driving it.

## The bus it replays

**What U7 sees on the ACE** under `scoperom.bin`, from the loop's labels (`scoperom/build/scoperom.lbl`: the loop runs
at `$0200`, `Read` is `$0211`). One `Read` iteration is 16 cycles, and the rig replays it 256 times a page:

| Cycle | Address | R/W | Byte | Who drives the data |
|---|---|---|---|---|
| 1 | `$0211` | R | `$B1` (`lda (zp),y`) | RAM |
| 2 | `$0212` | R | `$3B` | RAM |
| 3 | `$003B` | R | `$00`, the pointer's low byte (**checked**) | RAM |
| 4 | `$003C` | R | the page `p`, the pointer's high byte (**checked: the read under test**) | RAM |
| 5 | `$pp yy` | R | `p` (the ROM page fill) | the Mega, as the ROM. `/CE` is high |
| 6–8 | `$0213`–`$0215` | R | `$DD $00 $BF` (`cmp $BF00,x`) | RAM |
| 9 | `$BFpp` | R | `p` (`Ident`) | the Mega, as the ROM. `/CE` is high |
| 10–11 | `$0216`–`$0217` | R | `$D0 $0A` (`bne Strobe`, not taken) | RAM |
| 12–13 | `$0218`, then a dummy read | R | `$C8` (`iny`) | RAM |
| 14–16 | `$0219`–`$021A`, then a dummy read | R | `$D0 $F6` (`bne Read`, taken) | RAM |

- **The dummy reads' addresses come from Harte's per-cycle W65C02S records**
  (`AC6502-EMULATOR/test-suites/harte`), and the ACE's captures agree. Cycle 13 reads `$0219` again (`iny`), and cycle 16
  reads `$021B`, the next instruction (`bne`, taken).
- **The other sequences are built the same way:**
  - the page start (`stx $3C`, which writes `p` to the RAM; the Mega drives the data);
  - `Next`'s tail, and the pass wrap;
  - the reference read, with its strobe and rise (writes to the VIA at `$9401`; `/CE` is high, and the Mega drives
    the data);
  - both miss paths.
- **On a miss, the rig takes the path the 6502 would take, from the value it read.**
  - Cycle 5 reads the wrong page, and `cmp` fails.
  - Then `Strobe`, then `Miss` or `ProbeMiss`, then `MissWait`, then `Rise`, then back to `Next`.
  - PA0's stand-in goes low on the strobe's write and high on the rise's. So the pulses are 15 cycles for a reference
    read, 51 for a miss on other bits and 99 for a miss on D5, as on the ACE.
- **The RAM's contents are set once,** the way the ROM's reset code leaves them:
  - the 80 loop bytes at `$0200`–`$024F`, from `scoperom.bin` (`__LOOP_LOAD__` `$A03B`);
  - `$3B` = `$00` and `$3C` = `$C0`.

  Nothing else is written, as on the ACE.

**Where the rig differs from the ACE**, so a clean result reads as weak:
- **The address changes later.** A0–A7 change 62.5 ns after PHI2 falls and A8–A15 125 ns after: two port writes, one
  clock apart. The W65C02S changes them all within about 10–30 ns. The address still settles 125 ns before PHI2 rises,
  more than twice the RAM's 55 ns access time.
- **`RWB` changes with PHI2's fall,** not with the address.
- **The sample comes earlier.** The Mega reads the data port 94 ns after PHI2 rises, while the CPU latches at PHI2's
  fall, 250 ns. Every wrong value in SCOPEROM's captures was in place by 38 ns and held to PHI2's fall.
- **The bus is lighter.** There's no CPU, ROM, VIA, ACIA, video, RTC, CF or sound on it, and it runs over breadboard
  wiring. The KIM, with a lighter bus than the ACE, still failed.
- **The supply and ground** are the Mega's, not the ACE's.
- **The bus pauses for reporting:** about 1 ms each minute while the status line goes out over USB.
  - **As built (changed, 2026-11-28):** 0.86–1.2 ms in the proof with few misses, 3.4–3.5 ms once many bits have
    failed (the per-bit counts make the line longer), 7.4 ms with a dump of 19 log entries (26.2 ms once the dump was paced, below), and 0.71–0.77 ms in the
    phase-2 builds. The line's `t=` field gives the previous pause's length, so the log records each one.
- **As built (changed, 2026-11-28), four more differences:**
  - **The Mega lets go of the data bus later:** 187.5 ns after PHI2 falls (clock 3 of the next cycle), not 62.5 ns.
    Clocks 0, 1 and 2 hold the writes to PORTB, PORTA and PORTC, and a clock holds one instruction, so clock 3 is the
    first free one. `RB` and `WB` can't fall until PHI2 rises at clock 4, so the RAM never drives against it; the
    proof checks this at every pin change.
  - **The page byte's "ROM" read is driven later:** 125 ns after PHI2 rises, not 62.5 ns. The firmware first tests
    the page it read, because a page below `$80` (a wrong D7) selects the RAM, which must then drive the byte itself.
  - **PA0's stand-in changes 312.5 ns after the write cycle's PHI2 fall** (clock 5 of the next cycle, on a PORTB
    write with PHI2 high). On the ACE the VIA changes PA0 after that same fall, after its own output delay. The
    watcher counts PHI2 falls back from PA0's falling edge, and the proof checks that every pulse counts the same.
  - **The rig's "ROM" answers the page byte's read with the page number,** whatever the page. That is the ACE's
    ROM's byte for pages `$C0`–`$FE`, the pages the loop reads. A miss that sends the read to another page with A15
    high (`$80`–`$BF` or `$FF`) gets the page number on the rig, and the ACE's ROM or I/O byte on the ACE, so the two
    can take different paths after it. The proof has one: a D6 miss at `$E0`/Y `$70` reads page `$A0`.

## The firmware

**Files, planned, in `buildup/ramrig/`:**
- `ramrig.S`, the firmware.
- `platformio.ini`, which builds it with PlatformIO's avr-gcc (`~/.platformio/penv/bin/pio`) and uploads it over
  USB.
- `rigcheck.py`, the proof.
- `riglog.py`, which logs the status lines.
- `PROOF.md`, written by the proof.

**As built (changed, 2026-11-28):**
- `gen.py` writes `ramrig.S` for each build (`build/<build>/ramrig.S`). The replay is hundreds of hand-timed bus
  cycles, so it's generated from a description of each stretch of the 6502's bus, and the generator stops if the
  bookkeeping doesn't fit a cycle's spare clocks.
- `busmodel.py` is the W65C02S bus model that both the generator and the proof use.
- A `Makefile` replaces `platformio.ini`. The firmware has no Arduino core and no C runtime, so the Makefile calls
  PlatformIO's avr-gcc and avrdude directly (`make`, `make proof`, `make flash-normal`).
- `README.md` describes the builds, the status line and the commands.

**How the code is built:**
- Hand-scheduled AVR assembly with interrupts off.
- One bus cycle is exactly 8 clocks, 500 ns:

  | Clock | Action |
  |---|---|
  | 0 | `out` PORTB: PHI2 low, `RWB` for the new cycle |
  | 1 | `out` PORTA: A0–A7 |
  | 2 | `out` PORTC: A8–A15 |
  | 4 | `out` PORTB: PHI2 high, so `RB` (or `WB`) falls through the 74HC00 |
  | 7 | `in` PINF: the data, latched by the port 94 ns after PHI2 rose (on cycles that are checked) |

- Clocks 3, 5 and 6 are spare. They hold the loads for the next cycle, the checks and the loop counting.
- **As built (changed, 2026-11-28):** the spare clocks also carry the data port's direction. Clock 3 releases it
  (`out DDRF,$00`) after a cycle the Mega drove, clock 5 drives it (`out DDRF,$FF`, PORTF already holding the byte),
  and clock 6 drives the page byte's "ROM" read once the page is known not to be the RAM's. PA0's stand-in changes at
  clock 5. Interrupts are off throughout.

**What the code does:**
- **Writes, and the "ROM" cycles:** the Mega sets the port's value before turning its direction to output. It drives
  from about 62 ns after PHI2 rises until 62.5 ns after PHI2 falls, like the CPU and the ROM.
  - **As built (changed, 2026-11-28):** it drives until 187.5 ns after PHI2 falls, and the page byte's "ROM" read
    from 125 ns after PHI2 rises (see *Where the rig differs from the ACE*).
- **The checks:**
  - every read of `$3B` against `$00`, and every read of `$3C` against `p`;
  - a sticky record of failing bits, in place of J9;
  - a count per bit;
  - the page, Y and bit pattern of the first 1,000 misses.
- **As built (changed, 2026-11-28):**
  - **The log keeps the last 1,024 misses, not the first 1,000:** page, Y, the `$3B` read and the `$3C` read. The log
    is a ring. Wrapping its pointer costs two one-clock instructions in the miss path, where stopping at 1,000 needs a
    compare and a branch, a second path through cycles that must stay eight clocks each. Each status line names the
    first new miss since the line before, so the first misses of every minute are in the log file.
  - **The per-bit counts are made in the pause** from a count per pattern of wrong bits. The miss path has room to
    add one to one count, indexed by the pattern; eight separate counts don't fit its spare clocks.
  - **Misses the 6502 wouldn't notice are counted too.** When a wrong `$3C` read lands on a page whose byte matches,
    `cmp` sees nothing, and the rig follows the 6502 (no strobe). The rig logs the miss with a mark and counts it at
    the next pause. If more than 1,024 misses come in one minute, a marked entry can be overwritten before then, and
    the line's `l=` counts it as lost.
  - **The 6502's own sticky record** (its ORB, J9 on the ACE) is kept as well, and given in the line as `j9=`.
- **Reports over USB:**
  - a status line once a minute: passes, reads checked, misses per bit and the sticky record;
  - the new misses' details with each status line;
  - a final line on request.

  A status line is the only pause in the bus, and the log records each one.
  - **As built (changed, 2026-11-28):** the line gives the first new miss's details (`f=`); the whole log comes on
    request. Any byte sent to the Mega asks for a line at the end of the pass in progress, and `D` asks for a line
    and then the log, oldest first. The fields are listed in `ramrig/README.md`. The port runs at 1,000,000 baud.
- **A second build, `inject`,** writes a wrong byte at `$3C` once every N passes. It's only for the bench self-test
  below, as SCOPEROM's fake ROM image was.
  - **As built (changed, 2026-11-28):** `inject` doesn't write the RAM. Once every 80 passes (10.4 s, the first in
    pass 1) it treats the `$3C` read at `$D7`/Y `$00` as wrong, flipping D5 and D0 by turns, and takes the 6502's
    path for that value: a 99-cycle pulse for D5 and a 51-cycle pulse for D0. The build brief asked for the RAM to be
    left alone, so the self-test checks the counting and the pulses without changing the chip under test.

## The proof before any chip (agent)

1. **`rigcheck.py`** executes `ramrig.S` cycle by cycle. It's an interpreter for the few AVR instructions the
   firmware uses, at their datasheet clock counts.
   - **What it records:** every port change, with its clock.
   - **What it rebuilds:** each bus cycle as U7 would see it: A0–A15, PHI2, `RWB`, the 74HC00's `RB` and `WB`, and who
     drives the data.
   - **What it compares against:** the bus the W65C02S would produce running `scoperom.bin`, over two whole passes,
     a D5 miss and an other-bit miss, with a page change and a pass wrap.
     - **The instruction flow** comes from AC6502-EMULATOR, through its debug protocol as in `scoperom/prove.mjs`.
     - **Each instruction's cycles** come from Harte's per-cycle records. The emulator counts cycles but doesn't
       perform every dummy access.
     - **As built (changed, 2026-11-28):** the bus comes from `busmodel.py`, a W65C02S for the loop's 18 opcodes that
       produces each cycle as Harte's records give it, and reproduces all 180,000 Harte cases for those opcodes. Its
       instruction flow is checked against AC6502-EMULATOR through the debug protocol: 3,000 instructions from reset,
       two whole passes' 132 label stops, the pass wrap, and a D5 and a D4 miss (with `scoperom-fake.bin`). A per-cycle
       model was needed anyway for the dummy accesses, and it takes the faulty SRAM's wrong bytes read by read, as the
       proof's miss scenarios need.
     - **Where the ACE's captures disagree with Harte's records, the captures win.** So far that's one place: the
       dummy cycle of the reset code's `sta $0200,x` (L6/bench.md). The rig doesn't replay the reset code.
   - **What it checks:**
     - every cycle's address, R/W and data source match;
     - every cycle is 8 clocks, with PHI2 high for 4 and low for 4;
     - the Mega never drives the data port while `/CE` and `RB` are both low;
     - every `$3B` and `$3C` read is checked;
     - PA0's stand-in gives 15-, 51- and 99-cycle pulses.
2. **The build:** the clock counts in avr-gcc's listing agree with the interpreter's.
3. **`PROOF.md`** records every check, as SCOPEROM's does.

**Done, 2026-11-28: `ramrig/PROOF.md`, 103 checks, every one passing.** The interpreter runs each build's `.hex`
(the bytes avrdude would flash) and stops on any instruction it doesn't implement. Around it are the Mega's pins (an
`out` takes effect at the end of its clock, and `in` reads the pins latched half a clock before), the 74HC00 and an
ideal AS6C62256, with a faulty-SRAM mode that flips chosen bits on chosen reads. Three phase-1 scenarios run: `clean`
(3 passes), `faults` (4 passes, 20 chosen faults: D5, D0, two bits at once, D7, D6, both bytes wrong, a page crossed,
the reference read, the last page's last read before the pass wrap) and `inject` (2 passes). Besides the checks
above, it checks the sampling slot of every read, the status lines field by field against the model's run, the
pauses, the LED, the log dump, the start-up (the RAM's 82 set-up writes, JTAG and the pull-ups off, the watchdog off),
and that the watcher (`scoperom/watch.py`, read only) classes every pulse as the 6502's path says.

**As built (changed, 2026-11-28):**
- **Step 2:** avr-gcc's listing gives no clock counts. Instead, every timed instruction in `ramrig.S` names its
  cycle and clock in a comment, and the proof checks that each one runs at that clock. Each instruction's clocks in
  the interpreter are checked against the datasheet's Instruction Set Summary (all 50 the firmware runs), and the
  interpreter's register addresses against avr-libc's headers.
- **Set from outside, to reach in a few passes what takes minutes:** the minute's countdown (so a line comes after 2
  passes, not 464), the injection countdown, and one per-pattern count near its 16-bit wrap. `PROOF.md` lists each
  with its scenario. Not exercised: more than 1,024 misses in a minute (`l=` above 0), and analog behaviour (gate
  delays, edge rates, ringing, the RAM's access time).

## The bench check before the first run (owner and agent)

1. **The Hitachi goes in the rig,** with the probes:
   - CH1 on `PHI2` at the 74HC00's pin 10;
   - CH2 on D5 at the Mega's PF5 (header A5), the "CPU end";
   - CH3 on D5 at the RAM's pin 17;
   - CH4 on PA0's stand-in (D51).
2. **The scope shows** PHI2 at 500.0 ns with 250 ns high, and CH2 and CH3 agreeing.
3. **The D5 pattern matches the ACE's.** The reference captures' D5 should match SCOPEROM L2's pattern cycle for
   cycle, which was the Hitachi on the ACE. That's the same check `align.py` made on every leg.
4. **The status lines** count reads and show no miss.
5. **The `inject` build, once:** its misses are counted, the sticky record is right, and the watcher classes its
   PA0 pulses correctly. Then the normal build goes back on.
   - **As built (2026-11-28):** one injection every 10.4 s, D5 (a 99-cycle pulse) and D0 (51 cycles) by turns, so
     about six a minute, and `sc=21` once both have come. Upload with `make flash-inject PORT=...` from `ramrig/`, then
     `make flash-normal`.

## The runs

1. **T1: the second Alliance (2625)**, 60 minutes. It failed fastest of the chips on the ACE (L4).
2. **If T1 fails:**
   - T2, the Hitachi, 60 minutes: the negative control;
   - T3, the 2625 again: the return;
   - T4, the 2303, 60 minutes.
3. **If T1 is clean:** stop and evaluate (below).

**Each run:**
1. **Power off.** Move the chip, checking pin 1. Re-clip CH3 on the new chip.
2. **Owner:** "ready".
3. **Agent:** starts `riglog.py` and the watcher:
   `python3 watch.py T1 --freq 2 --out ../logs/ramrig-<date>/T1 --parts "RAMRIG; <the RAM, its lot>; <the 74HC00, its lot>"`.
   - **As built (2026-11-28):** `python3 riglog.py --out ../logs/ramrig-<date>/T1/riglog.log --minutes 60 --dump`,
     from `ramrig/`. Opening the port resets the Mega, so the rig's count starts when `riglog.py` starts, with the
     `RR normal start v1.0` banner. `--dump` gets the rig's log of misses at the end.
4. **Power on.** The owner reads VCC at the RAM's pins 28 and 14.
5. **Agent:** checks the first references, as in SCOPEROM.
6. **The run ends** at 60 minutes or at 20 captured misses. The rig itself counts every miss all the way. The alert
   sounds at either end.
7. **The owner reads VCC again.** The agent reads the sticky record from the status line.

## The address question (owner, 2026-11-27)

**The owner's idea:** the RAM's address lines change during PHI2-high. A failing read shows the right bits first and
one bit turning wrong at 33–38 ns, which is what a RAM does when its address changes under it. SCOPEROM never probed
an address line, so the idea is untested there. The owner chose to test it on the rig rather than the ACE.

**On the rig, the Mega never changes the address during PHI2-high.** The proof shows this, so a fail on the rig
already rules out the CPU moving the address. Two runs test the rest. Both come after T1 fails, as A/B/A with the
normal replay either side.

1. **A1, the address lines at the RAM's pins.** The normal replay, with CH2 moved from the Mega's D5 to one of the
   address lines that change between `$3B` and `$3C`: A0 (RAM pin 10), A1 (pin 9) or A2 (pin 8). This looks for a
   glitch at the pin: ringing or crosstalk on the breadboard.
2. **A2, the address held still.** A second build reads `$003C` on every cycle. `/CE` stays low, the address never
   changes, `RWB` stays high, and only PHI2 pulses `/OE` through the 74HC00. Every read is checked. If the RAM still
   fails, an address change isn't needed for the fault at all.
   - **A2b:** if A2 is clean, a build that alternates only `$003B` and `$003C`, the two reads that matter.

**The A2 and A2b builds are built and proven (2026-11-28): `fixed` and `alternate`,** in `ramrig/PROOF.md`. Each was
run to its second status line, with faulty-SRAM misses on chosen reads, the last reads of a block among them. Every
cycle is a read of `$003C` (or of `$003B` and `$003C` by turns), the RAM drives it, the Mega samples it at clock 7,
and the line counts every miss before its pause. In `fixed` the address lines are written once, before the loop, and
never again. In `alternate` only A0–A7 are written, once a cycle at clock 1. As built:
- The reads go in blocks of 16 (`fixed`) or 32 (`alternate`) cycles, with a status line once a minute:
  `RR fixed n=<blocks> r=<reads> sb=<$3B sticky> sc=<$3C sticky> t=<previous pause, µs> q=T c=<misses> d=<new>`.
- There are no per-bit counts and no log: one checked read a cycle leaves four or five spare clocks, which the count
  and the sticky bits fill. There's no request byte either.
- PA0's stand-in stays high and the LED stays off, so the watcher sees no pulses: the status lines are the record.
- They go on the bench only after T1 fails, as above.

**Readings for this question, fixed before the runs:**
- **A1:** an address line that moves during PHI2-high on failing reads, and not on good ones, supports the idea. A
  line that stays flat rules it out for that line at the pin. Something inside the chip is still possible.
- **A2 fails:** the fault needs no address change. The idea is ruled out as a requirement.
- **A2 clean, while the replay either side fails:** "not seen without address changes". Then A2b.

## The readings, fixed before T1

- **Each run is clean or fail.**
  - **Fail:** at least one wrong `$3B` or `$3C` read in the rig's record, or a captured miss.
  - **Clean:** only "not seen on the rig" (A21).
  - Counts are recorded, never compared across a change.
- **G1. The RAM fails alone:** T1 fails. The rig's failing bits are recorded beside the same chip's bits on the ACE
  (the 2625: D0 and D5).
- **G2. Captured misses are read as SCOPEROM's R1–R4,** with CH2 at the Mega's pin as the CPU end. R1 means the wrong
  value comes out of the RAM while it drives the read.
- **G3. T2 and T3:** each clean or fail, as A/B/A.

## If T1 is clean

Options for the evaluation, not a procedure:
- **The address timing nearer the 65C02's.** For instance A8–A15 before A0–A7, or both ports written closer to PHI2's
  fall.
- **Another 74HC00 lot.** P11's fast-releasing TI `63ANVHK E4` would be the one, if it's on hand.
- **A heavier data bus:** the inputs of parts like those on the ACE's bus.
- **The ACE's own supply level,** 5.16 V at the RAM.

## Later, only after a fail (each A/B/A)

- **The byte at `$3C`** (all 256 values), and the byte at `$3B`.
- **The cycle rate:** 1 MHz, which is 16 clocks a cycle.
- **The one-wire fix on the RAM alone:** `/OE` moved from `RB` to `/RWB` (the 74HC00's pin 6).
- **The 74HCT00** in place of the 74HC00.
- **The shortest sequence that still fails,** for example only the reads of `$3B` and `$3C`.

## Rules carried over

- **Power off for every change.** Check pin 1 on every insertion; the 2303 was seated one pin down on 2026-11-27.
- **A/B/A,** one change at a time.
- **VCC within 0.05 V** between compared runs.
- **Clean means "not seen"** (A21), and counts are never compared across a change.
- **Not causes, without a pre-registered test** (owner): time of day, warmth, handling, power cycling and probes.
- **The ACE stays as built.**

## Risks

- **The rig's bus isn't a 6502's** (the list above), so a clean result is weak.
- **A firmware fault could drive the data port against the RAM.** There are no series resistors (ruling 3), so the
  proof's contention check is the guard. No build goes on the bench unless that check passes.
- **The breadboard's contacts and wire lengths** add capacitance and ringing. The probes keep SCOPEROM's long ground
  clips, so edge timings and A/B comparisons are the readings to trust, not fine analog detail.
- **The Mega's regulator under load:** VCC is measured at the RAM every run.

## Rulings (owner, 2026-11-28)

Each was the recommendation:
1. **How much to replay:** the whole pass, with both miss paths and PA0's stand-in.
2. **U14's stand-in:** the ACE's own 74HC00 `54AG5VM G4`, borrowed from U14 and wired as on the ACE.
3. **The data lines:** no series resistors. The proof's contention check guards against a firmware fault.
4. **Power:** a 7–12 V adapter on the barrel jack, with USB for the status lines. VCC is measured at the RAM every run.
5. **The limits:** SCOPEROM's. That's 60 minutes a run, the watcher capturing up to 20 misses, and the rig counting
   every miss.
6. **The run order:** T1 the 2625, then T2 the Hitachi, T3 the 2625 and T4 the 2303. If T1 is clean, stop and
   evaluate.
7. **The status line:** once a minute, a pause of about 1 ms, which the log records.

**VCC, ruled at the bench (owner, 2026-11-28):** VCC was read once for the series, 4.97 V on the breadboard with the
chips in. It isn't read again for this test series, so the per-run VCC readings in *The runs* (steps 4 and 7) and the
"VCC within 0.05 V" rule below don't apply to it.

**The dump paced, ruled at the bench (owner, 2026-11-28):** the bench check's inject dump listed 10 of 18 misses. The dump of the miswired start lost exactly 8 entries (128 bytes) at a time, with every line around the gaps intact: whole blocks lost between the Mega's 16U2 and the Mac at 1,000,000 baud. The firmware's own dump was complete in the interpreter. The owner chose to pace the dump before T1: `gen.py`'s `DUMP_GAP_LOOPS`, 1 ms after each line. The status lines and the replay are unchanged. The proof was rerun (103 checks, all passing; normal `546ff8ad…`, inject `ab6c0c68…`; fixed and alternate unchanged).

**The first evaluation option, ruled after T1 (owner, 2026-11-28):** the supply option comes first, run on the ACE's own
brick, not the bench supply, and as one run with no A/B/A. The brick feeds the breadboard's rails, and the Mega stays on
its own regulator with the grounds joined. Everything else is T1's: the normal build, the 2625, the borrowed U14. The
reading: a fail means the RAM fails on the rig on the ACE's brick; clean means only "not seen on the rig on the brick"
(A21). What follows a fail is for the owner to decide then.

**Set aside, after BRK (owner, 2026-11-28):** every other RAM test plan waits, RAMSOAK included, and so do this plan's
T2–T4, the address question (A1, A2, A2b) and *Later*. The owner has ruled the design onto the Hitachi on a 74HC00
(PLAN.md, *Standing rulings*), and the ACE runs those from now on. The investigation goes on only if the review of the
theories, started 2026-11-28 while BRK ran, gives solid new ways to test; otherwise it ends for now. The borrowed U14
goes back in the ACE when the rig is taken down.

**The build's differences, accepted (owner, 2026-11-28),** each as recommended:
- **The Mega holds the data bus until 187.5 ns after PHI2 falls.** It drives only the cycles that are ROM, VIA or write
  cycles on the ACE, never a RAM read, and the three cycles before each `$3B`/`$3C` pair in the loop are RAM reads.
- **Phase 2 has no PA0 pulse.** A2 and A2b ask only clean or fail, which the status lines answer. A pulse can be added
  if A2 fails and a capture is wanted.
- **The rig's "ROM" answers with the page number for any page.** It differs from the ACE only after a D6 miss, and no
  run has shown one.
- **The miss log keeps the last 1,024 misses, and a pause can run to about 3.5 ms** (7.4 ms with a dump). The `t=`
  field records each one.

## Sources

- **SCOPEROM.md,** and its logs under `logs/scoperom-2026-11-27/` (L1–L8, the timing table in L4b/bench.md).
- **`scoperom/scoperom.asm` and `scoperom/build/scoperom.lbl`:** the loop's code, and its addresses.
- **The ACE Rev 1.0 netlist,** from `Hardware/ACE Board/Rev 1.0/ACE Board.kicad_sch` via `kicad-cli sch export
  netlist`:
  - U7.20 = `A15`;
  - U7.22 = `RB` = U14.8;
  - U7.27 = `WB` = U14.11;
  - U14.6 = `/RWB` → U14.13;
  - U14.9 = `RWB`, U14.10 and U14.12 = `PHI2`.
- **AC6502-ACE `REVISIONS.md`:** U14's role, and the one-wire fix.
- **The Arduino Mega's pin map:** `framework-arduino-avr/variants/mega/pins_arduino.h`.
- **The ATmega2560 datasheet:** I/O port timing (a pin is latched half a clock before the `in` that reads it), and
  instruction clocks.
- **The record of the fault following the chip into the KIM:** `ace-cart-read-failures`, and the whole-record review
  of 2026-11-27.
