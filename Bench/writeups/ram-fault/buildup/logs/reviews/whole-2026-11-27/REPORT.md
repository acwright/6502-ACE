> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.
# The ACE read fault: a review of the whole record (2026-11-27)

This is an independent re-analysis of every recorded run of the intermittent read fault on the owner's ACE (Rev 1.0 with the RAM Patch). It covers P11 (2026-11-09) to the build-up's close (BUILDUP.md A24, 2026-11-27 05:45 UTC). It is written from the raw files: the machine's own bytes in every `raw.txt`, the archive's logs, the images and the checker's source.

**Tags.** **[record]** means checked in the named file by this review. **[inference]** means reasoned from the record. **[unverified]** means taken from a source this review didn't check.

**The owner's rules are followed throughout.**
- Each run is read as clean or fail. Counts are described, never used to conclude across a change.
- A clean run means only that the fault didn't show in that run (A21).
- Nothing rests on time of day, warmth, power cycling or handling.
- Every new pattern is an observation with its own test, fixed before it runs.
- The "fixed page per VCC level" idea (A23's note) failed its test and isn't revived.

## 1. New findings, in order of importance

### F1. One byte value at a time carries the fault; which one persists across many changes, then moves

**What the record shows [record, `bu2_runs.csv`, built from every `raw.txt`].**

ROMREADS reads the pointer byte for each page `$C0`–`$FF` 1,048,576 times a run. In every failing run with more than five records, one page holds at least 52% of them; the lowest is −1C 11-25 14:15 B. Most runs put 95–100% on one page.

In the 21 step closes where both runs kept records, runs A and B have the same dominant page in 20. The exception is −1C 14:01/14:15 on 11-25: `$CF` 374 of 400, then `$D7` 207 against `$CF` 192.

| Era (UTC) | Dominant page (read as) | Runs with records | What changed inside the era |
|---|---|---|---|
| 11-24 15:11–15:25 | `$D7` (`$F7`), some `$EB` | 2 | – |
| 11-24 16:41–18:57 | `$EB` (`$FB`), some `$D7` | 4 | The Hitachi in and out twice; the CF card out and in |
| 11-24 22:02 – 11-25 14:15 | `$D7` with `$CF` (`$CF` leads at 14:01) | 6 | The banked group out and in; the overnight break |
| **11-25 14:31 – 11-26 15:16** | **`$DB` (`$FB`): 4,941 of 5,036 records** | 28 (26 led by `$DB`) | U15 out at its start, then: the latches out and in; the 512 KB cart twice; the talkers out and a fresh U20; the listeners and U18 in and out; the Hitachi in and out; the CF card out and in; **the cart out (0CFRX, BIOS ROM)**; U18 out; an overnight break; the bench supply at 5.15 V |
| 11-26 15:39–15:53 | `$CF` (400/400, 400/400) | 2 | 5.05 V on the bench |
| 11-26 16:40–16:56 | `$D7` (399/400, 393/400) | 2 | The same 5.05 V, after the 4.95 V runs |
| 11-27 01:46 | `$EB` (2/2) | 1 | 4.95 V |
| 11-27 02:21–03:45 | `$FD` (`$FC`) | 3 | 4.85 V, then 4.75 V, then 4.85 V |
| 11-27 05:08–05:28 | `$D7`, some `$EB` | 2 | 5.05 V |

**The `$DB` era.**
- It lasted about 25 hours and 58 valid runs, through at least 15 power-off changes and an overnight break.
- It held with no cart: all 30 of 0CFRX's records are `$DB` read as `$FB` against the BIOS. So neither the cart's contents nor any one part removed in that era sets the page.

**The page also changes with nothing touched.** At 5.05 V, 0CFR led with `$CF` at 15:39/15:53 and with `$D7` at 16:40/16:56. Only the supply level and power-ons changed in between.

**The archive shows the same two behaviours** [record, `archive/archive_runs.csv`; spot-checked in the logs named].
- **It persists.** On 2026-11-10, all 20 nonzero ACE `romreads` runs without a cart put 100% of their misses on `$DF`. That held through RAM and U14 swaps, a BIOS change, the VGA cable in and out, and power cycles.
- **It drifts.** On 2026-11-11, across 16 hands-off `step4d` runs at 1 MHz (11:18 to 11:37):
  - misses on `$CF` through `$3B` fell from 1,080 to 756;
  - misses on `$D7` through `$3B` rose from 54 to 1,512;
  - the total rose from 1,134 to 2,298.
- **The cleaned-cart series that afternoon did the same:** `$CF` from 977 to 407, `$D7` from 39 to 1,930.
- **The pointer's cell matters too, and that ranking moves.** On 11-10 the `$9B` cell led for `$CF` (70–77% of 15 S0 runs). On 11-11 the `$3B` cell led, and `$9B` stayed at or under 1.3%.

**What it means [inference].**
- Some state of the machine picks which byte value misreads. It persists across part changes and drifts by itself.
- A clean ROMREADS run may be blind rather than lucky. ROMREADS shows only pointer values in `$C0`–`$FF` whose flipping bit is 0.
  - In 0CFR495's failing run, RMW misread `$7F`, which ROMREADS never puts on the bus as a pointer.
  - This bears on the 4.75 V clean pairs and the 5.15 V return. A21 already reads those as "not seen"; this is one more reason.
- "The failing bit follows the RAM chip" is confounded (C3).

**Test T1, fixed before it runs.**
- **The program.** A reader that runs from RAM and reads a zero-page pointer byte holding each of the 256 values in turn.
  - Each pointer read follows a read of `$00`.
  - The next cycle reads a RAM page filled with its own page number, so every misread decodes.
  - It counts misses per value.
- **The procedure.** On 0CFR with the brick: six consecutive 13-minute runs, a power-off and on, then six more. Nothing else is touched.
- **Prediction 1.** The most-missed value is the same in at least 5 runs of each block of 6. If it differs in 3 or more runs of a block, the observation fails.
- **Prediction 2.** At least one run's leading value is one ROMREADS can't show. If every leader is ROMREADS-visible, that part fails.

### F2. Every RAM-data miss was a zero-page read-back with `$00` on the bus before it

**What the record shows [record, `bu2_records.csv`].** Each miss's context was checked against the replay in `simulate_bu2.py`. The replay matches the oracle's sums exactly for sections 3, 5, 6, 7 and 8, for both seeds. It matched each of the 11 records to the operation the checker made at that pass, address and value.

**The 11 misses.** There are 10 in RMW and 1 in WRITE (0CFLR 11-25 23:34 B). In each, the cell held the right value and the read-back was wrong.
- **The cells.** All are zero page: `$0054`, `$0062`, `$0099`, `$0008`, `$0072`, `$0076` (twice), `$0015`, `$0036` (twice) and `$0098`.
- **The read.** All were read back by `lda (PTR)` with PTR at `$F8`, so the byte just before the target is `$00F9`, which holds `$00`.
- **The values.** Each is a single 0 read as 1:

  | Value | Read as | Bit | Misses |
  |---|---|---|---|
  | `$D7` | `$F7` | D5 | 5 |
  | `$DB` | `$FB` | D5 | 3 (one of them the WRITE) |
  | `$DF` | `$FF` | D5 | 2 |
  | `$7F` | `$FF` | D7 | 1 |

**Two more WRITE misses are known only from their sums.** They are −1C 11-24 23:54 A and 11-25 00:08 B; their records fell past the 400-record limit. Each sum's A half is up `$20`, so each was also D5 0→1. Their addresses are unknown.

**Absolute read-backs of the same values never failed, with more chances.**
- Per run, read-backs of the four failing values number 3,876 in zero page against 4,529 at `$6000`–`$7FFF` (seed A; seed B within 1%). For `$D7` in RMW alone, it is 499 against 533.
- Both are the same `lda (PTR)`. Only PTR's high byte (`$00` against `$60`–`$7F`) and the target's address differ.
- [inference] With equal odds, all 11 would land in zero page about 2 times in 10,000.

**In all 11, the next cycle was a RAM opcode fetch (`sta V1`).** Two other misses also had RAM next:
- **The STACK miss**, −1C 11-24 15:25 B: a PLY read `$DF` as `$FE`, then TYA came next.
- **The PTR-ROM miss**, 0CFRXNC 11-26 04:49 B: the pointer's low byte `$EF` was read as `$FF` on the second read, and the next cycle read the high byte from RAM.

**The same value, the same run, very different odds.**
- **0CFRX 04:08 A:** `$D7` missed 2 times in 499 zero-page read-backs, and 0 times in 1,048,576 ROMREADS pointer reads. ROMREADS missed `$DB` instead, 26 times.
- **0CFRXNC 04:36 A:** the same, `$D7` twice in 499 and 0 in ROMREADS.

**What is old and what is new.**
- **Already noted:** RAMSOAK.md ("a pattern, not a finding") and GATESIM.md note the zero-page read-backs and the opcode fetch after them.
- **New here:**
  - the value-matched denominators;
  - the same-run comparison with ROMREADS;
  - the two WRITE misses decoded from their sums;
  - the PTR-ROM low-byte miss as a third RAM-then-RAM case.

**What it contradicts [record].** BUILDUP.md says "the end of a read from main RAM whose next cycle goes to ROM, the cart or IO". DESIGN.md says "every failure so far has had that shape", and SCOPE.md's evaluation agrees. In fact 13 misses with known context had a RAM cycle next, and so did the 0X STACK-sum failure if STEPS.md's reading of it is right.

**Test T2, fixed before it runs.** One loop, running from RAM, reads back a just-stored value V through `lda (ptr)` three ways:
- **(a)** with the target in zero page;
- **(b)** with the target at `$6000`–`$7FFF`;
- **(c)** with the target at `$6000`–`$7FFF` but `$00` read just before it, for example a PLA whose dummy-read slot holds `$00`.

V cycles through all 256 values, the same number of times each way.
- **Prediction.** On the Alliance with the brick, (a) misses at least 5 times as often as (b), over a run with at least 10 misses. If (b) misses as often as (a), the observation fails.
- **What (c) decides.** If (c) behaves like (a), the bus history decides. If it behaves like (b), the address does.

### F3. Reads through the `$F8`/`$F9` pointer fail far more often per read than ROMREADS's `$3B`/`$3C`

**What the record shows [record].** The M line's ROM sums use ROMREADS's exact shape: `lda (PTR),y`, with the low byte `$00` read just before the page. But PTR is at `$F8`/`$F9`. The two sums make 512 reads of each pointer value a run; ROMREADS makes 1,048,576.

**The sums were wrong in 7 runs, 9 readings in all:**

| Run | Wrong readings | ROMREADS misses in the same run |
|---|---|---|
| 0CFLR 11-25 21:49 B | `A216` | **0** |
| 0CFLR 11-25 23:20 A | `A1F3` | **0** |
| 0CFR 11-25 23:57 A | `A1D3` | 141 |
| 0CFR 11-26 01:40 B | `A22F`, then `A205` | 108 before the power-off |
| 0CFR 11-26 03:38 A | `A23C` | 153 |
| 0CFR515 11-26 15:02 A | `A2CF` | 2 |
| 0CFR515 11-26 15:16 B | `A208`, then `A288` | 5 |

- **Every wrong reading is above the image's `A1A8`.**
- **[inference]** In the two 0CFLR runs, a loop with 2,048 times fewer reads per page missed at least once while ROMREADS missed none.
- **The RMW and WRITE read-backs of F2 also go through `$F8`/`$F9`.** The sections that use random pointer cells (PTR-ROM, PTR-RAM, OPND-ROM, OPND-RAM) had 2 misses in 108 runs, with 1 record kept, against 3.1 million chances a run.
- **Where the wrong sums came.** All 7 came in F1's `$DB` era, on the small machines with the 1 MB cart, the CF card and U18 (0CFLR, 0CFR, 0CFR515): 7 of 20 runs there. There were none in the 12 −1C runs, the 10 −1L runs, or any bench run below 5.15 V.
- **What can't be told.** A wrong sum has dozens of single-event explanations, so it can't be decoded to a page. Nor can it say whether the cell or the run's start is the variable.

**Test T3, fixed before it runs.** ROMREADS's loop, byte for byte, is run twice per page, alternating page by page through the run: once with the pointer at `$3B`/`$3C` and once at `$F8`/`$F9`. The archive's `$9B`/`$9C` cell can be added.
- **Prediction 1.** The `$F8`/`$F9` copy misses at least 10 times as often, over two runs. If the two copies are within a factor of 3, the observation fails.
- **Prediction 2.** The sums are also repeated at each run's end. If wrong sums come only at the start (at least 3 against 0), the start is the variable, not the cell.

### F4. The bit record, corrected

**What the record shows [record, `bu2_records.csv`].** Each record was decoded against the image its run used: BIOS 2.2.0, or the cart view as `bu.mjs` builds it. All 5,196 first-read ROMREADS misses decode as a latched pointer byte:

| Pointer byte | Read as | Bits | Records |
|---|---|---|---|
| `$DB` | `$FB` | D5 0→1 | 2,187 |
| `$D7` | `$F7` | D5 0→1 | 1,338 |
| `$CF` | `$EF` | D5 0→1 | 492 |
| `$EB` | `$FB` | D4 0→1 | 442 |
| `$CF` | `$FF` | D4 and D5 0→1 | 416 |
| `$FD` | `$FC` | D0 1→0 | 298 |
| `$D7` | `$FF` | D3 and D5 0→1 | 22 |
| `$E3` | `$F3` | D4 0→1 | 1 |

**The bits follow an order.**
- D4 rose alone only where D5 was already 1 (`$EB`, `$E3`).
- On `$CF`, where both D4 and D5 are 0, D4 rose only with D5: 416 times with it, and 0 of 908 alone.
- D3 rose only with D5, and only on `$D7`.
- D2, D1 and D0 never rose, though `$DB`, `$EB`, `$E3` and `$FD` offer a 0 there.
- [inference] A disturbance centred on D5 and spreading to D4 and D3 would leave that order.

**The `$FE` misreads were misread.** A `$FE` read on page `$CF` or `$D7` is a read of page `$FF`, which the cart fills with `$FE`. It is two bits rising, not "D0 read as 0". That corrects:
- STEPS.md's 0CFR485 row;
- the sweep's `ANALYSIS.md` ("`$CF` as … `$FE`");
- GATESIM's `records-tally.txt`, which tallies these as XOR `$31`. Its "`$DB` read `$00`" lines are no-cart records decoded against the cart view; against the BIOS they are `$DB`→`$FB`.

So the only 1→0 misreads in the build-up are the 298 on `$FD`, all in the three 4.85 V runs. They can't be told from a D0 1→0 on the cart's data read, because page `$FD` holds `$FD`.

**The compare read.** 5,630 of the 10,834 records are compare-read misses, whose value isn't kept. The summaries call them "unexplained".

**The third read.** It was also wrong in 18 records, against about 10 expected for independent misses at each run's average rate. In 8 of the 18 it repeated the first read's wrong value.

**The archive adds two other shapes** [record per the archive table, not re-decoded here]:
- `$D7` read as `$F6`, D5 up and D0 down: 190 records on 2026-11-23, at 2 MHz with the `63ANVHK` in U14.
- D2 0→1 on the KIM: 98 records.

**Test T4, from T1's data.**
- **Prediction 1.** D2–D0 never rise: at most 1 such miss per 100 D5 misses.
- **Prediction 2.** No lone D4 rise on a value whose D5 is 0: fewer than 5.
- Either limit broken, and the observation fails.

### F5. The rate swings up to 27 times within single untouched runs

**What the record shows [record, the P lines in each `raw.txt`].** A steady run of about 100 misses per 128-pass block varies about 1.5 times between its blocks; −1L 14:31 A, for example, ran 95–141. Other runs swing much further:

| Run | Misses per 128-pass block |
|---|---|
| 0CFR505 11-26 16:56 B | 5, 6, 17, 30, 34, 31, 11, 14, 34, 116, 137, … |
| −1C 11-25 14:01 A (the first run after the overnight break) | 2, 1, 9, 15, 32, 59, …, rising to 99 |
| 0CFR505 11-27 05:28 B | 11, 2, 3, 1, 0, 1, 4, 16, 21, … |
| 0CFR485 11-27 02:21 A | 16 misses in passes 129–384, then 2 in the other 1,664 passes |

Nothing was touched during any of these runs (owner, A23).

**What it means [inference].**
- Something varies on a scale of minutes, inside single runs.
- Comparing counts between runs would be unsound even with no change between them, which supports A4's rule.
- How early a run first misses says nothing about a clean run's chance.
- No cause is proposed; the record holds no test of one.

**Test T5, fixed before it runs.** Log one named quantity once a minute beside the 128-pass counts, over two runs: VCC at TP1–TP2, or RB's delay after PHI2 as in SCOPE.md result 13.
- **Prediction.** Swings of more than 3 times line up with changes in the quantity larger than its noise.
- **Fail.** If the rate swings more than 3 times while the quantity stays within its noise, that quantity is excluded.

### F6. The archive: 1 MHz failures, a contradicted P11 fact, an undocumented one-wire-fix run

[record per the archive table, spot-checked as noted]

**70 ACE runs at 1 MHz had misses**, from 11-09 to 11-21, every one with a cart in.
- 11-21 with the 74HCT00 in U14: 2,271, 1,467, 1,415, 2,865, 668 and 1,628.
- The 16 hands-off runs of 11-11, also with the HCT: 1,134 to 2,298. Spot-checked.
- No 1 MHz ACE run without a cart missed.
- So A21's "Not shown at all: anything at 1 MHz" is true only of the build-up.

**PLAN.md P11** still lists a 74HCT00 in U14 as a cure among its "facts still in use". The 11-21 runs, and SCOPE result 6 (4 misses with the HCT at 2 MHz), contradict it.

**The 07:27 one-wire-fix soak** (`archive/p11/cart-reads/logs/soak-2026-11-23T07-27-31-ACE-VOID_no_CF_card-bench-5V12-one-wire-fix/`) is filed as void.
- Its `SOAK.md` lists only one clean `writecheck`.
- But its `serial.raw` holds a full `step4d`: 15 passes, 343 failures (CF@`$3B` 113, CF@`$9B` 230). Checked by this review.
- P18-SOAK.md says this round "found no CF card and was stopped", and that the wire "cures the fault in the worst case found".
- The folder's name and the runner log say "one-wire fix", but whether the clip was on U14 pin 6 at the time is [unverified].
- If it was, this is the only failing run with the one-wire fix on record. The owner should confirm.

### F7. Null results that bear on the rules [record]

**Seeds.** Of 102 valid Alliance runs, seed A failed 28 and was clean 23; seed B failed 29 and was clean 22.
- In closes where only one run failed, run A failed alone 3 times: L2's rerun, 0CFR495 again, and 0CFR485's first visit.
- Run B failed alone 4 times: L2's first failing close, 0CFLR's first close, 0CFRNC and 0X.

**Starts.** Failures followed every start method. Power-on starts failed 8 times and were clean 9 times.

**NMIs and CF not ready.** Both were 0 in all 108 runs, including the 98 with the CF card in.

**FLOW-ROM.**
- It kept 0 records in 108 runs.
- One run crashed in it: 0CFR 11-26 14:30 A, in pass 238, after 74 misses by pass 128. The loader's banner followed.
- Those 74 misses printed no records, so their pages are unknown.

**Devices.** One VDP miss, −1C 11-24 15:25 B: `$F1` read as `$70`, with the re-read `$B9` also wrong. It is several bits both ways, unlike every core miss.

## 2. The tables

All are in this folder, made by the scripts beside them:

| File | What it holds | Rows |
|---|---|---|
| `bu2_runs.csv` | One row per BU2 run folder: times, the full configuration, VCC, close and verdict, start method, HW expected and reported, counts by section, sum failures, the M line, pages, first-read/compare/re-read splits, latched values, first-miss pass, per-128-pass counts, NMIs, CF not ready, damaged lines, NAKs | 113 |
| `bu2_records.csv` | Every R record, decoded against the right image | 10,848 |
| `all_runs.csv` | The BU2 rows and the archive rows in one schema | 721 |
| `archive/archive_runs.csv`, `archive/archive_pages.csv` | The archive runs, with where each configuration came from | 608 |
| `sim_exposures.csv` | Per seed: how often each value is read with each byte before it, by read kind | 215,757 |

**Rebuild** with `parse_bu2.py`, then `build_table.py`, then `simulate_bu2.py`, and `archive/build_archive.py`, each run as `python3 -I`. None of them touches hardware.

**Checks of the tables [record].**
- My configuration map gives the `HW_PRESENT` the BIOS reported in all 108 runs.
- My parse agrees with `summary.json` on every run's totals, sections, records and verdicts.
- No completed run has a damaged line. The 13 bad lines, in 0CFR 01:40 B and 14:30 A, all come after the stop and are the loader's banners.

**Runs not placed.**
- **BU2: five folders have no output.** Three heard nothing (−1H 11-24 16:05, −1C 18:47 and −1C 22:15), one had U20 in backwards (0CFLT 11-25 18:49), and one had its upload refused (0CFR 11-26 02:38).
- **The archive** [per the subagent]:
  - 6 runs can't be placed: ace-ram-patch, 11-03, whose logs hold only a banner and the HW byte.
  - 94 are placed only partly: 70 don't say which CF card was in after 11-10 18:54, and 16 don't say what was in U7.
  - 24 more rows aren't hardware runs: 15 emulator runs, 4 Helper verifies and 5 runner errors.

## 3. The analysis by question

**3.1 The shape of each miss.**
- **ROMREADS: 10,834 records in 50 runs.** The byte before is always the `$00` at `$3B`, and the next cycle is ROM or the cart.
- **RAM data:** F2.
- **STACK** (pass 1342, round 7, slot 8): `$DF` pushed and pulled as `$FE`. Its neighbouring slots held `$90` and `$08`, so it isn't a stack-address error. The byte before was the dummy read of `$08`.
- **PTR-ROM:** F2. The PTR-ROM miss in 0CFR512 A has no record, but its sum is right, so it too was the second read [inference].
- **0X 13:59 B's STACK sum:** `FBAC` against `FAAC`, B up 1 and A unchanged. A `CLC` fetched as `SEC` explains it, as STEPS.md says; so does `SumB` read with D0 as 1. The record can't choose.
- **The RMW sums** match their records exactly.

**3.2 Where in a run the misses come.**
- Busy runs miss within passes 1–5. Runs with five or fewer misses first miss between pass 119 and pass 1,753.
- The rate changes within runs (F5).
- There is no clustering at the scale of a few cycles beyond what the rate gives.
- The very start of a run, the M line, failed 7 times (F3).

**3.3 Seed A against seed B; run A against run B.** No difference (F7). The page agrees within pairs (F1). ROMREADS, which carries 99.4% of the misses, is the same under both seeds.

**3.4 Pages and addresses.** See F1. In seed A the `$D7` zero-page read-backs fall on only 36 cells:
- `$0036`, `$0076`, `$0054`, `$005C` and `$007A` take about 26 each, half of them from one recurring TSB with `$56`.
- All 5 seed-A `$D7` misses fell on three of those cells.
- So this record can't separate the cell from the operation and the value; T2 can.

**3.5 Misses with no explanation.** None remain: every record decodes.
- What the summaries call "unexplained" is the compare read, whose value isn't kept.
- The open cases are the VDP record and the 0X STACK sum.

**3.6 Failures that aren't mismatch records.**

| Kind | Runs |
|---|---|
| ROM sums wrong | 7 |
| A section's sum alone | 1 |
| Crash in FLOW-ROM | 1 |
| Cut short by the owner's power-off | 1 |
| Damaged output | 0 |
| BRK | 0 |

**3.7 NMIs and the CF card.** All zero (F7).

**3.8 Recorded, never analysed.**
- The loader sent 1–2 NAKs after the end mark in every cart run.
- The crash's tail ends in two CAN bytes and a second loader banner.
- The per-128-pass counts: F5.
- The M line: F3.

## 4. Contradictions between documents

| # | Contradiction | Status |
|---|---|---|
| C1 | "The next cycle goes to ROM, the cart or IO" (BUILDUP.md, DESIGN.md, SCOPE.md) against 13 RAM-then-RAM misses. GATESIM and the RAM Read Hold doc already flag it; the doc's "two of 9,022" predates 11 of the 13 | [record] |
| C2 | "`$FE` … D0 read as 0" (STEPS.md 0CFR485 rows, the sweep's ANALYSIS.md, GATESIM's tally) against page `$FF`'s `$FE` fill, which makes it two bits rising | [record] |
| C3 | "The failing bit follows the RAM chip" against the 2303 failing on D5, D4, D3, D7 and D0 by value, with the value moving. The KIM's "D4 with the 2303" rests on one run (10 on `$E5`); the next run read 0 | facts [record], confound [inference] |
| C4 | PLAN.md P11's "74HCT00 … cures it" against 11-21 (HCT, 1 MHz, failures) and SCOPE result 6 | [record] |
| C5 | A21's "Not shown at all: anything at 1 MHz" against 70 archive runs at 1 MHz with misses | [record] |
| C6 | P18-SOAK's 07:27 "found no CF card and was stopped" and "the wire cures the fault" against the 343 failures in its `serial.raw` | bytes [record], configuration [unverified] |
| C7 | −1C described as "D5/D4" in STEPS.md and A2, though the same runs hold D3+D5 and D4+D5 misses | [record] |
| C8 | The "needed" findings in A6, A10, A13 and A16, later reread by A20 and A21 (a removal also switched off that part's section); both versions stand in BUILDUP.md | [record] |
| C9 | The subagent's archive list: STABILITY.md's "5 records" (4 in the log); CART-READS.md's "75 at `$CF`" (162); "pass 8, ~1,330" (9 passes, 1,345); an unmentioned 11-21 as-built run that read 0 for 9 passes; "19–36 a run" (the runs were 35, 23, 24, 21, 19, 21) | per the subagent; only C6's file was checked here |

## 5. Data gaps

- **No base machine with the Hitachi.** The Hitachi's 6 clean runs were all on bigger machines.
- **No BU2 swap of U14 or the CPU.**
- **No BU2 run at 1 MHz**, and no 1 MHz failure on record without a cart.
- **No BU2 run with the one-wire fix.**
- **Lost values.** The compare read's value is never kept: 52% of the ROMREADS records. 21 runs hit the 400-record limit, which lost two WRITE records and one PTR-ROM record.
- **No per-value test of all 256 values**, so a weak value outside ROMREADS's reach is invisible (F1).
- **`$FD`'s misses can't be split** between the RAM's pointer read and the cart's data read.
- **No measurement inside a run.** VCC is read only at a step's start and end. Nothing else physical is logged, so no hidden-variable test can be run from the record.
- **The crash run left little.** Its 74 misses have no records, and its crash address is unknown.
- **No scope capture of a failing cycle.**
- **Start methods come from the starts review**, up to 11-26 16:40, and from A22 after; the session transcripts weren't read.

## 6. The tests together

| Test | Question | Prediction that can fail |
|---|---|---|
| T1 | Does one value carry the fault at a time, and does it persist untouched? | The leader repeats in at least 5 of 6 consecutive runs, and at least one leader is a value ROMREADS can't show |
| T2 | Is it zero page, or the `$00` before? | Zero-page read-backs miss at least 5 times as often as absolute; the `$00`-before variant sides with one of them |
| T3 | Does the `$F8`/`$F9` cell miss more than `$3B`/`$3C`? | At least 10 times as often; otherwise the wrong sums come only at the start (at least 3 against 0) |
| T4 | Is the bit order fixed? | No D2–D0 rise (at most 1 per 100 D5); fewer than 5 lone D4 rises on values whose D5 is 0 |
| T5 | Does a logged quantity track the swings? | Swings of more than 3 times line up with it, or it is excluded |

**Before T1–T3: an emulator proof.** Each needs a new program, proved by fault injection as the checker was, and a Hitachi leg.

**RAMSOAK as planned already does part of T1 and T2.** Its ZPREAD reads every value through `lda ($F8)` with `$00` before. Three additions would let one soak answer T1–T3:
- counts per value;
- an absolute read-back;
- a ROMREADS copy with its pointer at `$F8`/`$F9`.

## 7. What this review read

- **Read in full:**
  - BUILDUP.md, STEPS.md, `checker/DESIGN.md` and `checker.asm`;
  - all 113 run folders and the 54 close files;
  - RAMSOAK.md;
  - the starts review's method, the sweep's ANALYSIS.md and `gatesim/records-tally.txt`.
- **Read in part:**
  - `bu.mjs`;
  - SCOPE.md: result 13 and the *Evaluation*;
  - GATESIM.md;
  - PLAN.md: P11 and the head of P18;
  - the RTC review;
  - P18-SOAK.md and CART-READS-2026-11-21.md.
- **The archive** was parsed by a subagent. Three of its claims were spot-checked in the raw files: the 11-10 `$DF` runs, the 11-11 drift and the 07:27 `serial.raw`.
- **Not read:**
  - the 6502-ACE repo, so SCOPE's layout facts are [unverified];
  - the cart and U8 verify files, so STEPS.md's verifications are taken as stated;
  - the ratings notes;
  - the session transcripts.
- **The RAM Read Hold doc** was searched twice, as background only.

---
Written by an independent review agent, 2026-11-27; saved by Claude from its reply, unchanged.
