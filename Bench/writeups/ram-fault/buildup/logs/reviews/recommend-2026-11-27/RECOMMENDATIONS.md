> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.
# The ACE read fault: the next tests, recommended (2026-11-27)

A recommendation for the owner, written after the build-up closed (BUILDUP.md A24) and after the whole-record review
(`../whole-2026-11-27/REPORT.md`). It changes nothing: no plan file, no frozen file, no hardware. If the owner approves
any of it, it goes into a new plan file, because BUILDUP.md is closed.

**Tags.** **[record: file]** means checked in that file for this recommendation. **[inference]** means reasoned from
the record. **[unverified]** means not checked. A tag at the end of a bullet covers every sentence in the bullet.

**The owner's rules apply to every test below:** A/B/A elimination; each run read as clean or fail; a clean run means
only that the fault didn't show in that run (A21); no time-of-day, warmth, power-cycle or handling theories; every
reading fixed before its run; emulators follow the hardware.

## 1. Where we stand

1. The fault is a hardware read error: a byte read from the Alliance AS6C62256 (lot 2303) in U7 comes back with a 0
   read as 1, nearly always D5 or D4. [record: `bu2_records.csv`; BUILDUP.md A1–A24]
2. In every ROMREADS miss and in all 11 RAM read-back misses, the CPU read `$00` in the cycle just before the failing
   read. In ROMREADS that is the pointer's low byte; in the read-backs it is the pointer's high byte at `$F9`. The one
   STACK miss and the one PTR-ROM miss had other bytes before them. [record: `bu2_records.csv`; `checker.asm` lines
   357–366 and 683–736; REPORT.md §3.1]
3. No other part is needed: 0X, the base with the Alliance and nothing else, failed once in four runs (a STACK sum).
   [record: STEPS.md, 0x closed 2026-11-26 14:20]
4. 0CFR (the base, the CF adapter and card, U18 and the 1 MB cart) fails reliably: 10 of 10 runs on the brick.
   [record: STEPS.md]
5. The fault follows U7. The Hitachi was clean in 6 of 6 runs on machines where the Alliance failed every run, but
   those machines were −1C's and 0CFR, never the base. [record: BUILDUP.md A21]
6. No VCC from 4.85 to 5.15 V stops it. 4.75 V was clean in 4 runs, which by A21 shows nothing. [record: sweep
   `ANALYSIS.md`]
7. With the old tools, a 74HCT00 in U14 failed at 2 MHz, the one-wire fix failed `romreads` at 2 MHz, and the fault
   happened at 1 MHz on the full ACE and on the COB, each with a CF card and the 1 MB cart. [record: SCOPE.md results
   6, 8 and 11; `archive/p11/CART-READS-2026-11-21.md`; `archive/archive_runs.csv`]
8. **Open:** question 3 (the RAM chip, U14 or the CPU, on the base). No U14, CPU or `/OE`-wire change has run under the
   frozen checker, and nothing has run under it at 1 MHz. Nothing at all has tested the base at 1 MHz. [record:
   REPORT.md §5, checked against `bu2_runs.csv` and `archive_runs.csv`]
9. **The record can't answer** what pushes the line to 1, because no failing cycle has been seen on a scope. It can't
   say whether clean ROMREADS runs were blind to a weak value outside `$C0`–`$FF` (REPORT.md F1), or why the rate swings
   up to 27 times inside untouched runs (F5), because nothing physical was logged during a run. [record: REPORT.md §5]

## 2. The order at a glance

| # | Test | What it answers | Machine | Program | Built first | Bench time |
|---|---|---|---|---|---|---|
| 1 | Swaps under the frozen checker | Question 3 for U14 and the CPU; two cure claims; 1 MHz on a small machine; one chip or the part | 0CFR, brick | BU2, unchanged | Nothing. Order a CPU and an Alliance | About 4.5 h, then 2.5 h when the parts come |
| 2 | RAMSOAK 2's positive control and Hitachi A/B/A | Whether the new program finds the fault; T1–T4's data | 0CFR, brick | RAMSOAK 2 | The program, its host, the emulator proof, a review, a freeze. No ROM burn | About 3 h |
| 3 | A failing cycle on the scope | What the failing bit does at the RAM's pin and the CPU's pin | 0CFR, brick | RAMSOAK 2's scope mode | Built with test 2 | 2–3 h |
| 4 | The base machine | Question 3 on the base; 1 MHz on the base | 0X, brick | RAMSOAK 2's survey | Built with test 2 | 30–60 h, mostly unattended |
| 5 | Cure candidates | Whether a cure works | 0CFR, then 0X, then −1C | BU2, then RAMSOAK 2 | Depends on test 3 | Per candidate |

Where the review's tests went [inference]:
- **T1** is folded into RAMSOAK 2's per-value counts (test 2 and every run after it).
- **T2** is redesigned (§12, item 3) and built into RAMSOAK 2.
- **T3** is built into RAMSOAK 2.
- **T4** is read from T1's data at no cost.
- **T5**'s `RB` arm rides along in test 3. Its VCC arm isn't run now (§11).

## 3. Test 1: swaps on 0CFR under the frozen checker

**The question.** Does the fault still happen on 0CFR with each of these changes made on its own?
- a 74HCT00 in U14;
- Rev 1.1's RAM `/OE` circuit (U7 pin 22 from U14 pin 6) with the 74HCT00;
- J1 at 1 MHz;
- a second W65C02S;
- a second AS6C62256.

**Why it comes first.**
- It needs no build, and it runs on the machine as it stands. [record: the brief; STEPS.md]
- 0CFR is the only machine where a clean leg can be read, because it failed in 10 of 10 runs on the brick. That is
  A20's reasoning for running the sweep there. [record: BUILDUP.md A20; STEPS.md]
- A fail settles a part at once: the fault happens without it. [record: BUILDUP.md A21]
- Two legs test cures that are already drawn into boards or written into BOM text, and neither has been run under the
  frozen checker:
  - the 74HCT00 (PLAN.md P11, "facts still in use": "A 74HCT00 there … cures it");
  - the `/OE` wire (the KIM's BOM.md: "it read clean from 4.5 to 5.24 V at the board, at 1 MHz and 2 MHz").
  
  [record: PLAN.md lines 438–439; 6502-KIM `BOM.md` line 65]

**The setup.**
- **The machine:** 0CFR as it stands. The base, the 2303 in U7, the `54AG5VM G4` in U14, J1 at 2 MHz, the CF adapter
  and card, U18, the 1 MB cart in J17, SW69 all closed, and the FTDI cable in. [record: STEPS.md; the brief]
- **The cart:** verified on the Flash Helper at the sitting's start, by three reads that match the pinned image, as
  at every cart sitting. [record: BUILDUP.md A20 step 0]
- **The supply:** the ACE's brick, with the bench supply's leads off J19.
  - The brick is *Fixed for every step*'s supply, and 0CFR failed in all 10 of its runs on it.
  - The bench supply at 5.05 V failed in 6 of 6 runs and would also do, but the 5.15 V return on it was clean twice.
  - Whichever is chosen, use it for all of tests 1–4.
  
  [record: BUILDUP.md *Fixed for every step*; STEPS.md]
- **The starts:** every run starts by A22's power-on rule. SW68 is off, the runner waits, the owner switches SW68 on
  when told, and U18's power-on reset starts the CPU. [record: BUILDUP.md A20, A22]
- **The program:** BU2, run by `bu.mjs` unchanged:
  - `node bu.mjs run <step> A --hw 1C --cart`, then the same with `B`;
  - then `node bu.mjs close <step> --start V --end V`;
  - the step names have no hyphen, so `close 0cfr` can't pick them up (A20's note).
  
  [record: BUILDUP.md A1, A20]
- **The close notes:** J1's setting and the chips in U1, U7 and U14 are written by hand in each close note, because
  these step names are new to `bu.mjs`. [inference]

**The run plan.** Two runs a leg, seeds A then B. Each leg is one change from the leg before, made with the power off.

| Leg | Step | Change from the leg before | What the record leads one to expect |
|---|---|---|---|
| 0 | `0cfr` | The brick in place of the bench supply | Fail |
| 1 | `0cfrhct` | U14: the 74HCT00 `18ANHYM G4` | Fail (SCOPE result 6; CART-READS 11-21, at 1 MHz) |
| 2 | `0cfrw11` | U7 pin 22 out of its socket, wired to U14 pin 6: Rev 1.1's circuit, with the 74HCT00 | Fail (SCOPE result 11: 28 and 15) |
| 3 | `0cfrhct` | Pin 22 back in its socket. Run only if leg 2 is clean | – |
| 4 | `0cfr` | U14: the `54AG5VM G4` back | Fail |
| 5 | `0cfr1m` | J1 to 1 MHz | Not shown under BU2 |
| 6 | `0cfr` | J1 back to 2 MHz | Fail |
| 7 | `0cfrcpu` | U1: a second W65C02S | Not shown |
| 8 | `0cfr` | The first CPU back | Fail |
| 9 | `0cfrnew` | U7: a second AS6C62256 | Not shown |
| 10 | `0cfr` | The 2303 back | Fail |

- **At 1 MHz** a run takes about 26 minutes: 2,048 passes of about 751,000 cycles each. That is inside `bu.mjs`'s
  45-minute deadline. [inference from `checker/DESIGN.md` *Run length*; record: `bu.mjs` line 984]
- **The second CPU and the second Alliance:**
  - Best is one new part of each: a W65C02S6TPG-14 (Mouser 955-W65C02S6TPG-14), and an AS6C62256-55PCN (Mouser
    913-AS6C62256-55PCN or Digi-Key 1450-1033-ND). These are the BOM's own part numbers. [record: 6502-ACE and
    6502-KIM `BOM.md`]
  - A new Alliance is the chip a builder would get today.
  - The KIM's CPU and its Alliance (lot 2039) could be borrowed instead, if they sit in sockets. [unverified]
- **The 1 MHz leg** keeps the `54AG5VM G4`, so it is one change from leg 4. [inference]

**The readings, fixed now.**
- **Leg 0 fails:** go on.
- **Leg 0 is clean:** repeat it once. If the repeat fails, go on. If it is clean again, stop: 0CFR has changed and no
  leg can be read. Check the cart on the Helper, U7 pin 22 and VCC, and evaluate. [inference, as A23]
- **A change leg fails (either run):** that change doesn't stop the fault on 0CFR.
  - Leg 1: the 74HCT00 is not a cure under the frozen checker. PLAN.md P11's line, and Rev 1.1's 74HCT00 as "a second
    safety measure", are the owner's to rule on.
  - Leg 2: Rev 1.1's `/OE` circuit, built as the Rev 1.0 build notes build it, with a wire, doesn't stop the fault. The
    four Rev 1.1s' K48 wire, the KIM Board 1.1 order and the BOM text on the fix are the owner's to rule on. The cure
    then has to come from the cause (tests 3 and 5).
  - Leg 5: the fault happens at the family's standard clock on 0CFR under the frozen checker, as the archive said with
    the old tools. §9 says what that changes.
  - Leg 7: the CPU isn't needed; the fault happens with another W65C02S.
  - Leg 9: it isn't one chip. A second AS6C62256 fails in this ACE, which points the BOM decision at the part, not at a
    lot.
  
  [inference; record of the claims: PLAN.md, 6502-KIM `BOM.md`, SCOPE.md *Evaluation*]
- **A change leg is clean (both runs):** by A21 this means only "not seen in two runs". The leg after it, the change
  undone, must fail, and the change made again must be clean. [inference, as A2 and A16]
  - **If that A/B/A holds,** the change is a candidate:
    - a cure candidate, for legs 1 and 2;
    - "not seen at 1 MHz in four runs", for leg 5;
    - a part that takes part in the fault, for legs 7 and 9.
    
    Each candidate gets a leg in test 4's base chain. Legs 7 and 9 also point test 3 at reading R3 or R1.
  - **If the leg with the change undone is clean,** stop: the machine has changed.
- **Leg 5 clean, then leg 6 failing:** run leg 5 once more, two runs, before test 4. 0CFR at 1 MHz with the cart is the
  configuration the archive says fails, so a second pair is cheap and worth having. [inference]

**The cost.**
- Legs 0–6 take about 4.5 hours: about 35 minutes a leg at 2 MHz and 60 minutes at 1 MHz. Legs 7–10 take about
  2.5 hours once the parts are in. [inference]
- The parts cost a few dollars and a few days' delivery. [unverified]

**The risks.**
- **U7 pin 22** comes out of its socket for leg 2, its third bend.
  - Inspect it at every move, as the standing rule says, and stop if it cracks. [record: BUILDUP.md *Fixed for every
    step*]
  - The way to spare the pin is a spare 28-pin socket under U7 with its pin 22 bent out. That changes all 28 pins,
    though, so legs 0 and 1 would have to be run again on the extra socket first. [inference]
- **Leg 2's wire is a wire, not Rev 1.1's track.**
  - SCOPE results 7–9 showed the loose jumper on `/OE` is sensitive to what hangs on it: 1 failure with a probe on it,
    28 without. [record: SCOPE.md]
  - So a clean leg 2 says nothing about a track, and a fail with the wire is strictly a fail of the wire fix. That is
    still the fix Rev 1.0 builders are told to fit. [record: 6502-KIM `BOM.md` line 61]
- **Nothing else.** Every swap is in a socket. [record: 6502-ACE `BOM.md` lines 169 and 171]

## 4. Test 2: RAMSOAK 2 on 0CFR, its positive control and its Hitachi A/B/A

**The questions.**
- Does the new program find the fault where BU2 does?
- Is the Hitachi clean under it?
- What do its arms show: T1–T4?

**Why here.**
- A new program's first bench run has to find the fault on a machine that fails reliably. That is the build-up's
  question 1, applied to the new program. [record: BUILDUP.md *The questions, in order*]
- 0CFR is that machine, and it is on the bench after test 1. [record: STEPS.md]
- The review asks for a Hitachi leg with each new program. [record: REPORT.md §6]

**Built first:** RAMSOAK 2, as §8 describes it.
- its host;
- its emulator proof with injected faults;
- a fresh agent's review against its specification alone, as BU2 had;
- a freeze by SHA-256.

No ROM burn. [inference; the review step is record: BUILDUP.md *Before it's frozen*]

**The setup.**
- 0CFR as test 1 leaves it: as built, the `54AG5VM G4`, 2 MHz, the 2303.
- The brick, and A22's starts.
- RAMSOAK 2's survey, loaded through the cart's loader as BU2 is.
- A new sitting opens with BU2's `0cfr` pair, expecting a fail, as *The steps* asks of every sitting. [record:
  BUILDUP.md *The steps*]

**The run plan.** The run length is fixed in passes, at about 30 minutes at 2 MHz, once the emulator has measured a
pass.
1. Two runs with the Alliance.
2. Two runs with the Hitachi in U7.
3. Two runs with the Alliance back.

[inference]

**The readings, fixed now.**
- **An Alliance run fails:** the program finds the fault. Go on.
- **Both Alliance runs are clean:** run BU2's pair at once.
  - If BU2 fails, the program is blind here. Stop and rework it before anything else uses it.
  - If BU2 is clean too, the machine has changed. Stop.
- **The Hitachi is clean in both runs:** its arms saw no Hitachi misread, for any of the 256 values, in an hour in which
  the Alliance failed. That answers F1's worry that the Hitachi's clean runs were blind. [inference]
- **The Hitachi fails:** the record's "the fault follows U7" holds only for the shapes BU2 tested. Stop, and evaluate
  before test 4, because the Hitachi can't then be test 4's clean control.
- **The Alliance fails again:** the A/B/A holds.
- **The Alliance is clean again:** stop, as in A9 and A14.
- **T1, T2, T3 and T4** are read from these runs and from every later run, as follows.
  - **They compare counts between arms interleaved in the same run.** That isn't a comparison across a change, but it
    is a count comparison. The owner rules before test 2 whether it is allowed. If not, they are recorded as
    observations only, and nothing else in this plan rests on them.
  - **T1:** does one value lead the per-value counts in at least 5 of 6 consecutive blocks?
    - If it does, test 3's loop uses that value.
    - If any block's leader is a value ROMREADS can't show, every clean leg is read from the all-value arms from then
      on. That covers BU2's clean legs, the Hitachi's and 4.75 V's.
  - **T2:** the four arms of §12, item 3.
    - If the `$00`-before arms miss at least 5 times as often as their twins with another byte before (the target page
      the same), the byte before decides it.
    - If the zero-page arms miss at least 5 times as often as the page-`$01` and `$6000`–`$7FFF` arms (the byte before
      the same), the address decides it.
    - Either answer tells test 5 what a cure must change.
  - **T3:** does the `$F8`/`$F9` copy of ROMREADS miss at least 10 times as often as the `$3B`/`$3C` copy?
    - If it does, test 3's loop uses the worse cell.
    - If they are within 3 times of each other, and the run-start arm's sums go wrong only at the starts (at least 3
      against 0), the start is the variable, not the cell.
  - **T4:** the review's limits on the bit order. Recorded; on its own it leads nowhere.
  
  [inference]

**The cost.**
- The build: one to two days of agent work, plus the owner's ruling on the specification and on the count comparisons.
  [inference]
- The bench: about 3 hours.

**The risks.**
- RAMSOAK 2's traffic isn't BU2's, so a clean result can't be read alone. That is why BU2's pair is the check.
  [inference]
- The host is new. It needs BU2's line checksums and its rule for damaged output. [record: `checker/DESIGN.md` *What it
  prints*]

## 5. Test 3: a failing cycle on the scope

**The question.** On a failing read, what does the failing bit do around PHI2's fall at the CPU's own pin, against a
good read of the same instruction? This is D5 for a `$DB` pointer, D4 for `$EB`. It is looked at in two places: at the
RAM's pin and at the CPU's pin.

**Why here.**
- It is the only test that can show the mechanism, which is the build-up's question 5. [record: BUILDUP.md *The
  questions*]
- It needs a trigger, and only a new program can give one.
  - BU2 keeps its records in RAM and prints them after the passes. [record: `checker.asm` `Record`; `checker/DESIGN.md`
    *What it prints*]
  - An address-pattern trigger on BU2 would also fire on its other sections' reads. [inference]
- 0CFR misses most often, and test 2 will just have shown that RAMSOAK 2 finds the fault there. [record: STEPS.md]

**The setup.**
- **The machine:** 0CFR, the 2303, the `54AG5VM G4`, 2 MHz, the brick.
- **The scope:** the Rigol over SCPI, driven as in `scope/SCOPE.md`.
- **RAMSOAK 2's scope mode:** one loop, one shape, one value.
  - The ROMREADS shape on the page that led test 2's last run. Or, if T2 points there, the zero-page read-back on its
    leading value.
  - On a miss, the program writes to an IO select whose part is out: the VIA's IO6, at `$9400`, with U2 out. It writes
    a fixed number of cycles after the failing read.
  - On every 65,536th good read, it writes to a second empty select at the same offset: the SID's IO7, with U9 out.
  - U19's selects aren't qualified by PHI2, so each write gives one clean low pulse at the empty socket's select pin.
  
  [record: GATESIM.md, *Left out*: U19's selects aren't qualified by PHI2. Inference: IO6 at `$9400` and IO7 at
  `$9800`, from IO5 at `$9000` and IO8 at `$9C00`; the socket pins are to be taken from the netlist]
- **Series 1:** four channels at 250 MS/s.
  - CH1: PHI2 at U1 pin 37, the CPU's own pin, never probed before.
  - CH2: the failing bit at U1. D5 is pin 28.
  - CH3: the same bit at U7. D5 is pin 17.
  - CH4: the strobe. It triggers on its falling edge, and the fixed offset puts the failing read's PHI2 fall on screen.
  
  [record: SCOPE.md *Signals* and *Equipment*; inference: the offset]
- **Series 2, only if series 1 points at the edge:** CH3 moves to U7's `/OE` (pin 22, `RB`) for a RAM-to-RAM loop, or
  to U7's `/CE` (pin 20, A15) for the ROMREADS loop. [record: GATESIM.md, *The machine modelled*]

**The run plan.**
1. **Probes off,** 10 minutes of scope mode. The host counts the miss strobes, and at least 1 is expected. This is the
   positive control for the scope mode.
2. **Series 1's probes on,** 10 minutes or longer. Capture at least 20 failing reads and 20 reference reads, saving
   every raw trace and every scope setting, as `rbcap.py` does. [record: SCOPE.md result 13]
3. **If step 2 had no miss:** probes off again for 10 minutes, expecting at least 1. Then put the probes on one at a
   time. This is the probes' own A/B/A.
4. **Series 2,** if called for. Each reference capture's PHI2-to-`RB` delay is logged with its time. That is T5's `RB`
   arm, at no extra cost.

[inference]

**The readings, fixed now.** Failing reads are compared with reference reads under the same probes. That is the A/B
comparison the long ground leads allow. A steady level, measured well clear of the ringing, is trusted too. [record:
SCOPE.md *Equipment*; the brief]
- **R1. The RAM drives a 1.** On failing reads, the bit is high at U7's pin while U7 is driving: through the 200 ns or
  so before PHI2 falls, with `/OE` and `/CE` low. It is high at the CPU's pin too, where on reference reads it is low.
  - The wrong value comes out of the RAM chip.
  - Neither U14's timing nor the `/OE` wire can change what the chip drives during its own read. [inference]
  - Next: test 5 with a different RAM part, and leg 9 of test 1 read in that light.
- **R2. The line rises after the RAM lets go.** The bit is low while U7 drives, on failing reads as on good ones. It
  rises only after U7 lets go (`/OE` or `/CE` rising), and crosses the CPU's threshold before the CPU's hold ends.
  - Something pushes the line after the release.
  - Next: series 2, to find which edge. Then each candidate for what pushes the line gets its own A/B: the neighbouring
    lines, or the RAM's ground pin.
  - A cure would have to keep the line driven or held through the hold. [inference]
- **R3. The two pins disagree.** At PHI2's fall the bit at U7's pin differs from the bit at U1's pin. The cause lies
  between them, or at the CPU's input.
  - Next: leg 7's CPU result, and then probes along the trace.
- **R4. No difference.** At 4 ns, failing reads look like reference reads at these points. The cause isn't visible
  here at this resolution.
  - Next: two channels at 500 MS/s, the strobe and the bit at U1, using the scope's timebase from the strobe as the
    time reference. [inference]
- **R5. The probes stop it.** Misses come with the probes off and not with them on, as on `/OE` in SCOPE results 7–9.
  - Next: find which probe does it, by an A/B/A on each. That node's loading becomes the next test.

**The cost.** The program comes from test 2's build. The bench takes 2–3 hours. The analysis scripts are adapted from
SCOPE's tools. [inference]

**The risks.**
- **The long ground leads:** edges and A/B comparisons only. [record: the brief; SCOPE.md]
- **The probes' load:** about 15 pF on the bit may suppress the fault. That is reading R5, so it is a result, not a
  lost sitting. [inference]
- **The trigger offset:** it rests on the emulator counting the W65C02S's cycles. The reference captures check which
  cycle is which on the board. [inference; RAMSOAK `NOTES.md` item 37 makes the same caveat]
- **The probe points:** the owner clips onto socketed pins U1.28, U1.37 and U7.17. [unverified for these pins;
  SCOPE.md clipped U14 pin 10 and U2 pin 25 in their sockets, so it is likely possible]

## 6. Test 4: the base machine under RAMSOAK 2

**The questions.**
- Does the base fail reliably under RAMSOAK 2 at 2 MHz?
- Does it fail at 1 MHz?
- Does it follow U7? That is question 3, for the RAM chip.

**Why here.**
- Question 3 on the base, and 1 MHz on the base, can be read only on a base that fails reliably. Under BU2 the base
  failed one run in four, so a clean leg there would say nothing. That is A20's reason for moving the sweep. [record:
  BUILDUP.md A20]
- Test 1 settles U14 and the CPU on 0CFR first, so they join this chain only if one of them came out clean.
  [inference]

**The setup.**
- **The machine:** 0X exactly as on 2026-11-26. The base, the 2303, the `54AG5VM G4`, the CF adapter empty in J21, no
  cart, no U18, the FTDI cable in, and the brick. [record: STEPS.md, *Where the second sitting stopped*]
- **The starts:** power on, then J18, because nothing else resets the CPU with U18 out. [record: BUILDUP.md *Fixed for
  every step*; RAMSOAK.md]
- **The program:** RAMSOAK 2's survey, loaded through BASIC as BU2 was on 0X.
- **The length** of every soak is fixed in passes before it starts.

**The run plan: one chain.** Each change is made with the power off.

| Soak | U7 | J1 | Length | Expected |
|---|---|---|---|---|
| C1, C2, C3 | Alliance | 2 MHz | To the first miss, at most 8 h | Fail |
| F1 | Alliance | 1 MHz | L's passes, which is twice L's time | ? |
| P1 | Alliance | 2 MHz | To the first miss, at most L | Fail |
| H1 | Hitachi | 2 MHz | L, in full | Clean |
| P2 | Alliance | 2 MHz | To the first miss, at most L | Fail |

- **L** is fixed after C3, before F1: the longer of 8 hours and four times the longest of C1–C3's times to first miss,
  with a cap of 24 hours. F5 warns that the time to first miss says little about a clean run's chance, so L is made
  generous. [inference; record: REPORT.md F5]
- **F1 runs as many passes as an L soak,** so it gives the same chances at half the clock. [inference]
- **The order:** F1 comes before H1 because its answer changes product decisions (§9). Each sits between two failing
  Alliance soaks at 2 MHz. [inference]

**The readings, fixed now.**
- **C1–C3 all fail:** the base fails reliably under RAMSOAK 2. Go on.
- **One or two of C1–C3 fail:** the base can fail but doesn't do it reliably. Run C4 and C5.
  - If at least 4 of the 5 fail, go on with L at 24 hours.
  - Otherwise F1 and H1 can be read only if they fail. The owner decides whether to run them.
- **None of C1–C3 fails in 24 hours:** RAMSOAK 2 can't make the base fail reliably. Question 3 stays answered on 0CFR
  alone, and the chain stops.
- **F1 fails:** the fault happens on the base at the family's standard clock. §9 says what that changes.
- **F1 is clean, with C3 and P1 failing:** not seen at 1 MHz in as many passes as each 2 MHz soak needed to fail. The 1
  MHz standard stands for a plain machine, as "not seen" and no more.
- **P1 fails:** go on.
- **P1 is clean:** stop. The machine has changed.
- **H1 is clean, with P1 and P2 failing:** on the base, the fault follows U7. Question 3 is answered for the base, as far
  as A21 lets a clean leg answer anything: the RAM chip.
- **H1 fails:** the Hitachi misreads on the base, so the RAM chip doesn't decide it alone.
  - If test 1 left the CPU or U14 clean, that part goes next on the base.
  - If test 1's CPU and U14 legs all failed, no single core part decides it. Stop and evaluate.
- **P2 fails:** the A/B/A holds.
- **P2 is clean:** stop.
- **Extra legs:** any change that came out clean in test 1 with its A/B/A holding gets an L-length leg here, between two
  Alliance soaks. That could be the 74HCT00, Rev 1.1's wire or a second CPU.

[inference]

**The cost.** 30–60 hours of soak, mostly overnight and unattended. The owner makes about six short visits for the
swaps, J1, the starts and the VCC readings. [inference]

**The risks.**
- **A long soak can stop for reasons nobody sees.** The host must keep the Mac awake, as `bu.mjs` does. A stop without
  output is invalid, and the pass count shows a restart. [record: BUILDUP.md *Decision rules*]
- **The soaks span the night.** Nothing is read from when a soak ran, only from whether it failed. [record: the
  owner's rules]

## 7. Test 5: cure candidates, chosen by test 3's reading

**The question.** Does a candidate stop the fault where it happens most, then on the base, then at 1 MHz, then on the
full machine with the cart?

**Why last.** A cure picked before the mechanism is known is a guess. Two guesses have already failed with the old
tools: the 74HCT00 and the one-wire fix. [record: SCOPE.md results 6, 8 and 11]

**The candidates.** They are chosen by the reading. [inference]
- **After R1,** a current-production 32K × 8 SRAM. Which parts are sold in DIP-28 today is to be found from Digi-Key,
  Mouser or Jameco. [unverified]
- **After R2,** whatever keeps the line driven or held through the hold, at the edge series 2 finds.
- **After R3,** the CPU, or the trace.

**The procedure for each candidate.**
1. Two runs of BU2 on 0CFR. A fail means it is not a cure.
2. Clean, with its A/B/A holding: an L-length leg in test 4's chain on 0X.
3. Then F1's 1 MHz soak with the candidate fitted.
4. Then −1C, the full machine with the cart, where most of the record's failures came from.

The readings are fixed when the candidate is named, before its first run. [inference]

## 8. What RAMSOAK should become: RAMSOAK 2

**A RAM-loaded program like BU2, not a ROM.**
- It loads at `$0800` through BASIC (no cart) or through the cart's loader (with the cart).
- It reports over serial with BU2's line checksums.
- It runs with interrupts off.

**Why not RAMSOAK's ROM.**
- **The base for question 3 is 0X.** 0X has U4, U10 and the FTDI cable and no video card. RAMSOAK's target machine
  takes the first three out and adds U3, U20 and the VGA cable, so it isn't the base. [record: RAMSOAK.md *The
  changes*; STEPS.md]
- **The ROM can't run on 0CFR,** because the cart's loader calls the Kernal in U8. So its first run couldn't be on the
  machine that fails reliably. RAMSOAK's own P2 needs a reflashed cart to get round this. [record: RAMSOAK.md decision 7
  and *On the bench*]
- **RAMSOAK's screen keeps 16 miss lines.** T1's per-value counts need far more. [record: RAMSOAK.md *The screen*]
- **No ROM burn and no TL866 reads are needed.** BIOS 2.2.0 stays in U8, so ROMREADS reads exactly what BU2's section 1
  read. [inference]

**Kept from RAMSOAK.** [record: RAMSOAK.md; `ramsoak/NOTES.md` items 2, 3 and 14–18; `ramsoak/PROOF.md`]
- ROMREADS byte for byte at `$09A5`–`$09C0`, with the pointer at `$3B`/`$3C` and `CurPage` at `$39AE`.
- ZPREAD: store, then `lda ($F8)` with `$F9` = `$00`, for every value and every free cell.
- STACK.
- The code check.
- The Fletcher sums, which catch a `CLC` fetched as `SEC`.
- The boot RAM check.
- The proof method: a breakpoint, the wrong byte written, one instruction stepped, the right byte put back.

**Added.**
- **Per-value, per-arm counts** of misses and chances, 32-bit, printed every block of passes with the host's time
  beside them.
- **A raw record per miss:** the arm, the address, the value, the value got, a re-read, the byte before, and the pass.
  BU2's 400-record limit lost three records, so the limit must be far higher or the records must go out as they come.
  [record: REPORT.md §5]
- **T2's four arms,** interleaved value by value (§12, item 3).
- **T3's copy of ROMREADS** with the pointer at `$F8`/`$F9`, alternating page by page with the original.
- **The run-start arm:** a loop shaped like the checker's `RomSum`, at the start and at the end of each block.
  [record: `checker.asm` lines 2037–2061]
- **Pointer reads for each value whose target page can hold its own page number** (RAM pages `$40`–`$7F`): T1's
  pointer side. Pages `$00`–`$3F` and `$80`–`$BF` can't be filled that way, so T1 can't be built as the review words it
  for every value. [inference]
- **A marker that ZPREAD writes at its end,** so that a skipped ZPREAD shows. RAMSOAK's sum can't show one. [record:
  `ramsoak/NOTES.md` item 16]
- **The scope mode** of test 3.

**The proof.** [record of the debugger's features: 6502-EMULATOR `docs/DEBUG-PROTOCOL.md` lines 201 and 212]
- Every arm's injected miss is caught and classified.
- The per-value counts come out right.
- The strobe lands at its fixed cycle offset. The emulator's debugger can step by cycle and stop on a write, so the
  proof can measure the offset.
- A fresh agent reviews the program against its specification alone.
- The program is frozen by SHA-256 before its first bench run, as BU2 was.

**Set aside, not deleted.**
- `ramsoak.bin`, `ramsoak-pages.bin` and their proof stay where they are.
- The BIOS-free, host-free question can be one A/B later, on a machine that fails reliably under RAMSOAK 2, if a result
  points at the BIOS's start-up or at the host.
- NOTES.md's rulings are then owed only for the items carried over: 2, 3 and 14–18.

[inference]

## 9. Where 1 MHz on the base would change a decision

**What the record already shows at 1 MHz.**
- The fault happened at 1 MHz on the full ACE with a CF card and the 1 MB cart: 70 runs with misses, 2026-11-09 to
  11-21, the 74HCT00 in U14 for some of them. [record: `archive_runs.csv`; CART-READS-2026-11-21.md]
- It happened on the COB too: its own Alliance on the Memory Card (lot not recorded), the 1 MB cart and a CF card, 4 of
  14 `step4d` runs on 2026-11-23. [record: `archive_runs.csv`, raw logs not checked]
- Without a cart, the ACE's only 1 MHz test of the shape is two `romreads` runs on 2026-11-10, both 0. That shows
  nothing. [record: `archive_runs.csv`]

**What is already decided or written on 1 MHz.** [record: PLAN.md P11; 6502-KIM `BOM.md` lines 41, 60 and 65; 6502-COB
`BOM.md` lines 98 and 197]
- PLAN.md P11: 1 MHz is the family's standard.
- The KIM's BOM.md says the 74HCT00 "matters only above 1 MHz".
- The COB's BOM.md says "nothing to do at 1 MHz".
- The Known-issues rows tie the fault to "a heavy load, such as the 1 MB Flash Cart, or 2 MHz".

**If F1 (test 4) fails.** [inference]
- No machine with an AS6C62256 is shown safe at the standard clock, even with nothing on its bus.
- The Known-issues rows and both BOM sentences would be wrong.
- The RAM part, or a cure on every board rather than an option for 2 MHz, becomes a release-gate item for every board
  that orders the AS6C62256: the ACE, the KIM Board, the VCS Main Board and the COB Memory Card. [record of the boards:
  CART-READS-2026-11-21.md]

**If F1 is clean while the 2 MHz soaks on both sides of it fail.** [inference]
- A plain machine at 1 MHz can keep the Alliance, read as "not seen" (A21).
- That doesn't remove the cure work. The record still shows the fault at 1 MHz with the cart and a CF card on two
  machines, so every machine that takes the Flash Cart with a CF card still needs a cure or another RAM.
- A clean F1 narrows the work to those machines.

**Test 1's leg 5 first.** If 0CFR fails at 1 MHz under BU2, the cart-and-CF case is settled by the current standard of
evidence before test 4 runs, and F1 then decides only for plain machines. [inference]

**2 MHz.** Every result so far keeps it where it is: an option at the builder's risk, and not supported with the
Alliance. [record: PLAN.md P11; inference]

## 10. The decision tree

```
Test 1, leg 0: 0CFR on the brick, BU2
 ├─ clean, and clean again ─► stop: 0CFR changed. Check the cart, U7 pin 22, VCC
 └─ fail ─► leg 1: U14 = 74HCT00
      ├─ fail ─► the HCT is no cure (owner rules on PLAN.md P11's line) ─► leg 2
      └─ clean ─► A/B/A (leg 4, leg 1 again). If it holds: cure candidate, into test 4 ─► leg 2
     leg 2: Rev 1.1's /OE wire with the HCT
      ├─ fail ─► the wire fix is no cure (owner rules on K48, the KIM Board 1.1 order, the BOM text)
      └─ clean ─► A/B/A (leg 3, leg 2 again). If it holds: cure candidate, into test 4 and test 5
     leg 4: the 54AG5VM back ─► leg 5: J1 at 1 MHz
      ├─ fail ─► the fault happens at 1 MHz under BU2 (§9); test 4's F1 decides plain machines
      └─ clean ─► leg 6 (2 MHz) must fail ─► leg 5 again; then test 4's F1 carries the 1 MHz question
     legs 7–10, when the parts come (a second CPU; a second Alliance)
      ├─ fail ─► that part isn't needed (the CPU) / it isn't one chip (the Alliance)
      └─ clean, A/B/A holds ─► that part takes part: test 3 looks for R3 (CPU) or R1 (RAM)
 ─► Test 2: RAMSOAK 2 on 0CFR (Alliance, Hitachi, Alliance)
      ├─ program clean, BU2 fails ─► rework the program
      ├─ Hitachi fails ─► stop; the U7 control is in doubt
      └─ holds ─► Test 3: the scope on 0CFR ─► R1, R2, R3, R4 or R5 ─► Test 5's candidates
               └─► Test 4: 0X chain (C1–C3, F1 at 1 MHz, P1, H1 Hitachi, P2)
                    ├─ base not reliable ─► question 3 stays answered on 0CFR only
                    ├─ F1 fail / clean ─► §9
                    └─ H1 clean / fail ─► question 3 on the base: the RAM chip / not the RAM alone
```

## 11. Tests not worth running now

- **T5's VCC arm.**
  - The sweep didn't show that VCC governs the fault. [record: ANALYSIS.md]
  - Nothing on the bench logs TP1–TP2 finely enough by itself. [unverified: whether the 23-163 can log]
  - A scope probe on VCC would add a scope ground to a run that has none. [inference]
  - The `RB` arm rides along in test 3 instead.
- **T1 as its own sitting (6 runs, a power-off, 6 more).** RAMSOAK 2's blocks give the same persistence data inside
  long runs. The power-off variable was dropped in A24. [record: BUILDUP.md A24]
- **More VCC sweeps,** for example 5.05 V against 4.75 V interleaved. [record: ANALYSIS.md; A20]
  - VCC hasn't been shown to govern the fault.
  - At 4.75 V, U1, U4 and X1 run at or under their rating.
  - Revisit this only if test 3 shows a threshold-type mechanism. [inference]
- **RAMSOAK's ROM soaks S1–S4.** See §8: the target isn't the base, the ROM can't run on 0CFR, and the screen keeps too
  little. They stay on file for a later A/B.
- **GATESIM's page.** It isn't a test, and its own plan says it can't show the fault. If the owner still wants it, it is
  worth building after test 3, loaded with measured edges in place of its assumed ones. [record: GATESIM.md *Why, and
  what the page can't do*]
- **Steps 1C–9C, the power-cycle test, the 512 KB-against-1 MB split (U2 lifted, or a second 1 MB cart), and repeating
  the Hitachi on 0CFR under BU2.**
  - The first three were dropped or answered: A4, A24, and 0CFR512 failing.
  - The Hitachi is already 6 of 6 under BU2.
  
  [record: BUILDUP.md A4, A16, A21, A24]
- **22 pF on `/OE` in place of the probe** (SCOPE result 10's second option). It is a variant of the one-wire fix, and test
  1's leg 2 tests the fix as builders fit it. [record: SCOPE.md]
- **The loader-silence test** (opening and closing the port with the loader idle). It doesn't bear on the fault, and no
  counted run was affected. Run it whenever convenient. [record: STEPS.md]
- **More KIM runs.** The KIM is more useful now as a donor of a CPU and an Alliance for test 1. [inference]

## 12. Where I disagree with the review

1. **F6: the 07:27 soak is not "the only failing run with the one-wire fix on record".**
   - SCOPE.md's results 7, 8, 9 and 11 are one-wire-fix `romreads` runs that failed: 1, 28, 1, then 28 and 15. Result 11
     had the 74HCT00 in U14 as well. [record: SCOPE.md]
   - SCOPE's *Evaluation* already says the one-wire fix "didn't cure `romreads` without the cart".
   - So C6 matters less than the review says: P18-SOAK's "cures" claim was contradicted before the build-up began. The
     owner's confirmation of the 07:27 configuration is still worth having for the record.
2. **F4: "the only 1→0 misreads in the build-up are the 298 on `$FD`" holds only for ROMREADS.**
   - The STACK record (−1C 2026-11-24 15:25 B) pulled `$DF` as `$FE`, which is D5 read as 1 and D0 read as 0. [record:
     `bu2_records.csv`]
   - The VDP record has 1→0 bits too.
3. **T2's arm (c) can't be built as written, and T2 needs fine interleaving.**
   - `lda (ptr)` to `$6000`–`$7FFF` always reads the pointer's high byte, `$60`–`$7F`, just before the target. [record:
     `checker.asm` lines 703–732]
   - A PLA's target is in page `$01`, not `$6000`–`$7FFF`.
   - The fix is a 2 × 2 where only one variable changes at a time:
     - zero page with `$00` before: `lda $00nn`, and `lda ($F8)` with `$F9` = `$00`;
     - zero page with another byte before: `lda $nn`, whose operand byte comes just before the target;
     - page `$01` with `$00` before: a PLA with `$00` in its dummy-read slot;
     - page `$01` with another byte before: the same PLA with `$FF` there.
   - Those cycle orders are the 65C02's standard ones and must be confirmed in the proof, or on the scope. [inference]
   - Because F5 shows the rate swinging up to 27 times inside a run, the arms must alternate value by value, not run in
     blocks. The review requires this for T3 but not for T2.
4. **T1's procedure.**
   - It is a pattern question, so a 12-run sitting is a poor use of bench time.
   - Its power-off arm brings back a variable that A24 dropped. RAMSOAK 2 records the same thing in its blocks.
     [inference; record: BUILDUP.md A24]
   - Its "pages filled with their own page number" can't cover every value (§8).
5. **The predictions that compare counts** (T2's 5 times, T3's 10 times and 3 times, T4's per 100).
   - They are interleaved within one run, so they are not across a change.
   - But they are count comparisons, which the owner's rule restricts. They need the owner's ruling, and here they only
     choose test 3's loop. [inference]
   - T5's "line up with" isn't defined, so it has to be defined before T5 could run.
6. **F1: "all 30 of 0CFRX's records are `$DB` read as `$FB`" is too strong.**
   - 13 are first reads latched as `$FB`.
   - The other 17 are compare-read misses on page `$DB`, whose value wasn't kept.
   
   [record: `bu2_records.csv`]
7. **C5 and F6 leave out the COB's 1 MHz failures with the cart,** 4 of 14 runs on 2026-11-23. They strengthen the
   review's point. [record: `archive_runs.csv`]
8. **The review is right on what I checked:** F2's 11 zero-page read-backs, the `$00` at `$F9` and the RAM opcode fetch
   after each; its denominators (3,876 against 4,529); F3's 7 wrong-sum runs; the 70 ACE runs at 1 MHz with misses;
   C3's one KIM run; and C4. [record: `bu2_records.csv`, `sim_exposures.csv`, `bu2_runs.csv`, `archive_runs.csv`,
   `checker.asm`, PLAN.md]
9. **RAMSOAK.** I agree with the review on what to add to it (§6 of the review), but not on keeping its ROM-and-screen
   form (§8 here).

## 13. What this recommendation read and checked

- **Read in full:**
  - REPORT.md;
  - BUILDUP.md;
  - STEPS.md;
  - the sweep's ANALYSIS.md;
  - RAMSOAK.md and `ramsoak/NOTES.md`;
  - GATESIM.md;
  - SCOPE.md;
  - `archive/p11/CART-READS-2026-11-21.md`.
- **Read in part:**
  - `checker/DESIGN.md`: *Where it runs*, *The sections*, *What it prints*, *Proving it*, *What it can't see*;
  - `checker.asm`: ROMREADS, RMW, `RomSum` and the zero-page map;
  - `ramsoak/PROOF.md`;
  - PLAN.md P11;
  - the ACE, KIM and COB `BOM.md`s, for the CPU, the RAM, the sockets and the Known-issues text;
  - 6502-EMULATOR's `DEBUG-PROTOCOL.md`;
  - `bu.mjs`'s deadline.
- **Read-only scripts run** (`python3 -I` on the review's tables):
  - every non-ROMREADS record;
  - ROMREADS misses by offset (spread evenly across the page: 54 of 10,834 at Y = 0);
  - ROM sums by run;
  - zero-page against absolute read-back exposures for the failing values;
  - the archive's 1 MHz runs by machine, cart and program;
  - the COB's runs;
  - the no-cart small machines' records.
- **Not touched:** any serial port, the scope, the programmer, the Helper, `bu.mjs run` or `close`, any plan file, and
  the owner's Claude Doc.
