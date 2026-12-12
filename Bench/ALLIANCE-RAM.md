# The Alliance RAM read fault

With an Alliance AS6C62256 in U7, the ACE's 32 KB RAM, and J1 at 2 MHz, the ACE now and then reads one bit of a byte
from that RAM wrong. This file says what the bench sessions of 2026-11-21 to 2026-11-28 found about it, what they ruled
out, what they didn't show, and where the work stopped. The fault was first seen at 2 MHz on 2026-11-10, before any of
this: [2MHZ.md](2MHZ.md). It ends with NT-A, the test of 2026-12-09, the paper review of 2026-12-12, which read every
log again and gives one explanation with the tests that would confirm it, and the tests kept for later.

Each bench fact links to its session's log folder in `logs/`. The sessions themselves are in [LOG.md](LOG.md), which
also lists the chips by date code and lot. The ACE is the ACE Board Rev 1.0 with the ACE RAM Patch Rev 1.1. For
builders, the parts lists now order the Hitachi HM62256LP-70 for U7 ([BOM.md](../BOM.md), *Known issues*).

## In short

- **Both Alliance chips tried misread; the Hitachi HM62256LP-70 never did.** The fault showed on every machine with an
  Alliance in U7 that was run often enough, down to the base: the CPU, the RAM, the ROM, the serial port, the clock and
  the glue.
- **On the scope, the RAM itself drives the wrong value.** On a bad read the right byte comes out first. Then one bit
  turns wrong 33–38 ns after PHI2 rises, and the RAM holds it there until PHI2 falls, when the CPU latches it.
- **Nothing tried on the ACE stopped it:** another 74HC00, a 74HCT00, a second CPU, taking every other part off the
  bus, the one-wire fix, or a supply anywhere from 4.85 to 5.15 V.
- **The same Alliance chip alone on a breadboard didn't fail in two hours,** with the ACE's RAM bus replayed to it
  cycle for cycle.
- **With its data pins behind a buffer, the Alliance read clean** (NT-A, 2026-12-09), between two failing legs
  without it.
- **The misses land on one byte value at a time, and the value moves** with the parts fitted, the supply and the edge
  on `/OE` ([the paper review](#the-paper-review-2026-12-12)). So counts from a test that reads only two values, as
  `step4d` does, can't rank anything. The CF card isn't needed, but with it the misses are 8 to 100 times as many.
- **The cause isn't confirmed.** The review's explanation: the outputs' own switching makes the chip read its cells
  a second time, and a miss is a second read that doesn't finish. Its tests, none on an AC6502, haven't been run.
  The ACE runs the Hitachi on a 74HC00 (owner, 2026-11-28).

## What the scope showed

The scope ROM (`scoperom.bin`) runs in place of the BIOS, with no serial port, no cart and interrupts off. It reads
every byte of pages `$C0`–`$FE` through a pointer in zero page, `lda ($3B),y`, from a loop in RAM, and every byte of
page `$PP` in the ROM holds `$PP`. So the read that matters is the pointer's high byte at `$3C`, read from U7 right
after its low byte at `$3B`, which holds `$00`. A misread sends the next read to another page, and the ROM flags it on
a port pin that the scope triggers on. The legs, L1 to L8, changed one part at a time
([LOG.md](LOG.md#2026-11-27--scoperom-the-read-fault-on-the-scope-at-2-mhz-legs-l1-to-l8)).

- **Every leg with an Alliance failed; the Hitachi's was clean.** The 2303 failed as built ([L1](logs/2026-11-27-scoperom/L1/)),
  with the 74HCT00 in U14 ([L6](logs/2026-11-27-scoperom/L6/)) and with a second W65C02S in U1
  ([L8](logs/2026-11-27-scoperom/L8/)). The 2625, a chip never used before, failed within 23 seconds
  ([L4](logs/2026-11-27-scoperom/L4/bench.md)). The Hitachi ran 60 minutes clean
  ([L2](logs/2026-11-27-scoperom/L2/bench.md)).
- **The RAM drives the wrong value.** In every miss captured on the probed bit, the wrong level is a full logic level
  at the RAM's pin and at the CPU's pin, and the two agree, while the RAM is driving the read and before PHI2 falls
  ([L1](logs/2026-11-27-scoperom/L1/first-look.md), [L4](logs/2026-11-27-scoperom/L4/bench.md),
  [L8](logs/2026-11-27-scoperom/L8/bench.md)).
- **The right value comes first.** D5's wrong 1s stay near 0 V until about 28 ns after PHI2 rises, then cross 2.5 V at
  34–38 ns at the RAM's pin and 37–38 ns at the CPU's. The 2625's wrong 0s on D0 rise at about 28 ns, like a good
  read, then fall back at 33–36 ns and stay low until PHI2 falls ([L4b](logs/2026-11-27-scoperom/L4b/bench.md),
  *Timing*).
- **The stored byte stays right.** The reads of `$3C` 16 cycles before and after a miss read correctly, and nothing
  writes `$3C` in between ([L1](logs/2026-11-27-scoperom/L1/first-look.md)).
- **The failing bit differed between the chips in these legs.** The 2303 failed on D5 (L1), D4 (L6), and D4 and D5
  (L8). The 2625 failed on D0 and D5 (L4, [L4b](logs/2026-11-27-scoperom/L4b/bench.md)). Most misreads are a 0 read as
  1; the 2625's D0 reads a 1 as 0. The 2303 had done the same on D0 in the build-up, so the bit follows the byte
  value that is missing, not the chip ([the paper review](#the-paper-review-2026-12-12)).
- **Good reads near a miss can pass through a wrong level and recover.** On some good reads of `$3C` in the windows
  before a miss, the line rises, falls back by more than 1 V and rises again by about 40 ns. No reference capture, of
  any leg, shows this. It appears only on the reads of `$3C` and of the loop's `$F6` byte, never on its `$BF` byte
  ([L4b](logs/2026-11-27-scoperom/L4b/bench.md), [L8](logs/2026-11-27-scoperom/L8/bench.md); counted afterwards from
  the captures of L4, L4b and L8).
- **The Alliance's outputs drive much harder than the Hitachi's.** Both chips turn their outputs on about 21–22 ns
  after PHI2 rises. The Alliance's 1s then rise from 1 V to 3 V in about 7 ns; the Hitachi's take about 20 ns
  (measured afterwards from the reference captures of [L1](logs/2026-11-27-scoperom/L1/),
  [L4](logs/2026-11-27-scoperom/L4/) and [L2](logs/2026-11-27-scoperom/L2/)).
- **PHI2 shows nothing before a miss.** At the CPU's pin, PHI2 on a failing read differs from the good reads only after
  the data lines do, in 42 of the 43 miss captures; in the 43rd it doesn't differ at all (measured afterwards from the
  miss captures of every leg in [`logs/2026-11-27-scoperom/`](logs/2026-11-27-scoperom/)).

## What the strip-down showed

The build-up took the ACE apart and put it back one part at a time, under one checker, BU2, frozen before the first
run and run twice a step with 2,048 passes a run. Every run was read as clean or fail
([LOG.md](LOG.md#2026-11-24--the-build-up-first-sitting-the-positive-control-and-the-rams-aba)).

- **The full machine fails, with the 1 MB Flash Cart in.** It failed in every run with the cart (−1C), and was clean
  in both runs without it (−1) ([`logs/2026-11-24-buildup/`](logs/2026-11-24-buildup/STEPS.md)).
- **The base with the Alliance fails on its own.** 0X, which is the CPU, the RAM, the ROM, the serial port, the clock
  and the glue, failed once in its four runs. So no cart, CF card, RTC or other part is needed for the fault
  ([STEPS.md](logs/2026-11-24-buildup/STEPS.md), 0X on 2026-11-26).
- **The Hitachi was clean in 6 runs of 6** on machines where the Alliance failed every run: two steps of two runs
  in place of the Alliance on the full machine with the cart (−1H), and one on the smaller 0CFR (0CFRH)
  ([STEPS.md](logs/2026-11-24-buildup/STEPS.md)).
- **Other parts on the bus change how often it shows, but none is needed.** A step clean in two runs failed when run again
  (L2, 0CFLR, 0X), so the cart, the bank latches, the RTC and the CF card read as "the fault shows more often with
  it". On one machine the 1 MB cart failed where the 512 KB cart was clean in 4 runs of 4; on 0CFR the 512 KB cart
  failed too ([STEPS.md](logs/2026-11-24-buildup/STEPS.md)).
- **The supply level isn't a threshold.** On 0CFR from a bench supply, every level from 4.85 to 5.15 V failed, and
  runs at one level split between clean and fail with nothing moved. 4.75 V wasn't seen to fail in four runs, which
  shows nothing either way ([STEPS.md](logs/2026-11-24-buildup/STEPS.md), the `step0cfr4…` and `step0cfr5…`
  folders).
- **Every RAM-data misread followed `$00` on the bus.** All 11 misreads of data read back from RAM were zero-page
  read-backs with `$00` on the bus just before (counted afterwards from the runs' records in
  [`logs/2026-11-24-buildup/`](logs/2026-11-24-buildup/)).

## What the RAM rig showed

The RAM rig is an Arduino Mega 2560, the RAM and the ACE's own 74HC00 from U14 on a breadboard. The Mega replays,
cycle for cycle, the bus that U7 sees under the scope ROM, and checks every read of `$3B` and `$3C`
([LOG.md](LOG.md#2026-11-28--the-ram-rig-wiring-and-the-bench-check-with-the-hitachi)).

- **The replay matches the ACE.** With the Hitachi in the rig, D5's pattern matched the ACE's in 189 of 190 cycles,
  and the one difference is a read of a byte nothing writes ([BC](logs/2026-11-28-ramrig/BC/bench.md)).
- **The 2625 didn't fail on the rig.** T1, the rig's first run, was clean for 60 minutes, 896,716,800 checked reads,
  on the Mega's 4.97 V ([T1](logs/2026-11-28-ramrig/T1/bench.md)). BRK, the same run on the ACE's own power brick at
  5.20 V, was clean too: 896,749,056 reads ([BRK](logs/2026-11-28-ramrig/BRK/bench.md)).
- **The rig loads the RAM less, but its pins aren't quieter.** The 2625's 1s rise from 1 V to 3 V in 4.7 ns on the
  rig against 7.2 ns on the ACE. Its overshoot is the same, its undershoot is more than twice as deep, and a quiet line
  bounces about twice as high (measured afterwards from the references of [T1](logs/2026-11-28-ramrig/T1/) and
  [L4](logs/2026-11-27-scoperom/L4/), with the same probes and their long ground clips).
- **The rig differs from the ACE in other ways too.** Its address changes 62.5 ns or more after PHI2 falls, where a
  65C02's changes within about 10–30 ns. It samples the data 94 ns after PHI2 rises, where the CPU latches at 250 ns,
  though every wrong value on the ACE was in place by 38 ns. It has no CPU, ROM or other part on the bus, and its
  supply and ground are the Mega's (the rig's bus cycle in [`tools/ramrig/`](tools/ramrig/README.md), and the
  W65C02S's sheet).

## The earlier scope work, and the one-wire fix

The first scope session ran under the BIOS, with `romreads`, a test program loaded over serial, and with U7's `/OE` pin
bent out of its socket and jumpered ([LOG.md](LOG.md#2026-11-23--scope-rbs-timing-and-romreads-with-three-u14-chips-and-the-one-wire-fix)).

- **The gate's timing is measured.** U14 raises `RB`, the RAM's `/OE`, 5.1 ns after PHI2 falls with the
  `54AG5VM G4`, 7.8 ns with the `63ANVHK E4` and 9.7 ns with the 74HCT00 `18ANHYM G4` (at 2.5 V, with PHI2 at U2 pin
  25). The two 74HC00 figures repeated within 0.2 ns in the next session
  ([`logs/2026-11-23-scope/`](logs/2026-11-23-scope/), [`logs/2026-11-24-scope-rb/`](logs/2026-11-24-scope-rb/)).
- **`romreads` failed with every gate and with the one-wire fix.** The one-wire fix takes the RAM's `/OE` from inverted
  `RWB` (U14 pin 6) instead of `RB`, so the RAM drives through PHI2's fall. With it, `romreads` still failed, with the
  `54AG5VM G4` and with the 74HCT00, and the misreads that decode are the pointer `$EF` read as `$FF`
  ([`logs/2026-11-23-scope/`](logs/2026-11-23-scope/)). The session's own review found these runs too few, and too
  often across a handled break, to rank the setups.

## Before the scope: the 1 MB cart, the one-wire fix and the supply (2026-11-21 to 23)

These sessions counted failures with `step4d`, a test that reads the 1 MB Flash Cart's pages through a pointer in
zero page, so the pointer's byte comes from U7 just before each read of the cart. They had no scope, so by the rule
these records follow they rank below the scope's and the strip-down's evidence.

- **The cart was cleared (2026-11-21).** The 1 MB cart's misreads in the ACE needed the Alliance in U7: with the
  Hitachi the full ACE read the cart cleanly, A/B/A, and the cart read cleanly in the KIM and on the Flash Helper.
  That day they also seemed to need a CF card, but two days later the ACE failed with the card out
  ([LOG.md](LOG.md#2026-11-21--the-1-mb-carts-reads-the-cf-card-the-ram-and-the-cart)).
- **The one-wire fix read clean wherever `step4d` was run on it.** With U7's `/OE` clipped to inverted `RWB`: 0 on
  2026-11-21; a three-hour soak at 1 MHz with 10.5 million writes checked, 0 errors and 0 misreads (2026-11-22); and
  on 2026-11-23 at 2 MHz with three U14 chips and up to 5.24 V, against 85 to about 5,000 a run as built minutes
  before ([LOG.md](LOG.md#2026-11-23--the-one-wire-fix-at-2-mhz-the-supply-voltage-and-the-banked-ram)). The same
  evening `romreads` failed with the one-wire fix (the section above), so a clean `step4d` doesn't show the fix
  works: the two tests provoke the fault differently, and no test of the fix outranks the scope's.
- **The supply voltage mattered as built.** On one bench supply, as built at 2 MHz: 0 a run at 4.58 and 5.00 V, about
  5,000 a run at 5.12 V. The later sweep, with the base alone and the strip-down's checker, failed at every level from
  4.85 to 5.15 V ([LOG.md](LOG.md#2026-11-26-to-27--the-build-up-the-vcc-sweep-on-0cfr)).
- **The banked RAM didn't show it.** `bankreads` ran `step4d`'s loop from main RAM (146 misreads as built) and from
  each banked window (0 in both), so the AS6C4008 stays on `RB` (2026-11-23).
- **The COB showed it too, as built, at 1 MHz.** With an Alliance on its Memory Card 1.0 and the 1 MB cart, the COB
  read 0 at about 4.6 V (USB through the Backplane Pro 1.0's diode) and 21–25 a run at about 5 V (AC6502-COB's
  `Bench/LOG.md`, 2026-11-23).

## What the datasheets say

From the Alliance's sheet (AS6C62256, Rev 1.2, 2016) and two Hitachi sheets (HM62256B Rev 6.0, 1997, which has the
70 ns grade under another name, and Jameco's copy of the original HM62256). Neither Hitachi sheet names the
HM62256LP-70 exactly.

- **The ACE meets every read-timing limit in all three sheets, by 170 ns or more.** The read is limited by the output
  enable time, since the address has been steady for more than 200 ns when `/OE` falls.
- **The sheets leave the output undefined from `/OE` falling until the output enable time** (30 ns for the Alliance),
  and after it promise the stored byte until the address or `/OE` changes. A wrong value held from about 38 ns to PHI2's
  fall at 250 ns is outside what the Alliance's sheet allows.
- **The ACE breaks one printed note of the Alliance's.** Its write-cycle note says `CE#` must be high during all
  address transitions. On the ACE, `/CE` is A15, so it stays low across every RAM-to-RAM address change, `$003B` to
  `$003C` included. The sheet's own read cycle shows the address changing with `CE#` low, so the note probably means
  "while writing". The Hitachi sheets have no such note.
- **The sheets give no output drive, edge rate or limit on outputs switching together,** only DC levels at 1–2 mA, and
  the Alliance's is tested into 50 pF. Its guaranteed low input level is 0.6 V, against the Hitachi's 0.8 V.
- **No sheet describes anything inside the chip that could hold a wrong value**, such as address-transition detection
  or an output latch.
- **The part itself:** both Alliance chips here are AS6C62256-55PCN, the design Alliance's change notice PCN
  20210125/SM (January 2021) named in place of the withdrawn "A" design. Nothing published says whether the die has
  changed since.

## Ruled out

Each of these was put to a test whose result rules it out, as the cause or as a cure:

- **The RAM letting go of the bus too early** (the read-hold explanation): every probed miss is driven wrong by the RAM
  before PHI2 falls ([L1](logs/2026-11-27-scoperom/L1/first-look.md), [L8](logs/2026-11-27-scoperom/L8/bench.md)).
- **The CPU:** a second W65C02S failed ([L8](logs/2026-11-27-scoperom/L8/)).
- **The 74HC00's lot, and the 74HCT00 as a cure:** the 74HCT00 failed ([L6](logs/2026-11-27-scoperom/L6/)), and
  every gate failed `romreads` ([`logs/2026-11-23-scope/`](logs/2026-11-23-scope/)).
- **Another driver on the bus:** the wrong level is a full 5.2 V, held to PHI2's fall, and both pins agree
  ([L8](logs/2026-11-27-scoperom/L8/bench.md)); and the base fails without the video card, the SID or the cart
  ([STEPS.md](logs/2026-11-24-buildup/STEPS.md)).
- **The cart, the CF card and the RTC as needed parts:** the base fails without them
  ([STEPS.md](logs/2026-11-24-buildup/STEPS.md)).
- **A supply threshold near 5.0 V:** 4.85 V fails ([STEPS.md](logs/2026-11-24-buildup/STEPS.md)).

## Not shown

- **The cause.** What turns the bit wrong after the right value has appeared, and what holds it, isn't known.
- **Whether the Alliance re-reads its cells after `/OE` falls.** Every theory below that involves the chip assumes it
  does, and no sheet describes it.
- **Why the loop's `$BF` read never falls back,** though seven lines rise on it too.
- **The Hitachi on the base machine.** Its clean runs were on fuller machines and in SCOPEROM's L2, never on 0X.
- **Anything at 1 MHz** in these sessions: every run was at 2 MHz.
- **Whether the address lines move at the RAM's pins during a bad read.** No address line was probed.
- **The one-wire fix as a cure.** With it fitted, `romreads` failed in the first scope session
  ([`logs/2026-11-23-scope/`](logs/2026-11-23-scope/)); but with the 1 MB cart in, `step4d` read clean with it and
  failed without it in a same-session A/B. No board has used it since 2026-11-28.
- **`/CE` low across the address change, on its own.** The rig reproduces it and was clean
  ([T1](logs/2026-11-28-ramrig/T1/), [BRK](logs/2026-11-28-ramrig/BRK/)), which means only that the fault wasn't seen
  on the rig.
- **A disturbance on PHI2 at the CPU before a miss.** None was seen in the miss captures
  ([`logs/2026-11-27-scoperom/`](logs/2026-11-27-scoperom/), measured afterwards), but only at the scope's 4 ns
  sampling and with long ground clips.

## The theories, as hypotheses

After T1, a review of the whole record ranked five hypotheses. None is a finding.

1. **Hypothesis 1, the leading one: the Alliance upsets its own read when its outputs charge a heavy bus.** When `/OE`
   turns the outputs on, every 1 in the byte turns on its pull-up at once; after `$00`, that is five to seven outputs
   together. The charging current moves the die's own supply, and if the chip's read path re-evaluates then, its
   weakest output settles to its preferred value and holds it. It fits the scope data, the strip-down data and the rig's
   clean runs. It doesn't yet explain why the `$BF` read and the references never fall back.
2. **Hypothesis 2: the same upset, set by the RAM's supply loop rather than its load.** On the ACE, the nearest
   capacitor to U7, C16 (100 nF), has its VCC pad 3.9 mm from pin 28, but its ground returns about 42 mm through the
   pour to pin 14 ([the Rev 1.0 PCB](../Hardware/ACE%20Board/Rev%201.0/)).
3. **Hypothesis 3: the 65C02's address timing.** On the ACE the address changes 5–27 ns after `RB` rises; on the rig,
   58 ns or more after. It struggles with the right value coming out first.
4. **Hypothesis 4: coupling or a ground shift into one of the RAM's inputs.** Weakened: the rig couples more between
   lines and is clean.
5. **Hypothesis 5: the supply level.** Weakened: T1 ran at 4.97 V, a level that failed on the ACE.

## Where it stopped

The rig was taken down on 2026-11-28, and U14's `54AG5VM G4`, borrowed for it, went back into the ACE
([BRK](logs/2026-11-28-ramrig/BRK/bench.md)). The ACE runs the Hitachi on a 74HC00 from now on, and every board takes
the Hitachi in place of the Alliance (owner, 2026-11-28). That is a design choice, not a finding about the fault. The
investigation is ended for now, except for NT-A, which ran on 2026-12-09 (below).

## The next test: NT-A

NT-A, new test A from the review, asks one question: **does the fault need the load on the RAM's own data pins?** It
changes only that load.

- **The board, the ACE Alliance RAM Patch:** a small board that plugs into U7's socket and carries the Alliance in its
  own socket. Every pin passes straight through except D0–D7, which go through a 74HCT245: its A side to the RAM, its B
  side to U7's socket. The 245 drives only while PHI2 is high and the RAM is selected, from the RAM to the bus on reads
  and the other way on writes. So the RAM's data pins drive a few picofarads, as on the rig, and the 245 drives the
  ACE's bus. It is a different board from the ACE RAM Patch, which carries the banked RAM's decode in U12 and U13's
  place.
- **The run:** the scope ROM, the watcher and the probes as in L4, with CH3 on the RAM's pin 17 on the patch, and the
  2625 throughout ([README.md](README.md#running-nt-a)).

  | Leg | U7 | Length | Expected |
  |---|---|---|---|
  | A1 | the 2625 directly in U7 | 60 minutes or 20 misses | a fail, as in L4. If clean, the machine has changed: stop |
  | B | the 2625 on the patch | 60 minutes | the reading below |
  | A2 | the 2625 directly again | 60 minutes or 20 misses | a fail. If clean, B can't be read |

- **The reading:** B clean between two failing legs means the RAM's own drive into the ACE's bus is needed, which
  supports hypotheses 1 and 2 and leaves 3, 4 and 5 unneeded. B failing means the load on the RAM's pins isn't needed,
  and hypotheses 1 and 2 drop. As a check on the patch, CH3's 1 V-to-3 V rise in B should come out near the rig's
  4.7 ns.

## NT-A, as run (2026-12-09)

The owner ran NT-A without the scope: `romreads` under BIOS 2.2.0 at 2 MHz, two runs of 2,048 passes a leg, about 5
minutes each, with U14's `54AG5VM G4` ([LOG.md](LOG.md#2026-12-09--romreads-at-2-mhz-alliances-on-the-ace-alliance-ram-patch-10-and-directly-in-u7)).
The board on J21 changed during the session, and that turned out to matter:

| Runs | J21 | U7 | `romreads` misses |
|---|---|---|---|
| B1, B2 | the ACE SD Adapter | a new Alliance, date code 2309, on the patch | 0, 0 |
| A1, A2 | the ACE SD Adapter | the 2309 directly | 0, 0 |
| A3, A4 | the ACE SD Adapter | the 2625 directly | 0, 0 |
| A5, A6 | the ACE CF Adapter 1.0 and its card | the 2625 directly | 32, 25 |
| B3, B4 | the ACE CF Adapter 1.0 and its card | the 2625 on the patch | 0, 0 |
| A7, A8 | the ACE CF Adapter 1.0 and its card | the 2625 directly | 19, 8 |
| A9 | the ACE SD Adapter | the 2625 directly | 0 |

- **NT-A's reading (owner: it counts):** with the CF Adapter fitted, the 2625 missed directly in U7 before and after,
  and not on the patch. By the reading above, the RAM's own drive into the ACE's bus is needed. Every miss was on page
  `$DF`.
- **Also seen, not explained:** with the SD Adapter on J21, neither Alliance missed directly in U7, and the 2625's
  misses came and went with the CF Adapter (A3–A4, A5–A8, A9). The build-up of 2026-11-26 had found the CF card not
  needed. [The paper review](#the-paper-review-2026-12-12) reconciles the two: the card isn't needed, and it
  multiplies the misses.
- **The ruling (owner, 2026-12-09):** the patch stays for now, as a way to run an Alliance in the ACE: it runs the ACE at
  2 MHz and seems to do no harm, but the fault has no explanation yet. The investigation is on hold until the results
  so far are re-analyzed and a hypothesis explains them on paper, with tests that reproduce each suspect in isolation,
  away from the AC6502, and tests that show the test programs and tools themselves can't be the cause.

## The paper review (2026-12-12)

No bench work. Every log from 2026-11-09 to 2026-12-09 was read again and counted by one script,
[`tools/review/pages.py`](tools/review/pages.py), which prints the tables this section rests on. The KIM's runs of
2026-11-10, whose logs are in AC6502-KIM, were added later the same day. What the review found changes how several
earlier results read. It doesn't find the cause inside the chip.

### What the logs show that wasn't written down

- **The misses land on one byte value at a time.** A `romreads` run, and the build-up's ROMREADS section, read all 64
  values `$C0`–`$FF` back from `$3C`, each 1,048,576 times a run. On 2026-11-10, 20 runs on the ACE had 7,361 misses,
  every one on `$DF`. On 2026-12-09, with another Alliance a month later, all 84 were on `$DF` again. In the build-up,
  a run's misses are on one or two values: one run's 1,845 were on `$DB` and `$D7`, with none on `$DF` or `$CF`.
- **The value belongs to the machine as it stands, and it moves.** As built with no cart, it was `$DF`. With the 1 MB
  cart it was `$D7` and `$EB`, or `$CF` and `$D7`; with U15 out, `$DB`; on 0CFR from the brick, `$DB`. On 0CFR from the
  bench supply, with nothing moved: `$DB` at 5.15 V, `$CF` then `$D7` at 5.05 V, `$EB` at 4.95 V, `$FD` at 4.85 V. On
  2026-11-23, with U7's `/OE` on a jumper wire and the one-wire fix, the three `romreads` runs with no probe on that
  pin had 70 of their 71 misses on `$EF`; the two runs with the scope's probe on it had one miss each, on `$EB` and
  `$CF`.
- **The KIM had values of its own.** On 2026-11-10 the KIM, then a VCS Main Board 1.0 at 2 MHz, had
  225 misses in 9 runs. With its own Alliance, the 2039, 200 were on `$F3`, 14 on `$F1` and one on `$F2`. With the
  ACE's 2303 in it, all 10 were on `$E5`. Within the hour the 2303 was back in the ACE and missing on `$DF`. So the
  machine moves the value, and so can the chip.
- **Twelve values have missed on the ACE, of the 64:** `$CF`, `$D3`, `$D7`, `$D9`, `$DB`, `$DF`, `$E3`, `$E7`, `$EB`,
  `$ED`, `$EF` and `$FD`. Each has five to seven bits set. Data read back from RAM missed on `$D7`, `$DB`, `$DF` and
  `$7F`.
- **Every one of those 13 values has D0 set.** D0 is the RAM's pin 11, and pin 10 beside it is A0. The KIM's fit too,
  but for the one miss on `$F2`, which has D0 clear.
- **Every pointer address that missed had A0 low on the missed read.** The sweep of 2026-11-09 put the pointer at
  each of 196 zero-page addresses. All 21 that missed were odd, so the high byte was read from an even address, just
  after A0 fell. The strongest nine also had A1 low: `$08`, `$0C`, `$18`, `$1C`, `$3C`, `$4C`, `$5C`, `$8C` and `$9C`
  ([the sweep's log](logs/2026-11-09-cart-reads/)). Of the 12 misread read-backs of RAM data in the build-up, 10 were
  at even addresses.
- **On the ACE the wrong bit took the level of the bit beside it.** D5 reads 1 with D6 at 1 (`$DB` as `$FB`, `$DF` as
  `$FF`), D4 reads 1 with D5 at 1 (`$EB` as `$FB`), D7 reads 1 with D6 at 1 (`$7F` as `$FF`), and D0 reads 0 with D1
  at 0 (`$FD` as `$FC`). The KIM breaks the pattern: it read `$F1` as `$F5`, D2 at 1 with D1 and D3 both at 0. So it
  isn't part of the explanation below.
- **Both chips do the same thing.** The 2303 read `$FD` as `$FC` 298 times at 4.85 V. That is the wrong 0 on D0 that
  the scope's legs showed only on the 2625. So the failing bit follows the value that is missing at the time, not the
  chip.
- **Each miss is a separate chance event.** Over the 37 build-up runs with 60 or more records, the misses in a pass
  have a variance between 0.6 and 1.5 times their mean, as independent events do. Where in the page the read fell
  made no difference in most runs. The rate itself drifts over minutes: in three runs that began soon after power-on
  it rose tenfold or more in the first eight minutes, and in others it was level from the start (`pages.py --times`).
- **On the missing value, the good reads are the late ones.** A normal read's 1s come up 25–30 ns after PHI2 rises.
  On the good reads of the page byte just before a miss, they came up at 39–43 ns in 152 of 162 (legs L4, L4b and
  L8), and some first rose at 28–29 ns, dropped back, and rose again. On the missed read itself, the bits that were
  right came up at 27–29 ns and stayed, 25 of 25, and the wrong bit changed at 33–38 ns
  ([L4b](logs/2026-11-27-scoperom/L4b/bench.md), *Timing*). So on that value the chip mostly puts its byte out twice,
  the second time 13 ns late and right. A miss is a read where the second time didn't happen whole. In L6, with the
  74HCT00, the 7 good reads before the one miss were all early.

### What that does to the earlier results

- **`step4d` can't count this fault.** It reads only two values back from RAM, `$CF` and `$D7`. When the missing
  value is another one, `step4d` reads 0 while the fault goes on. Every result that rests on `step4d` alone shows
  that the misses left those two values, not that they stopped: the one-wire fix "reading clean" (`romreads` found
  it missing on `$EF` the same evening), the supply "threshold" of 2026-11-23 (0 at 5.00 V, about 5,000 at 5.12 V,
  about 25 at 5.17 V), the 512 KB cart's eight clean runs of 2026-11-11, the CF card "needed" on 2026-11-21, and the
  CF select switch of 2026-11-09, which moved the misses between `$CF` and `$D7`.
- **The CF card isn't needed, and it is the largest multiplier measured.** The two results that disagreed are these
  rows, all from tests that read every value, at 2 MHz:

  | Machine | CF card in: misses a run | Card out, the adapter left in J21 |
  |---|---|---|
  | Full, 1 MB cart, the 2303 (2026-11-24) | 92, 58; 304, 532; and 105, 89 after | 0, 0 |
  | Base, RTC, 1 MB cart, the 2303 (2026-11-26) | 102, 66 before; 153, 173 after | 0; then 1, and 1 wrong read-back |
  | Base, RTC, no cart, the 2303 (2026-11-26) | 29, 4 | 3, 1 |
  | As built, no cart, the 2625 (2026-12-09) | 32, 25; and 19, 8 after | 0, 0 before and 0 after, the SD Adapter in J21 |

  With the card out the misses fall to an eighth on one machine and to a hundredth or less on the others, and don't
  stop: five of the six on 2026-11-26 decode as the same misread (`$D7` as `$F7` twice, `$DB` as `$FB`, `$E3` as
  `$F3`, `$EF` as `$FF`). So 2026-11-26 was right that the
  card isn't needed, and 2026-12-09 was right that the misses came and went with it. At the card-out rate, about one
  a run, three clean runs with the SD Adapter are no surprise. How an Alliance does with the SD Adapter in J21 over a
  long run isn't known.
- **More parts on the bus don't mean more misses.** Fitting the bank latches to L2 raised the misses from 0 or 1 a run
  to about 1,800. Taking the same latches off 0CFLR raised them from 0 or 1 to about 150. The 1 MB cart, the RTC and
  the CF card each raise them on some machines and not on others ([STEPS.md](logs/2026-11-24-buildup/STEPS.md)).
- **The base machine's one failure isn't of this kind for certain.** 0X failed once in four runs, on a sum, with no
  record of a wrong read. It still stands as "not shown clean".

### The explanation, as a hypothesis

One statement fits every result above, the scope's, the rig's and NT-A's:

> When the Alliance's outputs switch on into the ACE's bus, the current they draw disturbs the chip itself. If the
> disturbance is large enough, the chip takes it for a change at one of its inputs and reads its cells a second time.
> A whole second read is harmless: the byte is right, 13 ns late. A disturbance far too small does nothing. A miss
> is the case between, where the second read starts and doesn't finish, and one bit is left wrong until the address
> next changes.

- **Why one value at a time:** only the byte whose outputs make a disturbance right at that edge can miss. A byte
  that disturbs more reads twice, cleanly; one that disturbs less reads once. That is why `$DF`, with seven outputs
  rising, never missed on the machines where `$DB`, with six, missed 1,800 times a run.
- **What moves the edge** is everything that changes the disturbance or the chip's own threshold: the parts on
  D0–D7, the supply, the temperature, the byte, and the level at the input that takes the disturbance. The input
  isn't known. The two that the record points to are A0, which is low on every missed read and sits beside D0, and
  `/OE`, which has only just fallen when the outputs switch and whose pin took a scope probe as a change. None of
  these is a cause on its own, and no part is needed. Each can start the misses, stop them, or move them to another
  value.
- **Why the Hitachi never misses:** its outputs take three times as long to rise, so they disturb their own chip far
  less. **Why the patch and the rig are clean:** the RAM's pins drive a few picofarads. **Why chip swaps, gates,
  supplies and CPUs never settled anything:** each changed the margin a little, and the count answered by a factor
  of ten or a thousand either way.
- **What isn't shown:** that the chip reads a second time at all. The late reads and the fall-backs are what such a
  read would look like at the pins, and no sheet describes it. Which input takes the disturbance, and which of the
  bus's properties matters most (capacitance, the length of the stubs, the supply's return), aren't known either.

### The CF card and the 1 MB cart as suspects

- **Neither can be driving the bus.** The wrong level was a full 5.2 V at both pins in 17 of 17 misses caught on the
  probed bit, and the Hitachi, whose weaker outputs would lose such a fight sooner, never misses.
- **The CF card isn't selected on these reads.** By the netlist, its `/CS0` is IO4B, which U19 can pull low only
  with A15 high, and `/CS1` is held high by R1. `RB` does reach its `/IORD` on every read of anything. A True IDE
  card with both selects high must ignore it.
- **What the CF card adds:** one more pin on D0–D7, on A0–A2 and on `RB` and `WB`, at the end of J21's header and the
  CF socket; and a card that draws its current through J21 with no capacitor on the adapter. `RB` is the RAM's own
  `/OE`, and the RTC, the other part that raised the misses on the small machines, is on `RB` too. The SD Adapter
  puts one small buffer pin on the same lines and has four capacitors.
- **What the 1 MB cart adds:** two flash chips on D0–D7 where the 512 KB cart has one, at the end of J17. It isn't on
  `RB`.
- **So on paper both are loads that move the margin,** the card the more so. The record can't tell a load from a part
  that does something of its own, because every scope capture and the rig had the same parts fitted. The tests below
  can.

### The tests it calls for, none of them on an AC6502

Each has its reading fixed here, before it is run. They use the RAM rig of 2026-11-28, whose replay already reads
every value `$C0`–`$FE` back from `$3C`.

1. **The RAM alone, with a load.** The 2625 on the rig, with the same capacitor from each of D0–D7 to ground: none,
   then 22, 47, 100 and 150 pF, 30 minutes a step, and the count kept by value. *Predicted:* at one step or more the
   2625 misses, on one or two values, and the value differs between steps; the Hitachi is clean at every step. *If
   the 2625 is clean at every step,* capacitance alone doesn't set the margin, and steps 2 and 3 are run from the
   unloaded rig.
2. **The CF card as a load.** The ACE CF Adapter and its card on the rig: D0–D7, A0–A2, `RB`, `WB`, power and ground,
   with `/CS0` tied high. Then one group of lines at a time. Then the card's place taken by capacitors of the value
   measured at its pins. *Predicted:* the card changes the count or the value, through D0–D7 or `RB`, and the
   capacitors do the same. *If only the real card does it,* the card is doing something of its own, and its supply
   current is the next thing to look at.
3. **The CF card as a driver.** No RAM: the adapter and card powered, both selects high, `RB` pulsed at 2 MHz, each
   data line held at mid-rail through 10 kΩ, the scope on the lines. *Predicted:* no line is ever driven. *Any driven
   level* is a cause found.
4. **The 1 MB cart,** as in 2, with its select held off, against the 512 KB cart and against capacitors.
5. **The input.** At a failing step of test 1: the read moved from `$3C` to `$3D`, so that A0 is high (*predicted:*
   clean, as in the sweep); then 22 pF from the RAM's `/OE` pin to ground (*predicted:* the count or the value
   changes, as with the scope's probe on 2026-11-23). If neither changes anything, the input isn't A0 or `/OE`.
6. **The second read, on the scope.** At a failing step, D5 and D0 at the RAM's pins on reads of the missing value
   and of its neighbors in value. *Predicted:* the missing value's reads are mostly late; a value that disturbs more
   is late on every read and never misses; a value that disturbs less is never late.
7. **A cure without a buffer.** At a failing step, a 33 Ω resistor in series with each data pin. *Predicted:* clean.
   It would run an Alliance without the patch's 74HCT245.

### The test programs and tools

- **They can't invent a miss.** Three programs that share no code report the same misread: `romreads` under the BIOS,
  the build-up's checker, and the scope ROM, which has no BIOS, no serial port and no host. The scope saw the wrong
  level on the wire at both pins in 17 of 17 misses on the probed bit. Under the same programs, cables and host, the
  Hitachi read clean in every A/B/A and so did the Alliance on the patch. Each counter was proved with a build that
  plants a miss (`romreads`'s `FAKE`, the checker's inject builds, the rig's inject build), and the checker sums its
  own code and every line it prints.
- **What they do is repeat the one read that can miss:** a byte with five to seven bits set, read from zero page
  straight after a `$00`, about a million times a run for each value. One such read missed between once in 570
  (1,845 in 1,048,576) and less than once in a million. Ordinary programs make that read rarely and seldom on the
  value that is missing, which fits the fault never having been seen in normal use.

## Kept for later

None of these is scheduled. They are kept in case NT-A fails.

- **From the review of the theories:**
  - **NT-B:** PHI2 delayed into the rig's 74HC00, so that the address changes 5–25 ns after `RB` rises, as with a
    65C02 (hypothesis 3).
  - **NT-C:** the rig's RAM capacitor moved to the boards' layout, with a 40 mm ground return (hypothesis 2).
  - **H7 with a new target:** capacitance added to the rig's data pins until the 2625's 1 V-to-3 V rise reads about
    7.2 ns.
  - **H2(b):** `$3B` holding `$FF` on the rig, so the page byte's 1s don't switch up from 0.
  - **C2:** the RAM's supply current with the address still, then toggling, to see whether the chip does its work on
    address changes and idles in between.
  - **H8:** whether the fall-back follows the page read or the moment near a miss.
- **From the datasheet review, hypotheses H1–H8 and their tests:** H1, the output updated more than once after it
  turns on; H2, the current of the fast output edges (100 Ω in each data line, `$3B` = `$FF`, or 1 µF across the
  RAM's supply pins); H3, the address changing while `/CE` is low; H4, an input held low rising past 0.6 V; H5, the
  wrong bit set off by the outputs switching rather than by PHI2's edge (the one-wire fix on the rig); H6, the supply
  near the Alliance's 5.5 V maximum (the rig at 4.6 V); H7, the ACE's heavier data-line load; H8, the fall-back and the
  page. And three measurements: C1, `/OE`'s fall after PHI2 rises on the ACE; C2, as above; C3, the Hitachi's access
  time.
- **From the RAM rig's plan:** its runs T2 (the Hitachi), T3 (the 2625 again) and T4 (the 2303); the address
  question, A1 (the address lines probed at the RAM's pins), A2 (the address held still, every cycle a read of `$003C`)
  and A2b (`$003B` and `$003C` by turns), both built and proven ([`tools/ramrig/`](tools/ramrig/README.md)); and, only
  after a fail on the rig, the byte at `$3C` and `$3B`, 1 MHz, the one-wire fix on the RAM alone, the 74HCT00, and the
  shortest sequence that still fails.
- **RAMSOAK:** a soak ROM for U8 that tests the RAM unattended, with no BIOS and no host, and shows every miss on the
  VGA screen. Built and proven in the emulator, never burned ([`tools/ramsoak/`](tools/ramsoak/PROOF.md)).
- **The recommendations of 2026-11-27:** swaps under the frozen checker on 0CFR (the 74HCT00, the one-wire fix, 1 MHz,
  a second CPU, a second Alliance); a second soak ROM with a positive control and a Hitachi A/B/A; a failing cycle on
  the scope; the base machine under that soak; and cure candidates, chosen by what the scope shows.
