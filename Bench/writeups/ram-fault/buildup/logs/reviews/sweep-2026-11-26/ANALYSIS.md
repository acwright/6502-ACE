> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.
# The VCC sweep on 0CFR: what it shows

Claude's analysis, 2026-11-27, after the build-up closed (BUILDUP.md A24). The data are the 22 runs in `sweep.csv`
(rebuilt from the logs by `sweep.py`). A17 set the sweep up, A20 ran it, A21 says how a clean run reads, A22 fixed the
starts, and A23 was the positive control after the return.

## The answer

From 4.85 to 5.15 V at TP1–TP2, no level stops the fault: every one of those levels failed at least once. 4.75 V wasn't
seen to fail in four runs, which by A21 shows nothing on its own. The levels don't fail equally often, though, and the
difference doesn't run in voltage order. So the sweep doesn't show that VCC governs the fault, and it doesn't show
that it plays no part.

## Runs by level

| Level at TP1–TP2 | Runs failed | Visits, in order | Pages hit by ROMREADS |
|---|---|---|---|
| 5.15 V | 2 of 4 | fail, fail; then clean, clean (the return) | `$DB` |
| 5.05 V | 6 of 6 | fail, fail; fail, fail; fail, fail (A23's control) | `$CF`; `$CF $D7`; `$D7 $EB` |
| 4.95 V | 1 of 4 | clean, clean; then fail, clean | `$EB` |
| 4.85 V | 3 of 4 | fail, clean; then fail, fail | `$FD`; `$FD $E7` |
| 4.75 V | 0 of 4 | clean, clean; then clean, clean | none |

- **12 of 22 runs failed.** All 12 had ROMREADS mismatches, and 3 also had a single RMW mismatch, each a zero-page
  read-back with a 0 read as 1: D5 twice (`$DB` as `$FB`, `$DF` as `$FF`) and D7 once (`$7F` as `$FF`). No other
  section, no device section and no output line failed. NMIs were 0 and the CF card was ready in every run.
- **Seeds:** 7 of 11 seed-A runs failed, and 5 of 11 seed-B runs.

## Is the difference between levels more than chance?

**[inference]** If every run had the same chance of failing, about 12 in 22, fail fractions as uneven as these across
the five levels would come up about 1 time in 100. That figure comes from shuffling the 22 outcomes among the levels
200,000 times: p ≈ 0.010. Over the 16 runs started by power-on (A22) it's about 0.02.

Two cautions:
- **The test was chosen after seeing the data,** so the p is weaker than it looks.
- **The order isn't voltage order.** 5.05 V is the worst level (6 of 6), with 5.15 V (2 of 4) above it and 4.85 V (3
  of 4) below it. Only 4.75 V, the lowest level, has no fail.

The sweep visited each level at different times of the night. So a difference between levels can't be told apart
from anything else that changed between visits. The owner states that nothing on the bench was moved or changed during
the sweep.

A test of "the levels differ" would interleave two levels run by run, for example 5.05 V and 4.75 V alternated, with a
prediction fixed before it runs. Or it would take RAMSOAK's long soaks at fixed levels.

## How the runs started

- **Runs 1–6** (5.15 V, 5.05 V and 4.95 V's first visit) started in several ways: the loader already waiting, J18 when
  told, and one power-on start.
- **Runs 7–22** all started by power-on, with the runner waiting (A22). Power-on starts failed at 5.05 V (6 of 6) and
  4.85 V (3 of 4), and were clean at 4.75 V and on the 5.15 V return. So the start method doesn't decide whether a run
  fails. The starts review (`logs/reviews/starts-2026-11-26/`) found failing runs after every start method.

## The supply readings

The supply's display read 0.22 to 0.24 V above TP1–TP2 at every level, through J19 and its leads. During runs,
TP1–TP2 sagged 0.01 to 0.04 V below the set level, and every step ended within A17's 0.05 V rule. The owner states
that the leads, the board and the desk weren't touched. The draw fell with VCC, from 0.096–0.101 A at 5.15 V to
0.090 A at 4.75 V. At 4.75 V the runs ran at 4.71–4.74 V, so U1 (W65C02S), U4 (R6551AP) and X1 (the 16 MHz can) were
0.01–0.04 V under their rated 4.75 V minimum.

## The misses' shape

- **ROMREADS, the usual shape:** the pointer's page byte is read with D5, D4 or D3 set, so the CPU reads another
  page: `$DB` read as `$FB`, `$CF` as `$EF` (or as `$FF`, D4 and D5, which returns page `$FF`'s fill byte `$FE`),
  `$D7` as `$F7` (or `$FF`, D3 and D5), `$EB` as `$FB`. *Corrected 2026-11-27 from the whole-record review: an earlier
  version read the `$FE` values as D0 read as 0.*
- **Page `$FD`:** read as `$FC`, D0 1 read as 0 (or A8 1 read as 0; the cart's page `$FC` is filled with `$FC`, so the
  two can't be told apart). D4 and D5 are already 1 in `$FD`, so the usual shape can't show there.
- **In about half the records** the first and third reads both match the image, so it was the compare's read between
  them that was wrong. Its value isn't recorded.

**A pattern that failed its test:** before A23's run A printed its records, the misses were predicted to land on the
5.05 V pages seen before (`$CF`, `$D7`). Two of its five landed on `$EB`, so the idea that each level has its own page
is dropped (BUILDUP.md, the notes under A23).

## What's left open

- **Whether VCC matters below 4.85 V.** 4.75 V: 0 of 4, run under the CPU's, the ACIA's and the can's rating.
- **Whether the levels differ for a reason.** This needs an interleaved test with a prediction fixed before it runs.
- **The build-up's question 3** (A24): which core part decides it, the RAM chip, U14 or the CPU, on the base machine.
