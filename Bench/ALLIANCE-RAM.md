# The Alliance RAM read fault

With an Alliance AS6C62256 in U7, the ACE's 32 KB RAM, and J1 at 2 MHz, the ACE now and then reads one bit of a byte
from that RAM wrong. This file says what the bench sessions of 2026-11-21 to 2026-11-28 found about it, what they ruled
out, what they didn't show, and where the work stopped. The fault was first seen at 2 MHz on 2026-11-10, before any of
this: [2MHZ.md](2MHZ.md). It ends with the next test, NT-A, and the tests kept for
later.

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
- **The cause isn't known.** The ACE now runs the Hitachi on a 74HC00 (owner, 2026-11-28). The next test puts the
  Alliance's data pins behind a buffer in U7's socket, to see whether the load on them is needed.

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
- **The failing bit follows the chip.** The 2303 failed on D5 (L1), D4 (L6), and D4 and D5 (L8). The 2625 failed on D0
  and D5 (L4, [L4b](logs/2026-11-27-scoperom/L4b/bench.md)). Most misreads are a 0 read as 1; the 2625's D0 reads a 1
  as 0.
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
  needed; the two haven't been reconciled.
- **The ruling (owner, 2026-12-09):** the patch stays for now, as a way to run an Alliance in the ACE: it runs the ACE at
  2 MHz and seems to do no harm, but the fault has no explanation yet. The investigation is on hold until the results
  so far are re-analysed and a hypothesis explains them on paper, with tests that reproduce each suspect in isolation,
  away from the AC6502, and tests that show the test programs and tools themselves can't be the cause.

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
