> **Archived 2026-11-28.** The build-up's record is now in AC6502-ACE `Bench/`: its three sittings and the VCC sweep in `LOG.md`, every run in `logs/2026-11-24-buildup/`, the checker and `bu.mjs` in `tools/`, and what it found in `ALLIANCE-RAM.md`.
# BUILDUP: find the read fault by building the ACE back up

**Status: closed, 2026-11-27 05:45 UTC (A24).** Frozen 2026-11-24 07:10 UTC (*Frozen*). The checker is BU2. Freezing meant:
- the decisions below are confirmed;
- the checker's build hash and seeds are written into *Frozen*;
- a fresh agent has reviewed the checker against *The checker* alone, without the theories.

The reviewer saw BU1, then BU2, then two rounds of fixes; each round's findings and fixes are in `checker/DESIGN.md`.
Its last verdict: freeze once the freeze lock's gaps were fixed, which they were.

Before step −1, U8 is verified with the programmer (*Fixed for every step*).

After the first run, nothing here changes in place. Changes go in *Amendments*, dated, with the reason.

**Where this comes from:** the evaluation in `scope/SCOPE.md` (*Evaluation (2026-11-24)*) and in the RAM Read Hold doc.
- The fault is a real hardware event: a 0 read as 1, nearly always D5 or D4 on the ACE. It happens at the end of a read
  from main RAM whose next cycle goes to ROM, the cart or IO.
- The read-hold explanation has no mechanism. A released bus line keeps its charge, so something has to push it up.
- The failing bit follows the RAM chip.
- Counts swung at breaks where the board was handled, so single runs across a break prove little.

## The questions, in order

1. **Does the new checker find the fault on the full machine as built?** This is the positive control. If it doesn't,
   stop: a clean build-up would mean nothing.
2. **Does the stripped ACE fail at 2 MHz?** Stripped means the CPU, RAM, ROM, serial, clock and glue.
3. **If the stripped ACE fails: which core part decides it?** The candidates are the RAM chip, U14 and the CPU.
4. **If it doesn't fail: which part, added back, makes it fail?**
5. **Then:** catch a failure in the act on the scope. That is a later procedure, not this one.

## Fixed for every step

| Item | Setting |
|---|---|
| Board | The owner's ACE Rev 1.0 as it stands: RAM Patch 1.1, change 8's SID wire, the BAT85 stack under U3, the 10k pull-ups, the 10 µF at J19 |
| U7 | The Alliance AS6C62256 (2303), **pin 22 straightened and back in its socket**: no jumper. Inspect the pin first. If it's cracked, stop and decide. |
| U14 | The 74HC00 `54AG5VM G4`, the same in every step (decided 2026-11-24). It raises `RB` soonest: 5.14 ns after PHI2 at 2.5 V, against 7.88 ns for the `63ANVHK E4` (result 13 in `scope/SCOPE.md`, repeatable within 0.2 ns). If `RB`'s timing plays any part, this chip gives the fault the most chances to show. That makes a clean step the strongest evidence and a failing step the earliest. It is in U14 now. |
| U8 | BIOS 2.2.0 (its `$A000`–`$BFFF` sums to `98EE 18`). Verified with the programmer before step −1: three reads that match each other and `checker/build/bios-2.2.0.bin` (md5 `4f3e45bd…`). The checker sums the ROM twice before every run, and with U8 verified, sums that are wrong both times are a read fault (*Decision rules*). |
| Clock | J1 at 2 MHz |
| Supply | The ACE's own brick. VCC at TP1–TP2 read at the start and end of every step. |
| Serial | The FTDI cable, plugged in once before step −1 and never unplugged |
| Reset | A 10k from J18 pin 3 (`RESB`) to pin 2 (VCC), and a button or jumper from pin 3 to pin 1 (GND), pressed after every power-on. Fitted before step −1, the same at every step. First look under the board for the optional 10k from `RESB` to 5 V (`BOM.md`'s build note); if it's there, leave the J18 10k off. (A meter can't settle it: every chip on `RESB` adds its input diodes.) With U6 in, the ATmega resets the machine at power-on by itself, and its firmware only ever pulls `RESB` low (open-drain since `1c0eb6a`, in the P17 build `528b17e`), so the button is safe with it in. |
| SW69 | Every position closed, the machine's normal setting. A removed part's select goes nowhere. |
| Nothing else | No scope, no keyboard, no VGA until its step, no cart until its step. The board is never moved. |
| Handling | Power off for every change. Change only that step's parts. Log anything else that was touched. |

## The base (step 0)

| In | Out |
|---|---|
| U1 (CPU), U7 (RAM), U8 (ROM) | U2 (VIA), U3 (PICO9918 PRO, its socket stack), U6 (ATmega) |
| U4 (ACIA), U10 (MAX238x), Y1 | U9 (ARMSID), U18 (RTC) |
| X1, U5, the J1 shunt | |
| U11, U14, U16, U19 | U20 (the VDP's select) |
| U17 and the RAM Patch 1.1, which decode the bank latch | U15 (the banked RAM), U21 and U22 (its bank latches) |
| The reset parts on J18 | The CF adapter (J21), anything in J17 |

**The RAM Patch stays in.** It is soldered in, in U12 and U13's place, so it can't come out (owner, 2026-11-24).
- It only listens to the bus: A8, A9, `IO1B`, `IO2B` and `WB`. It drives `B18`, `LOADL` and `LOADH`, which go only to
  U15, U21 and U22.
- U17 (a 74HC30 on A0–A7) stays in with it. U17's output is one of the patch's inputs (its 74HC02's pin 3), and with
  U17 out that input would float. A floating CMOS input can oscillate and draw current, which is noise no step
  should add.
- With U15 out, the BIOS finds no banked RAM, so the base reports `$10`. Its probe writes two patterns to two banks
  and reads them back after other bus cycles, which an empty bus can't fake (AC6502-BIOS `Kernal.asm`, `ProbeRAM`).
  The runner checks the report anyway.

## The steps

One change per step. A part's support chips go in with it.

| Step | Adds | Also changes |
|---|---|---|
| −1 | The full machine as built, everything fitted and the VGA cable in, but no cart: the positive control (question 1) | The cart needs the loader, a different way of running the checker, so it is tested at step 10 |
| 0 | The base | – |
| 1 | U6, the ATmega | Clocked by the same 16 MHz can as PHI2. It also drives `RESB`; the J18 resistor stays. Without the VIA, its encoder enables (CA2, CB2) float high, so it idles. |
| 2 | U2, the VIA (W65C22N) | Adds a PHI2 load at the end of a branch. It also wakes the ATmega's encoders once the BIOS pulls CA2 and CB2 low, so the key scan starts here. That's a second change, but it can't be split: without the ATmega, the VIA's CA1 and CB1 would float. |
| 3 | U18, the RTC | Loads on `RB` and `WB` |
| 4 | The banked RAM: U15, and its bank latches U21 and U22 | U15 loads `RB` and `WB`, and drives the data bus, but only for reads of the windows at `$8000`–`$87FF`, which only the BIOS and section 14 make. U21 and U22 load the data bus. The decode (U17 and the RAM Patch) has been in since the base. |
| 5 | U9, the ARMSID | Drives the bus on its select alone; the select isn't qualified by PHI2 |
| 6 | The CF adapter in J21, no card | A stub on `RB` |
| 7 | The CF card in the adapter | – |
| 8 | U3, the PICO9918 PRO with its socket stack, and U20 | A PHI2 load (U20). No VGA cable yet. |
| 9 | The VGA cable to the monitor | Earths the board through the monitor |
| 10 | The 1 MB Flash Cart in J17 (`CartReads-1M.crt`) | `HRDB` low, so the cart answers `$C000`–`$FFFF`. The checker is loaded through the loader cart, and the oracle uses the cart image for those addresses. Verify the cart's image before this step, as U8's was. |
| ~~11~~ | ~~The W65C22S in place of the N~~ | **Out** (owner, 2026-11-24). It isn't part of the machine as built; it comes in only if the results point at the floating bus. |

The order was decided by the owner on 2026-11-24, with steps 9 and 10 in and 11 out.
- **Steps 1–4, the listeners,** come first. They load the data lines, PHI2, `RB` and `WB`, but the checker's core
  sections never select them.
- **Steps 5–8, the talkers,** come next: parts that drive the bus by their own logic.
- **Why that order:** a talker can't then take the blame for load the listeners would have added anyway.

The build-up may take two or three sittings. Each sitting after the first starts by repeating the last step
unchanged, to check nothing moved in between.

## Each step

1. Power off. Make the step's change and nothing else. Power on and press reset.
2. Wait for the BIOS banner over serial. Read VCC at TP1–TP2.
3. Run `node bu.mjs run STEP A`. It loads the frozen checker over serial (XMODEM from BASIC; at step 10, through the
   loader cart) and runs it.
4. Run `node bu.mjs run STEP B` straight after, touching nothing between the two runs.
5. Read VCC again, and run `node bu.mjs close STEP --start V --end V` with the two readings. It applies the decision
   rules below and adds the step's row to `STEPS.md`.

A run that comes out invalid is repeated with the same command; `close` takes the last valid run of each seed.

## Decision rules (fixed before the first run)

- **A run is valid** only if all of these hold. An invalid run is repeated, never counted.
  - Its banner, seed, pass count and code checksum (K0) are the frozen build's.
  - The hardware the BIOS reports matches the step's parts.
  - The ROM it reads is the pinned BIOS, or at step 10 the pinned cart.
  - It completed, or it stopped in a way that counts as a crash (below).
- **VCC:** a step counts only if its readings at the start and end agree within 0.05 V, and the start is within
  0.10 V of the base's. Otherwise both runs are repeated once the supply has been checked. (Drafted as "within 0.05 V
  of the base"; changed because adding parts can sag VCC by tens of millivolts on its own. See `checker/DESIGN.md`,
  *Decided by Claude*.)
- **A valid run fails** if, once K0 has confirmed the program, anything goes wrong:
  - a mismatch;
  - a sum or chance count that isn't the oracle's;
  - the program changing during the run;
  - a damaged output line;
  - a crash.

  The checker has been proven against injected faults, so each of these is a hardware event.
- **The ROM's sums.** The checker sums `$A000`–`$FFFF` twice before the first pass.
  - Sums that differ between the two readings are a read fault: the run fails.
  - Sums that are wrong but the same both times fail the run too. U8, and the cart for step 10, were verified
    beforehand, so this is a read fault as well. (Raised by the second review: unverified, this case would have read
    as "the wrong BIOS", and been repeated rather than counted.)
  - The one exception: sums that are exactly the other configuration's (the cart's with no cart expected, or the
    reverse). That run is invalid, because the cart is in or out by mistake.
- **A run whose only failure is damaged output** is repeated once, with the same seed. Damaged output means a line
  that lost or changed some of the checker's own characters on its way to the Mac, while every count, sum and check
  that did arrive matched. A line holding a byte the checker never sends is not damaged output: something else ran,
  and the run fails.
  - If the repeat fails in any way, the step fails. If it is clean, it stands.
  - A serial glitch on the Mac's side looks exactly like this, and the base would otherwise go down its expensive
    branch for it. `bu.mjs run` keeps the Mac awake for the whole run.
  - Added on 2026-11-24 after the second review.
- **A step fails** if either deciding run fails. **A step is clean** if both are clean.
- **A run that stops inside FLOW-ROM** (its marker printed, the pass never finished) counts as a failure of that run,
  recorded as a crash in FLOW-ROM. The owner resets the ACE. The run isn't repeated, because the crash is the result
  (owner, 2026-11-24).
- **A run that stops anywhere else:**
  - **It fails, as a crash,** if the checker reported a BRK, or sent bytes it never sends.
  - **It is invalid and repeated** if it stopped with nothing after it, in the middle of a line, or with the BIOS
    banner (a reset). The cause of such a stop can't be told from the host's side.
  - The BRK and stray-byte cases were added on 2026-11-24 (`checker/DESIGN.md`, *Decided by Claude*).
  - **A run the host stopped** (Ctrl-C, or the runner's 45-minute deadline) less than 2 seconds after the checker's
    last progress is a stop of this second kind: invalid, unless something had failed before it. Its markers show
    where it was cut, not where it crashed. (Added after the second review's re-check.)
  - **Mismatches reported anywhere** fail the run as a core failure, even when a damaged line means the run would
    otherwise count as damaged output only.
- **If the base is clean:** add parts in order. At the first step that fails, run an A/B/A:
  1. take that step's part out again, and expect clean;
  2. put it back, and expect a fail;
  3. two runs each time.

  If that confirms it, test the part on the base alone, without the parts added before it. That separates the part
  itself from load building up.
- **If the base fails:** first measure how far its rate moves on its own.
  1. Run three sessions, each starting with a power-off and on, touching nothing else, with two runs per session.
  2. Then swap the core parts one at a time, two runs each:
     - the Hitachi in U7, the control, expected clean;
     - the spare Alliance, never fitted;
     - the other U14 parts (`54AG5VM G4`, the 74HCT00);
     - a second CPU, if one is at hand.
  3. A swap changes the rate only if it moves outside the spread the three sessions showed.
- **Nothing is concluded from a single run.**

## The checker

The checker is a new program, written for this procedure. The old read tests (`romreads`, step4d, `busmargin`,
`bankreads`) were each built around one idea, and the audit in `scope/SCOPE.md` lists their faults. The checker must
not repeat them.

### What it does

- **Exercises every kind of bus cycle,** with the code running from RAM at a fixed address:
  - opcode fetches from RAM and from ROM; operand fetches from RAM (from ROM, only an RTS's own dummy read);
  - zero page;
  - the indexed and indirect reads that take an address's high byte from memory: `(zp),y`, `(zp,x)`, `(zp)`,
    `abs`, `abs,x` and `abs,y`. Zero-page indexed reads have no high byte to take, so they aren't seeded;
  - the stack: JSR, RTS and RTI, including an RTS whose return address points into ROM;
  - read-modify-write;
  - writes, in all 18 store modes.
- **Covers the shape the fault needs on purpose.** That shape is a byte read from RAM that becomes the next cycle's
  address high byte, with that next cycle off RAM. The checker covers it in `(zp),y`, `(zp,x)` and `(zp)`, in
  absolute operands fetched from RAM, in `JMP (ind)`, `JMP (a,x)`, JSR, RTS and RTI. The byte before it and the target
  page are seeded at random, except in JSR, where the byte before is the CPU's own push of the return address.
- **Includes the old `romreads` pattern as one section,** reported on its own: pointer low byte `$00`, ROM pages
  `$C0`–`$FF`.
- **Uses fixed seeds.** The same list of seeds runs in every step, so every step drives the same bus traffic. Its
  length is set in passes, not minutes.

### How it checks

- **Every result is checked against a value computed independently.** The same build and seed, run in AC6502-EMULATOR,
  gives the expected output.
  - ROM reads are checked against the BIOS 2.2.0 image, pinned by its hash rather than whatever `BIOS.bin` is in the
    working tree.
  - With the cart fitted, `$C000`–`$FFFF` is checked against the cart image.
- **Each mismatch is recorded raw:** section, address, expected value, the value read, the byte before it, and the
  instruction. Classifying them is the host's job, and "unexplained" is an allowed answer.
- **RAM holds a pattern that isn't linear,** so the host can tell a read from the wrong address from a wrong data bit.
- **Each section counts its chances,** so a 0 means 0 in N.
- **Counters are 32-bit,** and the host checks that they only ever go up.
- **IO devices that are present** get their own read-back sections, run after the core sections. That way the core
  traffic is identical in every step.

### How it runs

- **Interrupts are off.** The host sends nothing while a run is in progress.
- **It catches BRK and NMI** for the run. A BRK prints where it happened and stops the CPU. An NMI is counted.
- **It mirrors the console to serial** for the run. Whatever the BIOS or BASIC prints after a crash then reaches the
  host with or without video, so a crash is judged the same at every step.
- **Every run prints:** the checker's code checksum, the BIOS's hardware report, the seed, the passes, the ROM's sums,
  per-section counts and chances, and an end mark. Every line carries its own checksum, so a damaged line is seen.
- **The runner** never clears its buffer after the upload, and saves every byte as it arrives. It refuses to count
  a run that is incomplete or has a wrong checksum, and it logs the checker's build hash with every run.
- **A run takes about 13 minutes at 2 MHz** (751,000 cycles a pass, 2,048 passes).

### Before it's frozen

1. In the emulator, every seed's output matches the oracle, with and without the cart.
2. Fault-injected builds are each caught and classified correctly. These must be several kinds, not only the D5
   flip:
   - a bit flip in a random cycle type;
   - a stuck data bit;
   - an address-line error;
   - a lost write.

   As built, the proof has 28 kinds, some run with and without video and two through the cart, and 26 checks of the
   host's own rules (`checker/DESIGN.md`, *Proving it*).
3. On the full machine as built (step −1), it finds the fault.
4. A fresh agent has reviewed it against this section alone.

## Records

Logs go in `buildup/logs/`, one folder per run, named `step<step>-<UTC time>-<seed>[-<label>]`. Each holds:
- `raw.txt`: the raw serial, saved as it arrives;
- `summary.json`: the runner's summary, with the parts fitted, the hardware report, the checker's hash and seed, the
  verdict and every decoded record.

`bu.mjs close` writes `close-step<step>-<UTC time>.json` with VCC at the start and end and the step's verdict, and
adds the step's row to `buildup/STEPS.md`.

## Decisions for the owner

1. **U14:** decided 2026-11-24 (owner: whichever best supports or disproves the data). The `54AG5VM G4`; see *Fixed
   for every step*.
2. **Run length:** decided 2026-11-24. Two runs a step. Each run gives the old `romreads` pattern as many chances as
   one 2,048-pass `romreads` run. With the other sections, a run takes about 13 minutes at 2 MHz, so a step takes
   about half an hour.
3. **The step order:** decided 2026-11-24. As drafted, with steps 9 and 10 in and 11 out.
4. **The power-cycle test:** decided 2026-11-24. Only if the base fails.

## Frozen

- **Frozen:** 2026-11-24 07:10 UTC, checker BU2, 2,048 passes a run.
- **Seed A (`$ACE1`), run 1 of every step:** `checker/build/checker-A.prg`, 6,288 bytes, K0 `3C0C`, SHA-256
  `52ea7654af83063f1be97296c0f1037c715070cff5ecdfb482cb9e43863a765a`.
- **Seed B (`$5EED`), run 2 of every step:** `checker/build/checker-B.prg`, 6,288 bytes, K0 `3A7E`, SHA-256
  `dfa96be3b77ddbeffd46cd9bba33ce5502dd80f1d39e4a34bf5858b660c12cc8`.
- **The proof:** 67 of 67 (`checker/build/PROOF.json`).
- **The sweep:** 232 FLOW-ROM misreads; 222 fail the run, 10 come back unnoticed, and none is invalid or forgiven as
  damaged output (`checker/build/SWEEP.json`).
- **Every file a verdict depends on,** 15 in all, is in `checker/build/FROZEN.json` by SHA-256, with a copy in
  `checker/build/frozen/`:
  - the programs and `BUILD.json`;
  - `checker.asm`, `pads.py` and `bu.mjs`;
  - the oracle files, the proof and the sweep;
  - the BIOS and cart images;
  - the serial library `run` drives the ACE with (`AC6502-PICOVDP/tools/lib/ace.mjs`).
- **The lock:**
  - `run`, `check --save` and `close` refuse to work if any frozen file has changed. Put the copy back, or write an
    amendment.
  - `build`, `oracle`, `prove` and `sweep` refuse to run at all.
  - `close` counts only runs made after the freeze, by these programs and this `bu.mjs`.
  - Leave `AC6502-PICOVDP/tools/lib/ace.mjs` as it is until the build-up is done.
- **The decisions:**
  - the owner's (*Decisions for the owner*, and the step order, FLOW-ROM and pair-plus-sum in
    `checker/DESIGN.md`);
  - Claude's, made at the owner's request (`checker/DESIGN.md`, *Decided by Claude*). Among them are this file's
    VCC rule, the stop rules, the repeat of a run whose only failure is damaged output, and the ROM-sum rule.
- **The reviews,** all by one agent that hadn't seen the theories:
  1. BU1: nine defects, fixed in BU2.
  2. BU2: three defects in how runs were judged, fixed.
  3. A re-check: the IO_MODE byte, the damaged-C-line rule and Ctrl-C, fixed.
  4. A final check: the fixes right, and the freeze lock's gaps fixed and tested on a frozen copy (14 of 14).

## Amendments

### A1, 2026-11-24: the positive control again, with the cart (step −1C)

**Why.** Step −1 closed clean: both runs valid, no mismatch in any section (`STEPS.md`). So question 1 isn't answered
yes, and a build-up from there would mean nothing. That fits the record. On 2026-11-21 the ACE misread only with three
things in together: the Alliance in U7, a CF card and the 1 MB Flash Cart. Taking out any one of them gave 0
(`archive/p11/CART-READS-2026-11-21.md`). Step −1 had no cart, because the cart needs the loader.

**Decided by the owner, 2026-11-24:** repeat the positive control with the cart in.

**Step −1C:** step −1's machine, unchanged, plus the 1 MB Flash Cart in J17 holding `CartReads-1M.crt`.
- It is step 10's configuration: HW `$FF`, the checker loaded through the loader cart, the cart oracle for
  `$C000`–`$FFFF`.
- The frozen runner takes it as a step not in its table, so no frozen file changes:
  - `node bu.mjs run -1c A --hw FF --cart`, then `run -1c B --hw FF --cart`;
  - `node bu.mjs close -1c --start V --end V`.
- Its logs are `logs/step-1c-…`, kept apart from step −1's and step 10's.
- Every rule in *Each step* and *Decision rules* applies unchanged.

**Before it:** the cart's image is verified on the Flash Helper as U8's was: three reads that match each other and
the pinned `checker/build/CartReads-1M.crt`. The cart goes into J17 with the power off. Nothing else is touched.

**After it:** what follows is decided once its result is in, as a further amendment.
- **If −1C fails,** the fault is reproduced. The base and step order then have to be decided again, because the
  record says the fault needs the cart, and the cart comes in only at step 10.
- **If −1C is clean,** the checker doesn't reproduce the fault on this ACE as it stands. The next question is what
  differs from the setups that failed before (`step4d`, `romreads`), not which part causes it.

**Result:** −1C failed, both runs valid (A: 93 mismatches, B: 60), with the record's signature: a RAM byte's D5 or D4
read as 1. The cart read back unchanged afterwards. See `STEPS.md`.

### A2, 2026-11-24: the Hitachi A/B/A, then the build-up with the cart in

**Why.** −1C found the fault, but only with the cart in, and the cart comes in only at step 10. Run that way, steps 0–9
would all be clean whatever their parts do, and prove nothing. The owner also asked whether the cart's own code or
contents could explain the failures, not the machine. The evidence says no:
- the RMW and STACK failures never touch the cart;
- the cart returned the right byte for every wrong address;
- the emulator, with the same program and image, gives 0;
- the cart read back unchanged.

But that is argument, not experiment. Changing only U7, with the same cart, image and checker, settles it.

**Decided by the owner, 2026-11-24:** the Hitachi A/B/A first, then the build-up with the cart in at every step.

**Part 1: the Hitachi A/B/A.** −1C was the first A. Nothing changes but U7.

| Step | U7 | Commands | Expected |
|---|---|---|---|
| −1H | The Hitachi HM62256LP-70 | `run -1h A --hw FF --cart`, `run -1h B --hw FF --cart`, `close -1h …` | clean |
| −1C, again | The Alliance AS6C62256 (2303), back in | `run -1c A --hw FF --cart`, `run -1c B --hw FF --cart`, `close -1c …` | fail |

- Power off for each swap. Inspect the Alliance's pin 22 each time it comes out and goes back. If it cracks, stop and
  decide.
- A repeat of −1C closes afresh: `close` takes only the runs made since that step's last close.
- **If −1H is clean and −1C fails again:** the fault follows U7 with nothing else changed. The cart's code and contents
  are excluded by experiment. Go on to part 2.
- **If −1H fails:** the Hitachi isn't a clean control under this checker. Stop and evaluate before part 2.
- **If −1C comes back clean:** the fault didn't return when only U7 went back. Stop and evaluate the swing before
  part 2.

**Part 2: the build-up with the cart in.** The steps are BUILDUP.md's 0–9, in the same order, each with the 1 MB
Flash Cart in J17. Step 10 is gone: 9C is −1C's machine.
- The Alliance is in U7, as in −1C.
- Each step is named with a C and run by the frozen runner as a step not in its table, with that step's hardware report
  and `--cart`. For example: `run 0c A --hw 10 --cart`, `run 0c B --hw 10 --cart`, `close 0c --start V --end V`.

| Step | HW (`--hw`) | Step | HW (`--hw`) |
|---|---|---|---|
| 0C, the base | `10` | 5C, U9 | `77` |
| 1C, U6 | `10` | 6C, the CF adapter | `77` |
| 2C, U2 | `30` | 7C, the CF card | `7F` |
| 3C, U18 | `34` | 8C, U3 and U20 | `FF` |
| 4C, U15, U21, U22 | `37` | 9C, the VGA cable | `FF` |

- **The base VCC** for the 0.10 V rule is 0C's start. `close` looks only for a close named `0`, so this check is made
  by hand for each step and written in its note.
- **Every other rule stands:**
  - *Each step* and the *Decision rules*;
  - the A/B/A at the first step that fails;
  - the swaps and the three-session spread if the base fails. 0C's Hitachi swap is the A/B/A in part 1, and isn't
    repeated unless the base's result calls for it.
- **The cart is verified** on the Flash Helper at the start of each sitting: three reads that match the pinned image.
  It is moved only with the power off, and its moves are logged.

**Result of part 1:** −1H clean (0, 0); −1C again failed (304, 532). The fault follows U7. See `STEPS.md`.

### A3, 2026-11-24: −1H again, before part 2

**Why.** The Alliance has failed in two sittings, but the Hitachi has been clean in only one. The owner asked for the
control to be repeated too, so each chip has two sittings. The rate also rose about fivefold after the Alliance was
reseated, so one clean sitting of the Hitachi isn't yet enough to show that a reseat can't make it fail.

**Decided by the owner, 2026-11-24:** repeat −1H as A2 has it: the Hitachi in U7, nothing else changed, two runs,
then `close -1h`. A repeat closes afresh. Then part 2 as A2 has it, with the Alliance back in U7 for 0C.
- **If −1H is clean again:** the control holds over two sittings.
- **If it fails:** stop and evaluate before part 2.

**Result of A3:** −1H clean again (0, 0). Over two sittings each, the Alliance failed every run and the Hitachi was
clean every run. See `STEPS.md`.

### A4, 2026-11-24: two targeted tests in place of steps 1C–9C, then the scope

**A correction to A3 and the −1C close note.** Both say the rate rose after the Alliance was reseated, and A3 drew a
conclusion from that. The owner points out that nothing shows the reseat caused it: the counts vary from run to run
anyway (60 to 532 across the four failing runs, and within single runs). Handling is not treated as a cause anywhere in
this procedure. From here on, only clean (0) against fail is read. Counts are recorded, never compared across a change.

**Why.** The build-up was designed to find which part, added back, makes the bare machine fail. Step −1 showed the full
machine is clean without the cart, so the stripped machine without the cart would be clean too. A2 moved the cart in,
but stepping through 1C–9C would only find which parts are needed, not how the fault works, at the cost of two or three
sittings. Two tests answer the questions that still matter, and they decide what the scope (question 5) should look at.

**Decided by the owner, 2026-11-24.**

**Test 1: the CF card out (step −1NC).** This is −1C's machine, the Alliance in U7, with the CF card slid out of its
adapter. Nothing else changes.
- The record contradicts itself here. 11-21 says the card is needed (out, 0). The same file says that on 2026-11-10
  taking the card out "moved the failures rather than stopping them". Both came from the old tools.
- Run with `run -1nc A --hw F7 --cart`, then `run -1nc B --hw F7 --cart`, then `close -1nc …`. The BIOS reports the CF
  card absent (bit 3) with the adapter empty, as at step 6.
- **If −1NC fails:** the card isn't needed. Go to test 2 as 0C.
- **If −1NC is clean:** put the card back and run −1C again (`run -1c A|B --hw FF --cart`). A fail there makes the card
  needed. Go to test 2 as 0CF.

**Test 2: the smallest machine.**
- **0C**, if the card isn't needed: the base (*The base (step 0)*) with the Alliance in U7 and the cart in J17.
  `run 0c A|B --hw 10 --cart`.
- **0CF**, if the card is needed: the same, plus the CF adapter in J21 and the card. `run 0cf A|B --hw 18 --cart`.
- **If it fails:** everything else is cleared at once, and that machine is the one the scope looks at.
- **If it's clean:** something removed for it is needed as well. What to add back is decided then, as a further
  amendment.

**Then the scope** (question 5), on the smallest machine that still fails, as its own procedure. Steps 1C–9C of A2 are
dropped unless a result calls for them.

**Unchanged:** *Each step*, the *Decision rules* and the VCC rule. Test 2 has no base VCC (`close` looks for a step
`0`), so each close notes its start against the last step's. The cart was verified after −1C in this sitting.

### A5, 2026-11-24 18:05 UTC (during −1NC run A, before its result): the Hitachi with the card out

**Decided by the owner:** if −1NC fails, the Hitachi is run in the same machine before test 2. This shows the fault
still follows U7 with the card out, so a fail at 0C can't be put down to anything other than the Alliance.

- **Step −1NCH:** −1NC's machine (the CF card out of its adapter, the cart in), with the Hitachi in U7. Nothing else
  changes. `run -1nch A --hw F7 --cart`, then `run -1nch B --hw F7 --cart`, then `close -1nch …`.
- **If −1NCH is clean:** go to test 2 as 0C, with the Alliance back in U7.
- **If −1NCH fails:** stop and evaluate before test 2.
- **If −1NC is clean,** −1NCH isn't run. A4's −1C repeat with the card back in takes its place.

**Result of A4:** the CF card is needed. −1NC (card out) was clean (0, 0), and −1C with the card back in failed
(105, 89). 0CF (the base, the cart, the CF adapter and card) was clean (0, 0). So the Alliance, the cart and the CF
card are needed but not enough: something else in the full machine is needed too. See `STEPS.md`.

### A6, 2026-11-24: bisect up from 0CF, talkers first

**Decided by the owner, 2026-11-24**, before any of these runs.

Parts out between −1C (fails) and 0CF (clean):
- **the talkers and video:** U9 (ARMSID); U3 (the PICO9918 PRO with its socket stack) with U20; the VGA cable;
- **the listeners:** U2 with U6 (the VIA and ATmega, a pair, as at step 2); U18 (RTC); U15, U21 and U22.

The talkers go first. They drive the bus by their own logic, and U9's select isn't qualified by PHI2. This order also
leaves the ATmega's socket alone unless the talkers are cleared.

Every step is 0CF's machine, the Alliance in U7, the cart in J17, with these added. Two runs each.

| Step | Adds to 0CF | `--hw` |
|---|---|---|
| T1 | U9, U3 with U20, the VGA cable | `D8` |
| T2 | T1 without U9 | `98` |
| T3 | T2 with the VGA cable unplugged | `98` |
| L1 | T1 + U2 and U6 | `F8` |
| L2 | L1 + U18 | `FC` |

- **T1 fails:** run T2.
  - **T2 clean:** U9 is needed. Run T1 again: a fail confirms it (A/B/A).
  - **T2 fails:** U9 isn't needed. Run T3.
    - **T3 fails:** U3 and U20 are needed.
    - **T3 clean:** the VGA cable is needed.
    - Either way, the A/B/A is to put the part back and expect a fail.
- **T1 clean:** the talkers aren't enough. Run L1, then L2. After L2 comes the full machine (`FF`), which fails, so
  the banked RAM would be the last group left.
  - The first addition to fail gets an A/B/A: take it out and expect clean, then put it back.
  - If needed, a group is then split by its own amendment.
- Commands follow the pattern `run t1 A --hw D8 --cart`, then `run t1 B --hw D8 --cart`, then `close t1 …`.
- **Unchanged:** *Each step*, the *Decision rules* and the VCC rule. Counts aren't compared, only clean against fail.
  Each close notes its start VCC against the last step's.

**Result of A6:** T1, L1 and L2 were clean. The full machine (L2 plus U15, U21 and U22) failed. In the A/B/A, L2 was
clean again and the full machine failed again. The banked group is needed. With the earlier results, the fault needs
the Alliance in U7, the cart, the CF card and U15/U21/U22 together, on the core. See `STEPS.md`.
- *Corrected 2026-11-25.* This result first said the talkers and video, the VIA and ATmega, and the RTC are not
  needed. That isn't shown. Each was added back without the banked group, and the machine stayed clean: that shows
  they aren't enough without it. Every failing machine so far has had all of them in. Showing them not needed takes a
  machine that fails without them: 0CF + U15, U21 and U22, nothing else.
- Of the four parts shown needed, the CF card and the banked group each had a full A/B/A. The Alliance had one too
  (A2, against the Hitachi). The cart had only an A/B: step −1 was clean without it, −1C failed with it, and it hasn't
  come out of a failing machine since.

### A7, 2026-11-25: split the banked group (U15 out, the latches in)

**Decided by the owner, 2026-11-25,** before any run of it. It's the next sitting's first test after the checks below.

**From the schematic (ACE Board Rev 1.0 netlist; Rev 1.1 is the same for U15 and its latches).** These are facts
about the circuit, not a finding about the fault:
- **U15 `/CE` (pin 22):** a diode-AND. D2 and D3 (BAT85) pull it low from `IO1B` and `IO2B`, and R27 (10k) pulls it
  up to VCC. Outside a window access, both diodes are reverse-biased and R27 holds `/CE` high.
  - *Corrected 2026-11-25, before any run of A7.* This line first said the node had no pull-up. That was a misreading:
    R27 is on it in both revisions' schematics, and the owner's board has it fitted at 10k. Rev 1.0's value field
    says 1k; BOM.md and the build notes say to fit 10k.
- **U15 `/OE`:** `RB`, shared with U7, U8, U18 and the CF card.
- **U15 A10–A17:** B10–B17, driven only by the paralleled outputs of U21 and U22 (74HC573), which are enabled by
  `IO1B` and `IO2B`. Outside a window access, these float too.
- **U21 and U22:** inputs on D0–D7 (bit-reversed), latched by `LOADL` and `LOADH`.

**Step −1L:** the full machine (−1C's), with U15 out and U21 and U22 in. Run as `run -1l A|B --hw FC --cart`, then
`close -1l …`. The BIOS finds no banked RAM without U15.
- **If −1L is clean:** U15 itself is needed, not only the latches' load on the data bus. A/B/A: U15 back in (the full
  machine, expect a fail). The full machine's two failing sittings on 2026-11-24 come right before it.
- **If −1L fails:** the latches with the rest are enough, and U15 isn't needed. A/B/A: the latches out (= L2, expect
  clean), then back.

**The proposed pull-up test on U15 `/CE` is dropped** (2026-11-25). It rested on the misreading corrected above: R27
already holds `/CE` high. If −1L shows that U15 is needed, the owner decides the next test then.

**The next sitting starts** as *The steps* says: the cart verified (three Helper reads matching the image), then the
last step repeated unchanged (the full machine, `run -1c A|B --hw FF --cart`, expect a fail), then −1L.

### A8, 2026-11-25: the 512 KB cart under the frozen checker

**Why.** Every failing run in the build-up has had the 1 MB Flash Cart in J17, and step −1, with no cart, was clean.
The record says the 512 KB cart doesn't fail in the same ACE (P11, 2026-11-09 and 2026-11-11). Those runs used the old
tools, though, not the frozen checker, and one 512 KB pass did fail (75 at `$CF`, right after its first power-on). The
owner doesn't count them.

**Decided by the owner, 2026-11-25:** run the 512 KB cart under the frozen checker before the build-up closes.

**Why the frozen checker applies unchanged.**
- `CartReads-512K.crt` (`archive/p11/cart-reads/build/`, SHA-256 `69eebfed…9008aee7`, crc32 `5747c0f7`) is byte for
  byte the first 512 KB of the pinned `CartReads-1M.crt`: U1's half.
- Every checker run has bank 0 in the `$C000` window and U1's bank 63 at `$E000` (the run's M line checks it). So the
  CPU reads the same bytes from either cart, and the oracle and the ROM-sum checks hold as they are.
- U2, which only the 1 MB cart has, is never selected during a run (it needs a bank of 64 or more). The difference
  on the bus is physical: a second flash chip, deselected, and a different build of the cart.

**The 512 KB cart.**
- **As found** (2026-11-25, three Helper reads, all identical, `logs/cart512-verify/try1-3.crt`): it holds
  `BankedDemo-VDP-512K.crt` from AC6502-ASM (crc32 `5b5213cc`), not `CartReads-512K.crt`. That image can be put back
  from AC6502-ASM afterwards.
- **Before its first run:** programmed with `CartReads-512K.crt` (`6502-flash program --verify`), then three
  complete reads identical to it.
- **After its last run:** three reads again.
- It goes in and out of J17 with the power off, and it's pressed fully home: the record's one failing 512 KB pass
  may have been a cart not seated.

**The test: a cart A/B/A, the cart the only change.** −1L failed in run A (A7), so −1L is a step that fails whatever
its run B shows. A7's own A/B/A for −1L comes first, then the cart swap on −1L's machine. Placement proposed by Claude
and confirmed by the owner, 2026-11-25, before any run of it.

| Order | Step | Change from the step before | `--hw` | Expected |
|---|---|---|---|---|
| 1 | L2 | U21 and U22 out (A7's A/B/A) | `FC` | clean |
| 2 | −1L | U21 and U22 back in | `FC` | fail |
| 3 | −1L512 | the 512 KB cart in place of the 1 MB | `FC` | ? |
| 4 | −1L | the 1 MB cart back | `FC` | fail |

- **Step 1's `--hw`:** L2 reports `FC` like −1L (the BIOS finds banked RAM through U15, not the latches), as its runs
  on 2026-11-24 did.
- **Commands:** `run -1l512 A --hw FC --cart`, then `run -1l512 B --hw FC --cart`, then `close -1l512 …`; the others
  as before.
- **If −1L512 is clean:** the fault needs the 1 MB cart, not only a cart. Step 4 (expect a fail) completes the A/B/A.
  It won't say whether that is U2's presence or this cart's build; the record's tests for that are a second 1 MB cart,
  or this one with U2 lifted.
- **If −1L512 fails:** the 1 MB cart isn't needed: a cart with U1's image is enough. Step 4 is still run, to show the
  machine unchanged. (Step −1 already showed some cart is needed.)
- **Unchanged:** *Each step*, the *Decision rules* and the VCC rule. Each close notes its start VCC against the last
  step's.

### A9, 2026-11-25: L2 again, after its first close failed

**Why.** A7 and A8 expected L2 to be clean. It failed: run A clean, run B one mismatch (pass 1,753: page `$DB` read
as `$FB`, D5, with `$00` on the bus before it). Under the binary rule, L2 is a failing step. So the banked group (U15,
U21, U22) isn't needed: the fault happened without it. It also means every clean step in this build-up says "not seen
in two runs", not "absent".

**Decided by the owner, 2026-11-25:**
- The clean rule stays as it is. Runs are not lengthened.
- L2 is run again, unchanged, to see whether it fails again.
- Then the build-up goes on under the binary rule as it stands.

**How.**
- Nothing is touched: the machine stays as L2's, with U15, U21 and U22 out and the 1 MB cart in J17. If the ACE is
  silent before a run, a J18 reset is the only thing done.
- `run l2 A --hw FC --cart`, then `run l2 B --hw FC --cart`, then `close l2 …`. A repeat closes afresh. Its start VCC
  is the first close's end reading, since nothing was touched in between.
- The first close stands as FAIL whatever the rerun shows. The rerun is recorded beside it, not in its place.

### A10, 2026-11-25: 0CFL, the group without the talkers and listeners

**Why.** The parts shown to raise the rate most are the Alliance in U7, the 1 MB cart, the CF card and the latches
U21 and U22. Every failing machine so far has also had the talkers and listeners in: U9 (ARMSID), U3 with U20 (the
PICO9918 PRO and its select), the VGA cable, U2 with U6 (the VIA and ATmega) and U18 (the RTC). A6 showed only that
they aren't enough without the banked group. No run has taken them out of a failing machine. 0CFL does.

**Decided by the owner, 2026-11-25:** run 0CFL after A8's step 4.

**Step 0CFL:** the base, the Alliance in U7, the 1 MB cart in J17, the CF adapter in J21 with its card, and U21 and
U22. Nothing else: U15, U9, U3 with its socket stack, U20, the VGA cable, U2, U6 and U18 are out. It is 0CF (A4) plus
the two latches.
- From A8's step 4 (−1L's machine), take out U9, U3 with U20, the VGA cable, U2, U6 and U18, with the power off.
- `run 0cfl A --hw 18 --cart`, then `run 0cfl B --hw 18 --cart`, then `close 0cfl …`. The BIOS reports `$18`, as at
  0CF: the latches aren't reported, and with U15 out there is no banked RAM to find.

**Decision rules, fixed now:**
- **0CFL fails:** the talkers and listeners aren't needed. 0CFL is the smallest failing machine, for the scope and the
  BIOS-free test. A/B/A: U21 and U22 out (= 0CF), then back in (= 0CFL). The splits after that (inside the cart, the
  latches and the CF) are decided then.
- **0CFL is clean:** something among the talkers and listeners is needed. Add them back in two halves:
  - **0CFLT:** 0CFL + U9, U3 with U20, the VGA cable (`--hw D8`).
  - **If 0CFLT fails:** the talkers are needed. A/B/A: the talkers out (= 0CFL), then back. They are split as A6 split
    them (U9, then the VGA cable) if needed.
  - **If 0CFLT is clean:** the listeners are needed, since 0CFLT with them added is −1L, which fails. **0CFLV:** 0CFLT +
    U2 and U6 (`--hw F8`) tells the VIA and ATmega from the RTC.
- **The binary rule stands (A9).** A run with even one mismatch fails. "Clean" means none was seen in two runs, not
  that the rate is zero.
- **If 0CFL fails only at a handful a run** (as L2 did: 0 or 1), the owner decides then which machine the scope uses.
  The binary rule still reads it as a fail. This only keeps the scope off a machine that rarely misreads. (Added by
  the owner, 2026-11-25, before any run of 0CFL.)
- **Getting there after A11:** the 512 KB cart is in J17, so the change to 0CFL also puts the 1 MB cart back. With
  the power off: take out U9, U3 with its socket stack and U20, the VGA cable, U2, U6 and U18, and swap the 1 MB cart
  in. 0CFL is defined as a whole machine, as 0CF was.
- **Unchanged:** *Each step*, the *Decision rules* and the VCC rule. Each close notes its start VCC against the last
  step's.

### A11, 2026-11-25: −1L512 again, before A10

**Why.** A8 is complete: on −1L's machine, the 1 MB cart failed (1,583 and 1,595), the 512 KB cart was clean (0 and
0), and the 1 MB cart failed again (1,098 and 567). But under A9's reading, clean means only that nothing was seen in
two runs. L2 was clean in two runs twice, then failed once in each of the next two closes.

**Decided by the owner, 2026-11-25:** run −1L512 again before A10. If it's clean again, the owner decides then whether
to run it once more or go on to A10.
- The machine is −1L's, with the 512 KB cart in J17 in place of the 1 MB cart, swapped with the power off. The 512 KB
  cart was verified after its first runs (three reads identical to `CartReads-512K.crt`) and has been only in the
  Helper since.
- `run -1l512 A --hw FC --cart`, then `run -1l512 B --hw FC --cart`, then `close -1l512 …`. A repeat closes afresh.
- The binary rule stands: one mismatch in either run makes it a fail.

### A12, 2026-11-25: −1L again after the U20 incident

**Why.** U20 (74HC138, the VDP's select) went in backwards while setting up 0CFLT. The board was on like that for under
30 seconds, and VCC sagged to 4.93 V (the owner's account; `STEPS.md`, *The second sitting*). It was reverse-powered, and its outputs held PHI2, RWB, IO8B
and CSWB mid-rail, so the clock stopped. The board boots again with a fresh U20, but four parts were stressed:
- U5's 2 MHz output, which drives PHI2 through J1;
- U1's RWB output;
- U19's `$9C00` output, which drives IO8B through SW69;
- U20 itself, now replaced by a different chip.

A weakened PHI2 driver could change the fault's rate, and every result from 0CFLT on assumes the machine is the one
that gave the earlier results. −1L is the nearest configuration with a known result: it failed in all six of its
runs today, at 567 to 1,845 a run.

**Decided by the owner, 2026-11-25,** during 0CFLT's run A, before its result: rerun −1L once 0CFLT has closed,
before A10's next step.

**How.**
- From 0CFLT's machine, with the power off, fit U2 and U6 (the VIA and ATmega) and U18 (the RTC). 0CFLT plus the
  listeners is −1L: everything but U15, with the 1 MB cart.
- `run -1l A --hw FC --cart`, then `run -1l B --hw FC --cart`, then `close -1l …`.

**Reading it, fixed now:**
- **−1L fails at its usual level** (hundreds or more a run): the incident didn't change the fault. 0CFLT's result
  stands, and A10 goes on from it. The listeners then come out again for A10's next step.
- **−1L is clean, or fails only at a handful a run** (as L2 did: 0 or 1): the incident changed something. Stop and
  evaluate before any further step. 0CFLT's result can't be read alone, and the suspects are U5, U1, U19 and the new
  U20. The binary rule still gives the verdict; this only says what is done next.
- **Unchanged:** *Each step*, the *Decision rules* and the VCC rule.

**Result of A12, ruled by the owner (2026-11-25):** −1L failed in both runs. Only pass against fail is read in this
build-up; counts are recorded but no pattern is read from them. So the fault is present after the U20 incident, and A10
goes on: 0CFLT was clean and −1L fails, so the listeners are needed. A12's "usual level" and "a handful" wording is
superseded by this and decides nothing.

### A13, 2026-11-25: the RTC's A/B/A, then 0CFLR

**Why.** A10's last step, 0CFLV (everything but U15 and U18), was clean, while −1L (0CFLV plus U18) failed (A12). So
under the binary rule the RTC (U18) is needed. Two questions follow: whether the RTC's result holds when it goes back
in (the A/B/A every other needed part has had), and whether the talkers, VIA and ATmega are needed alongside it.

**Decided by the owner, 2026-11-25,** before any run of either step.

**Step 1: −1L again (the RTC's A/B/A, third leg).**
- From 0CFLV, with the power off, fit U18. Change nothing else. That's −1L: everything but U15, with the 1 MB cart.
- `run -1l A --hw FC --cart`, then `run -1l B --hw FC --cart`, then `close -1l …`.
- **Fails:** the RTC's A/B/A is complete (−1L fails, 0CFLV clean, −1L fails). Go to step 2.
- **Clean:** the RTC result doesn't repeat. Stop and evaluate before step 2.

**Step 2: 0CFLR, the RTC without the talkers, VIA and ATmega.**
- The base, the Alliance in U7, the 1 MB cart in J17, the CF adapter and card, U21 and U22, and U18. Out: U15, U9,
  U3 with its socket stack, U20, the VGA cable, U2 and U6. It is 0CFL plus the RTC.
- From step 1's machine, with the power off: take out U9, U3 with its socket stack and U20, the VGA cable, U2 and
  U6. U20 is a 74HC138 with a notch: it goes back only with the notch matching the socket's.
- `run 0cflr A --hw 1C --cart`, then `run 0cflr B --hw 1C --cart`, then `close 0cflr …`. The BIOS should report `$1C`:
  the RTC, the CF card and serial.
- **Fails:** the talkers, VIA and ATmega aren't needed. 0CFLR is the smallest failing machine, for the scope and the
  BIOS-free test. Its A/B/A takes the RTC out (= 0CFL, clean on 2026-11-25), then puts it back.
- **Clean:** something among the talkers, VIA and ATmega is needed with the RTC. What to add back is decided then.

**Unchanged:** the binary rule (A9, A12's ruling): pass against fail only. *Each step*, the *Decision rules* and the
VCC rule.

### A14, 2026-11-25: 0CFLR again, after its A/B/A didn't repeat

**Why.** 0CFLR's first close failed on a single event: run B's ROM sums disagreed before the first pass (`A216`,
then `A1A8`). In its A/B/A, 0CFL (the RTC out) was clean, and 0CFLR with the RTC back was clean too. So 0CFLR is
now one failing run in four, and "the smallest failing machine" rests on that one event. −1L (0CFLR plus the
talkers, VIA and ATmega) failed in every run on 2026-11-25.

**Decided by the owner, 2026-11-25:** run 0CFLR again, unchanged, for another result, as L2 was rerun in A9.
- Nothing is touched. If the ACE is silent before a run, a J18 reset is the only thing done.
- `run 0cflr A --hw 1C --cart`, then `run 0cflr B --hw 1C --cart`, then `close 0cflr …`. A repeat closes afresh. Its
  start VCC is the last close's end reading.
- The earlier closes stand as they are (FAIL, then clean). What follows is decided once this rerun is in.

**Result of A14:** the rerun failed in both runs (run A on the ROM sums before the first pass, run B in WRITE:
`$DB` read back as `$FB`). 0CFLR's closes are FAIL, clean, FAIL. Under the binary rule it is a failing machine, and
its A/B/A on the RTC ends on a fail. The talkers, VIA and ATmega aren't needed.

### A15, 2026-11-25: 0CFR, the latches out of 0CFLR

**Why.** L2 showed the latches (U21, U22) aren't needed on the big machine. Whether they're needed on the smallest
failing machine, 0CFLR, isn't shown.

**Decided by the owner, 2026-11-25:** run 0CFR next.

**Step 0CFR:** 0CFLR without U21 and U22: the base, the Alliance in U7, the 1 MB cart in J17, the CF adapter and its
card, and U18. Taken out with the power off; nothing else changes.
- `run 0cfr A --hw 1C --cart`, then `run 0cfr B --hw 1C --cart`, then `close 0cfr …`. The BIOS reports `$1C`, as
  at 0CFLR: the latches aren't reported.
- **Fails:** the latches aren't needed here either. The smallest failing machine is the base, the Alliance, the 1 MB
  cart, the CF card and the RTC. Its A/B/A is decided then.
- **Clean:** the latches are needed on the small machine. A/B/A: U21 and U22 back (= 0CFLR), expect a fail.
- **Unchanged:** the binary rule (pass against fail only), *Each step*, the *Decision rules* and the VCC rule.

### A16, 2026-11-25: the needed parts confirmed on 0CFR

**Why.** 0CFR (the base, the Alliance, the 1 MB cart, the CF adapter and card, and the RTC) fails: A15's run A
failed on the ROM sums and in ROMREADS. It is the smallest failing machine. Of its four needed parts, only the RTC
has been shown needed on a machine this small (0CFL clean, 0CFLR failing). The Alliance, the 1 MB cart and the CF card
were each shown needed on a bigger machine (−1C, −1L). Each is now taken out of 0CFR on its own.

**Decided by the owner, 2026-11-25:** the three confirmations, the Hitachi first.

**The order.** Each removal is followed by 0CFR again, which is that check's third leg and the next check's start.
Each change is made with the power off, and nothing else changes.

| Order | Step | Change from 0CFR | `--hw` | Expected |
|---|---|---|---|---|
| 1 | 0CFRH | the Hitachi HM62256LP-70 in U7 in place of the Alliance | `1C` | clean |
| 2 | 0CFR | the Alliance back | `1C` | fail |
| 3 | 0CFR512 | the 512 KB cart in J17 in place of the 1 MB | `1C` | clean |
| 4 | 0CFR | the 1 MB cart back | `1C` | fail |
| 5 | 0CFRNC | the CF card out of its adapter (the adapter stays in J21) | `14` | clean |
| 6 | 0CFR | the card back | `1C` | fail |

- `run <step> A --hw <hw> --cart`, then `run <step> B --hw <hw> --cart`, then `close <step> …`. 0CFRNC reports `$14`:
  the BIOS finds no CF card, as at −1NC.
- **The Alliance's pin 22** is inspected each time it comes out and goes back. If it cracks, stop and decide.
- **The 512 KB cart** is verified on the Helper before step 3 if it has been reprogrammed since its last check.
  Otherwise its three reads after −1L512 stand.

**Reading each, fixed now:**
- **The removal is clean and 0CFR fails again:** that part is needed on the smallest machine.
- **The removal fails:** that part isn't needed on the smallest machine. Stop and evaluate before the next check.
- **The removal is clean but 0CFR then comes back clean:** the check didn't repeat. Stop and evaluate, as in A9 and
  A14.
- **Unchanged:** the binary rule (pass against fail only), *Each step*, the *Decision rules* and the VCC rule.

### A17, planned 2026-11-25 for the next sitting: a VCC sweep on 0CFR, from a bench supply

**Why.** The claim "VCC decides it, from about 5.0 V" is still *Not shown* (the RAM Read Hold doc's claims table):
it came from one session with the old tools, and every build-up step so far has run on the ACE's own brick at 5.14 to
5.18 V. 0CFR is the smallest failing machine, so it gets the sweep.

**Decided by the owner, 2026-11-25:** after A16, in the next sitting, run 0CFR from a bench power supply, stepped
down from 5.18 V to 4.6 V. The details below are a plan; the owner confirms them before the first run.

**The machine:** 0CFR as A16 leaves it (the base, the Alliance, the 1 MB cart, the CF adapter and card, and U18),
with the bench supply in place of the brick at the same input. That's the one change from *Fixed for every step*
(Supply). Nothing else is touched for the whole sweep.

**The supply** (set by hand):
- Set the current limit before the first power-on: read the draw at 5.18 V and set the limit about 0.3 A above it.
  A fault like the U20 reversal then folds back instead of feeding a short.
- Each level is set by the reading at **TP1–TP2**, within 0.01 V, not by the supply's own display.
- Between levels: output off, set the next level, output on, J18, read TP1–TP2 and trim, then run.

**The levels (at TP1–TP2), confirmed by the owner, 2026-11-25:** from 5.15 V down to 4.75 V in 0.10 V steps, which
keeps the R6551AP inside its rated 4.75 to 5.25 V. The owner sets the supply by hand. No level above 5.15 V (owner):
5.25 V would run parts at the edge of their ratings, and the build-up's steps already ran at 5.14 to 5.18 V.

| Order | Step | VCC | Purpose |
|---|---|---|---|
| 1 | 0CFR-515 | 5.15 V | the supply change alone: expect a fail, as on the brick |
| 2 | 0CFR-505 | 5.05 V | |
| 3 | 0CFR-495 | 4.95 V | |
| 4 | 0CFR-485 | 4.85 V | |
| 5 | 0CFR-475 | 4.75 V | |
| 6 | 0CFR-515 | 5.15 V | the return: expect a fail |

- `run 0cfr-<level> A --hw 1C --cart`, then `run 0cfr-<level> B --hw 1C --cart`, then `close 0cfr-<level> …`.
- About 30 minutes a level: about 3 hours in all.

**Parts near their limits.** At 4.75 V the R6551AP is at the bottom of its rated range. The SST39SF040s, the AT28C256,
the CF card and the RTC are rated to 4.5 V (figures from memory, to be checked against the datasheets before the run).
A run whose only failure is damaged output is repeated once (*Decision rules*). If the repeat is also damaged output
only, that level is recorded as **serial-limited**, neither pass nor fail.

**Reading it, fixed now:**
- **Step 1 is clean:** the supply change alone changed the result. Stop and evaluate before going lower.
- **Every level fails:** VCC from 4.6 to 5.18 V doesn't clear the fault on 0CFR.
- **A level is clean:** VCC matters there. A/B/A: back to the last failing level (expect a fail), then the clean level
  again (expect clean). Then the levels below it are run as planned.
- **Step 6 is clean:** the machine changed during the sweep. Stop and evaluate.
- **Unchanged:** the binary rule (pass against fail only; counts recorded, no patterns read), *Each step* and the
  *Decision rules*. The VCC rule's 0.05 V start-to-end check applies at each level. The 0.10 V rule against the base
  doesn't, since the level is the variable.

**The next sitting opens** as *The steps* says: the 1 MB cart verified on the Helper (three reads), then the last step
repeated unchanged on the brick (0CFR, expect a fail), then the sweep.

**A16 step 3, evaluated by the owner (2026-11-25):** 0CFR512 failed in run A (ROMREADS, and one PTR-ROM mismatch),
with the 512 KB cart confirmed in J17 by eye (U2's place empty). So on the smallest machine the 1 MB cart isn't
needed: a cart holding U1's image is enough. On −1L's machine the 512 KB cart was clean in four runs, so the 1 MB
cart's need there stands. **Decided:** carry on with A16 (step 4, the 1 MB cart back; then steps 5 and 6), then A18.

### A18, 2026-11-25: 0CFR with no cart

**Why.** On 0CFR either cart fails. Whether the smallest machine needs a cart at all isn't shown: the only run
without a cart was step −1, on the full machine.

**Decided by the owner, 2026-11-25:** run it this sitting, after A16's step 6.

**Step 0CFRX:** 0CFR with the cart out of J17: the base, the Alliance, the CF adapter and card, and U18. The cart
comes out with the power off; nothing else changes.
- With no cart, `HRDB` stays high and U8 answers `$C000`–`$FFFF`. The BIOS boots to BASIC, and the checker is
  loaded with `LOAD` over XMODEM and started with `RUN`, as at step −1. The oracle is the one without the cart.
- `run 0cfrx A --hw 1C`, then `run 0cfrx B --hw 1C` (no `--cart`), then `close 0cfrx …`. The BIOS reports `$1C`.
- **Fails:** a cart isn't needed on the smallest machine.
- **Clean:** a cart is needed. A/B/A: the 1 MB cart back (= 0CFR), expect a fail.
- **Unchanged:** the binary rule, *Each step*, the *Decision rules* and the VCC rule.

**A16 step 5, evaluated by the owner (2026-11-25):** 0CFRNC failed in run B (one ROMREADS mismatch, page `$E3` read as
`$F3`; one RMW mismatch, `$DB` read back as `$FB`). So on the smallest machine the CF card isn't needed. **Decided:**
carry on as planned: step 6 (the card back), then A18.

### A19, 2026-11-25: the CF card and the RTC on the no-cart machine

**Why.** 0CFRX (the base, the Alliance, the CF adapter and card, and U18; no cart) fails (A18, run A). So no cart is
needed on the smallest machine. Whether the CF card and the RTC are needed on it isn't shown.

**Decided by the owner, 2026-11-25:** check the CF card, then the RTC, on the no-cart machine. These are the last
steps of this sitting. The next sitting starts with the smallest failing machine they leave, and runs A17's VCC sweep
on it.

All steps run without a cart: `run <step> A --hw <hw>`, then `run <step> B --hw <hw>` (no `--cart`), then
`close <step> …`. The BIOS boots to BASIC, and the runner loads the checker through it.

**Step 1, 0CFRXNC:** 0CFRX with the CF card out of its adapter; the adapter stays in J21. `--hw 14`.
- **Fails:** the CF card isn't needed here. Go to step 2a.
- **Clean:** the CF card is needed here. A/B/A: the card back (= 0CFRX), expect a fail. Then step 2b.

**Step 2a, 0X:** from 0CFRXNC, U18 out. That leaves only the base and the Alliance: the original build-up's base, with
no cart. `--hw 10`.
- **Fails:** the base with the Alliance fails on its own. No cart, CF card or RTC is needed.
- **Clean:** the RTC is needed here. A/B/A: U18 back (= 0CFRXNC), expect a fail.

**Step 2b, 0CFX:** from 0CFRX, U18 out. `--hw 18`.
- **Fails:** the RTC isn't needed here.
- **Clean:** the RTC is needed here. A/B/A: U18 back (= 0CFRX), expect a fail.

**If an A/B/A leg is still to run when the sitting ends,** it opens the next sitting, before the sweep.

**A17 then runs on the smallest failing machine these steps leave,** with or without the cart as that machine has it.
Its levels and rules are unchanged.

**Unchanged:** the binary rule, *Each step*, the *Decision rules* and the VCC rule.

### A20, 2026-11-26: A17's VCC sweep on 0CFR, after 0X failed

**Why.** Sitting 3 opened by repeating 0X unchanged (A19 step 2a), and it failed: run A was clean, and run B failed
on section 8's sum. By A19's rule the base with the Alliance fails on its own, so no cart, CF card or RTC is needed,
and 0X is the smallest failing machine. But 0X shows the fault rarely: one failure event in its four runs. A17 reads
each level from two runs, so on 0X most levels would come out clean by chance, whether VCC matters or not. 0CFR
failed in all 8 of its runs (A15, A16), so two clean runs there by chance are very unlikely, and the Alliance is
needed on 0CFR too (0CFRH clean). The earlier results are used here only to judge, before any run, how reliably
each machine shows the fault. The sweep's own results are read as clean or fail, as always.

**Decided by the owner, 2026-11-26:** A17's sweep runs on 0CFR, the machine A17 was first written for. This replaces
A19's last paragraph ("A17 then runs on the smallest failing machine these steps leave").

**Found on 2026-11-26, for the record.** The checker's device sections (10 VIA, 11 RTC, 12 CF, 13 VDP, 14 BANK) run
only when the BIOS reports their part. So every A/B/A that took out the VIA, the RTC, the CF card, the VDP or the
banked RAM also switched that part's section off, and "the part is needed" there can't be told apart from "its
section is needed". Each of those parts has since been shown not to be needed on the small machines: the RTC by
0X's fail today. The Alliance's A/B/As are unaffected, because swapping the RAM switches no section.

**Step 0, the cart:** verified on the Flash Helper before it goes in, as at every cart step: three complete reads
identical to `checker/build/CartReads-1M.crt` (SHA-256 `cb4adfbf…`), kept as `logs/cart-verify/s3-try*.crt`.

**Step 1, 0CFR on the brick (the positive control):** from 0X, with the power off, fit U18, the CF card in its
adapter, and the 1 MB cart in J17. That's three parts at once, but it returns to a machine already closed four times
(A15, A16), so it repeats a step rather than making a new one. `run 0cfr A --hw 1C --cart`, then
`run 0cfr B --hw 1C --cart`, then `close 0cfr …`.
- **Fails:** go on to the sweep.
- **Clean:** stop and evaluate before the bench supply goes in.

**The sweep** is A17's: the supply, the current limit, each level set by the reading at TP1–TP2 within 0.01 V, the
procedure between levels, and the reading rules. These points are changed or added:
- **Step names have no hyphen:** `0cfr515`, `0cfr505`, `0cfr495`, `0cfr485`, `0cfr475`, then `0cfr515` again.
  `bu.mjs` finds a step's runs by the folder name's prefix (`step<name>-`), so A17's `0cfr-515` would also be picked
  up by any later `close 0cfr`.
- **Each level:** `run 0cfr<level> A --hw 1C --cart`, then `run 0cfr<level> B --hw 1C --cart`, then
  `close 0cfr<level> --start V --end V`.
- **The parts' ratings,** which A17 asked to be checked against the datasheets:
  - The DS1511Y (U18) is rated 4.5 to 5.5 V, and its power-fail trip is 4.20 to 4.50 V (datasheet p. 2). At 4.75 V
    it stays above the trip. If it ever tripped, its `/RST` on `RESB` would reset the machine, and the runner reports
    a reset as a reset, not as the fault.
  - The rest, checked on 2026-11-26 against the manufacturers' datasheets (sources and extracted text in
    `logs/reviews/ratings-2026-11-26/`): no part is outside its rated range at any level.
    - Rated for 5 V ±5% only (4.75 to 5.25 V), so at 4.75 V exactly at their minimum: the W65C02S (U1, whose timing
      table is given only at 5 V ±5%), the R6551AP (U4) and the 16 MHz can (X1). Any drop between TP1–TP2 and their
      pins puts them just below it. At 4.85 V they keep 0.10 V.
    - Rated 4.5 to 5.5 V: the AT28C256 (U8), the MAX238 (U10), the cart's SST39SF040s, the DS1511Y and the CF card.
    - Rated 2.7 to 5.5 V: the AS6C62256 (U7). Rated 2 to 6 V: every 74HC part (the glue, the RAM Patch's 74HC00 and
      74HC02, the cart's logic).
- **A clean level whose A/B/A holds:** whether to check that level on 0X, and with how many runs, is decided by the
  owner then.

**Unchanged:** A17's levels and reading rules, the binary rule, *Each step*, the *Decision rules*, and the VCC rule
(its 0.05 V check from start to end applies at each level; the 0.10 V check against the base doesn't).

**The supply's connection (owner, 2026-11-26, before the first level):** the bench supply (Wanptek TPS305) feeds J19,
the 2-pin VCC/GND header, through short leads clipped directly on, because there's no way to feed the barrel jack
(J16). That differs from A17's "in place of the brick at the same input": J19 is on `VCC` after the power switch
(SW68), so the switch is bypassed, and the brick stays unplugged. Levels are still set by the 23-163 at TP1–TP2. With
the ACE running, 5.37 V on the supply's display gives 5.15 V at TP1–TP2. The supply's display reads about 0.08 V
above the 23-163 at its own jacks (5.23 V against 5.15 V, no load), and the rest is lost in the leads and the clips.
Each level's close note records TP1–TP2, the supply's display and the draw.

**The reset-to-start time (owner, 2026-11-26, from `0cfr515` run B on):** every run now starts the same time after a
J18 reset. After the VCC reading (none before run B), Claude starts the runner, which waits for the loader. The owner
presses J18 only when told ("press J18 now") or when the voice asks. Claude says it only after the runner has waited
10 s with nothing from the ACE, so a reset never lands during the upload; if the loader is already waiting, the
runner takes it at once and no press is needed. After a press the loader NAKs within seconds, and the checker starts. Until now that wait ran from seconds to minutes (the VCC reading, the messages), with the loader
looping at `XMODEM RX READY` the whole time. Whether the wait affects the fault isn't shown; this takes it out of the
procedure rather than testing it. `0cfr515` run A started under the old way. The machine's time since power-on still
differs between run A and run B, as at every step.

**Run A's reset, from `0cfr495` on (owner, 2026-11-26):** with U18 in, powering on resets the machine by itself. The
DS1511Y's `/RST` (pin 4) is on `RESB`, and its power-on reset holds it low until VCC is above the trip point and for
35–200 ms after (datasheet pp. 6 and 12). So the supply's output coming on is a reset, and `0cfr505` run A's wait
ran from output-on through the trim and the messages. From `0cfr495` on, run A starts like run B, seconds after its
reset:
1. Output on; trim to the level; read TP1–TP2, the supply's display and the draw.
2. Output off, and tell Claude the readings.
3. Claude starts the runner and, once it's waiting, says "output on now".
4. U18 resets the CPU as the power comes up, the loader NAKs, and the checker starts.

The supply keeps its setting across the off and on, so the level stays trimmed. Run B is unchanged: J18 when told.

### A21, 2026-11-26: a clean run means only that the fault didn't show in that run

**Ruled by the owner, 2026-11-26.** A clean run proves only that the fault didn't show during that run. It isn't proof
that the fault has gone from that machine. A failing run proves the fault can happen on that machine.

**Why.** Machines whose steps came out clean have failed when run again:
- L2: clean in both runs at A6 (2026-11-24), then one mismatch in a run at A7 and again at A9.
- 0CFLR: fail, clean, fail, with nothing changed (A13, A14).
- 0CFRNC: run A clean, run B failed (A16 step 5).
- 0X: clean in both runs on 2026-11-25, then failed on its repeat on 2026-11-26.

No machine with the Alliance in U7 at 2 MHz that was run often enough has stayed clean. The record fits a fault that is
present on every such machine, with the other parts changing how often it shows.

**How results are read from now on:**
- **A failing step:** the fault can happen on that machine. A part found "not needed" by a fail stays not needed. The
  base with the Alliance fails on its own (0X), so no other part is needed for the fault to happen.
- **A clean step:** "not seen in its runs", and no more. The earlier "needed" findings each rest on a clean leg of two
  runs, so for the cart, the latches, the RTC and the CF card they read as "the fault shows more often with it".
- **The Alliance:** the Hitachi in U7 has been clean in 6 runs of 6 (−1H four times, 0CFRH twice), on machines where
  the Alliance failed every run. That is the strongest clean in the record, and it still means only "not seen in 6
  runs".
- **Not shown at all:** anything at 1 MHz. Every build-up run has been at 2 MHz.
- **Unchanged:** the binary rule (each run is read as clean or fail; counts aren't compared across a change). A9's
  "every clean is only 'not seen in two runs'" is now the general rule.
- **The sweep (A17, A20):** a clean level means "not seen in two runs at that level", and it counts only after its
  A/B/A, as A17 says. That is why the sweep runs on 0CFR, which failed all 10 of its runs on the brick.

### A22, 2026-11-26: the same start for every run, before 4.95 V is read

**Why.** `0cfr495` run A was clean: the first clean run on 0CFR, after 10 failing runs of 10 on the brick and 5 of 5 on
the bench supply. It was also the first run started by A20's power-on rule, with the checker loading seconds after the
power came up. So its clean result can't yet be told apart from its start. The owner raised this on 2026-11-26,
during `0cfr495` run B.

**What the record already shows:** a start seconds after a reset doesn't prevent the fault. `0cfr515` run B, started
by J18 when told, failed, and so did both of 0CFR512's runs on 2026-11-26, each started after a J18 reset. The
power-on start has been used once.

**Decided by the owner, 2026-11-26:** for the rest of the sweep, including any A/B/A that A17 calls for, every run
starts the same way:
- run A by A20's power-on rule: output off, the runner waiting, then "output on now";
- run B the same way, from the next run B on (owner, 2026-11-26): when run A ends, output off; Claude starts the
  runner and, once it's waiting, says "output on now". `0cfr495` run B, already going, started by J18 when told.
- So every run from here starts seconds after a power-on reset, with the loader never already waiting. The supply
  keeps its setting across the off and on; VCC is read before run A and after run B, as before.

**Readings, fixed now:**
- **If `0cfr495` closes clean,** A17's A/B/A follows, with these starts:
  - `0cfr505` again (5.05 V). **Fails:** the start method doesn't explain 4.95 V's clean result; the A/B/A goes on
    with `0cfr495` again, expecting clean. **Clean:** the start method, or something else that has changed since
    `0cfr505` first closed, is suspect. Stop and evaluate before going lower.
- **If `0cfr495` fails** (run B), the sweep goes on to 4.85 V as planned, with the same starts.

**The analysis:** an agent tabulates every run in the record by how it started, against clean or fail, read-only, from
STEPS.md, the logs and the session transcripts (`logs/reviews/starts-2026-11-26/`). Under A21 it can only show whether
the record holds counterexamples. Any new claim gets its own test, fixed before that test runs.

**`0cfr495` again, 2026-11-27 (UTC).** Run A, started by power-on at 01:46, had 3 mismatches by pass 768. A22 fixed
no reading for a failing repeat. Ruled by the owner during run A: by A21, the first `0cfr495` result reads as "not
seen in that run", and the sweep goes on as A22's second branch says. Run B runs by power-on, the step closes, then
`0cfr485`, with the same starts.

### A23, 2026-11-27: a positive control after the clean return

**Why.** A17's return, `0cfr515` at 5.15 V, closed clean in both runs. A17's reading, fixed before the sweep, is
"Step 6 is clean: the machine changed during the sweep. Stop and evaluate." By A21, though, two clean runs can't tell
"the machine changed" from "the fault didn't show in these runs": 4.95 V's first visit closed clean in both runs, then
failed on its repeat. One thing is known to differ from the first visit to 5.15 V: every run now starts by power-on
(A22). Claude asked for the clips on J19 to be pressed home before the levels from 4.85 V on, but the owner states
(2026-11-27, during A23's run A) that through the whole sweep nothing was moved or changed: not the machine, not the
supply's leads, nothing on the desk. Only the meter touched TP1–TP2, and there was no re-trimming during a run.
Power-on starts have failed at 5.05 V
(`0cfr505` again) and at 4.85 V (both visits).

**Decided by the owner, 2026-11-27:** a positive control at the level that has failed in every run so far. Run both
runs of `0cfr505` again at 5.05 V at TP1–TP2, each started by power-on as A22 says, with the cart and parts unchanged
(0CFR, `--hw 1C --cart`).

**Readings, fixed now:**
- **It fails (either run):** the machine still fails. The return's clean pair reads as "not seen in those runs", and
  the sweep's results stand, with that said beside 5.15 V. The sweep is closed.
- **It's clean (both runs):** the machine has changed during the sweep. Stop: no further runs until the owner has
  evaluated what changed, and any test of that is fixed before it runs.

**Unchanged:** A17's levels and reading rules, A21, A22's starts, the binary rule, *Each step*, the *Decision rules*
and the VCC rule (0.05 V from start to end).

**A note fixed before A23's run A printed its records (05:13 UTC, 2026-11-27).** Not a reading of A23, and not
a finding: an observation for a test of its own. On 0CFR the ROMREADS misses have landed on the same page at each
level, visit after visit: 5.15 V `$DB` (both runs, as on the brick at about 5.15 V), 5.05 V `$CF` and `$D7` (four
runs), 4.95 V `$EB`, 4.85 V `$FD` (three runs, two visits). Prediction, written before run A's records exist: run
A's ROMREADS misses land on `$CF` and/or `$D7`. If they land elsewhere, the observation fails here.

**The prediction's result (05:22 UTC).** Run A failed with 5 ROMREADS misses: 3 on `$D7` and 2 on `$EB`. `$EB` isn't
one of the predicted pages, so the observation fails here: at 5.05 V the misses also landed on 4.95 V's page. The
page-by-level observation is dropped.

**A23's result (05:45 UTC).** `0cfr505` failed in both runs: run A ROMREADS 5, run B ROMREADS 119 and RMW 1. By the
readings above, the machine still fails, the return's clean pair reads as "not seen in those runs", and the sweep is
closed.

### A24, 2026-11-27: the build-up closes

**Decided by the owner, 2026-11-27 (05:45 UTC):** the sweep and the build-up close. The power-cycle test (*Decisions
for the owner*, item 4) is dropped: since A22 every run has started from a power-on, and 0CFR has failed after
power-on starts at 5.05 V and 4.85 V.

**The sweep (A17, A20, A22, A23),** on 0CFR from the bench supply at J19, two runs a visit, levels set at TP1–TP2:

| Level | Visits, in order | Note |
|---|---|---|
| 5.15 V | fail, fail; then clean, clean (the return) | – |
| 5.05 V | fail, fail; fail, fail; fail, fail (A23's control) | – |
| 4.95 V | clean, clean; then fail, clean | – |
| 4.85 V | fail, clean; then fail, fail | – |
| 4.75 V | clean, clean; then clean, clean | 4.71–4.74 V during the runs: U1, U4 and X1 just under their rating |

Every level from 4.85 to 5.15 V failed. 4.75 V wasn't seen to fail in four runs, which by A21 shows nothing either
way. Runs at the same level, with the same start and nothing moved (owner), split between clean and fail. One row a
run, with pages and sections: `logs/reviews/sweep-2026-11-26/sweep.csv` (from `sweep.py`).

**The questions (*The questions, in order*):**
1. **The positive control:** answered, yes. The full machine with the cart (`−1C`) failed in every run.
2. **Does the stripped ACE fail at 2 MHz?** Answered, yes. 0X, the base with the Alliance and nothing else, failed on
   its repeat (2026-11-26, run B: section 8's sum). By A21 a fail shows it can happen; 0X was clean in three runs of
   four.
3. **Which core part decides it: the RAM chip, U14 or the CPU?** Open. The Hitachi's clean runs were on fuller
   machines (`−1H`, 0CFRH), never on the base; U14 and the CPU were never swapped. Handed on, to RAMSOAK.md and to
   the review of the whole record that follows this close.
4. **Which part, added back, makes it fail?** Doesn't apply: the stripped ACE fails.
5. **Catch a failure on the scope:** still a later procedure.

**What stays:** the checker stays frozen (BU2, `checker/build/FROZEN.json`), and `bu.mjs`, the logs and STEPS.md stay
as they are, so the record can be read and the checker reused. Nothing here changes after this amendment.
