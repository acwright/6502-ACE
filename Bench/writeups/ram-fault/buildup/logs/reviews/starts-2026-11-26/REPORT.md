> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.
# How runs were started, against clean and fail

A read-only review, 2026-11-26, of every run folder in `buildup/logs/` that has a `summary.json`: 93 runs, from step
−1 (2026-11-24 14:18 UTC) to `0cfr505` run A (11-26 16:40). All 93 are valid: 43 clean, 50 fail. Later runs aren't
counted. Five folders have no summary and are uncounted attempts:
- three that heard nothing for 10 minutes: `-1h` 11-24 16:05, `-1c` 18:47 and `-1c` 22:15;
- `0cflt` 11-25 18:49, with U20 in backwards;
- `0cfr` 11-26 02:38, whose upload failed ("XMODEM block 3 refused ten times").

Each run's data is in `runs.csv`. All times are UTC. (Written by an agent; saved by Claude from its reply, unchanged
in substance.)

## The method

**Two times come from the files, so they are measured, not estimated:**
- The runner's start is the folder's stamp, the same as `started` in `summary.json`.
- The checker's start is the creation time of `progress.json`. `bu.mjs run` creates that file on the first pass of
  its run loop, which begins once the upload has finished (with the cart) or once `RUN` is typed (without it).

The gap between the two times, `runner_to_checker_s`, sorts the runs:
- 4.0–4.5 s in 57 cart runs: the loader was already sending NAKs, and the upload took about 4 s.
- 8.5 s in all 10 no-cart runs: the runner's fixed sequence of LOAD, upload and RUN.
- 19–562 s in 26 cart runs: the runner waited, with nothing from the ACE, until a reset or a power-on.

**What started the loader or BASIC** comes from the owner's messages and Claude's requests in the three bench
transcripts (sessions `0666fb1a`, `8a937f66` and `8d85b039`), and from the start notes in STEPS.md. The transcripts
and the log files are timed by the same Mac's clock.

**The start methods** (`start_method`; `start_detail` says more):
1. **Power-on start:** the runner was waiting, then the power came on.
2. **J18 while the runner waited:** the ACE was silent, and the owner pressed J18 on Claude's request, on the voice
   prompt, or by A20's rule.
3. **Loader already waiting:** the runner took a NAK at once. By what started the loader:
   - **3a:** the owner's power-on and J18, before the runner started;
   - **3b:** the end of the previous run, with no reset;
   - **3c:** the loader's restart after the previous run crashed (one run);
   - **3d:** a J18 press made just before the runner started (two runs).
4. **No cart:** BASIC was at its prompt.
5. **Unknown:** no run was left unclassified.

**The time from the last reset to the checker's start** (`est_seconds_...`, with hard bounds in `est_bounds_s`):
- **Methods 1 and 2:** the press came after the request, and at least about 4 s before the checker began, because the
  upload takes that long. In 22 of the 24 method-2 runs the owner's report of the press reached the transcript within
  5 s of the checker's start. So the press came about 4–10 s before the checker began; the estimate is 6 s for method
  2 and 5 s for method 1 (an inference from the report times and the upload time). The two exceptions have no
  estimate (see the last section).
- **Methods 3a and 4, run A:** the reset came after the previous run ended (or after the cart left the Flash Helper),
  and before the owner's message saying it was done. That gives bounds only; a single figure is given only where the
  bounds are narrow.
- **Methods 3b and 4, run B:** the time is counted back to the reset that started run A. `loader_or_basic_waiting_s`
  is measured from the end of the previous run.

**Confidence** is high where the files and a quoted message agree, medium where the method is clear but the time is
only bounded, and low where the bounds span many minutes or the record has a gap it doesn't explain.

## Results by start method, across all steps

| Start method | Runs | Clean | Fail |
|---|---|---|---|
| 1 Power-on start | 2 | 1 | 1 |
| 2 J18 while the runner waited | 24 | 9 | 15 |
| 3 Loader already waiting | 57 | 28 | 29 |
|   3a: since the owner's power-on and J18 | 36 | 19 | 17 |
|   3b: since the end of the previous run | 18 | 8 | 10 |
|   3c: since a restart after a crash | 1 | 0 | 1 |
|   3d: since a J18 just before the runner | 2 | 1 | 1 |
| 4 No cart | 10 | 5 | 5 |
| All | 93 | 43 | 50 |

This table mixes machines that never failed with machines that always did, so it isn't a fair comparison. The methods
are also tied to the seed and to the run's place in its step: every 3a run and both method-1 runs are run As; 21 of
the 24 method-2 runs and 17 of the 18 3b runs are run Bs. Any difference between methods here is also a difference
between seeds A and B, and between the first and second run after a change.

## Within steps that used more than one method

Each cell gives clean / fail. Runs of a step on different days are counted together, because the parts are the same.

| Step | 1 | 2 | 3a | 3b | 3c, 3d |
|---|---|---|---|---|---|
| −1C | | 0 / 4 | 0 / 6 | 0 / 2 | |
| −1NC | | 1 / 0 | 1 / 0 | | |
| T1 | | 1 / 0 | 1 / 0 | | |
| L2 | | 2 / 0 | 3 / 0 | 1 / 2 | |
| −1L | | 0 / 3 | 0 / 5 | 0 / 2 | |
| −1L512 | | 1 / 0 | 2 / 0 | 1 / 0 | |
| 0CFLT | | 1 / 0 | 1 / 0 | | |
| 0CFLR | | 1 / 2 | 2 / 0 | 0 / 1 | |
| 0CFR (brick) | | 0 / 2 | 0 / 4 | 0 / 2 | 0 / 2 |
| 0CFRH | | 1 / 0 | 1 / 0 | | |
| 0CFRNC | | 0 / 1 | 1 / 0 | | |
| 0CFR515 | | 0 / 1 | 0 / 1 | | |
| 0CFR505 | 0 / 1 | | 0 / 1 | 0 / 1 | |
| 0CFR495 | 1 / 0 | 1 / 0 | | | |

The sweep levels have 0CFR's parts but a different supply and VCC, so they are kept apart from 0CFR.

On −1C, −1L and 0CFR, every start method used failed in every run, and so did all three methods used at 5.05 V. On
L2, 0CFLR and 0CFRNC the methods split differently, but each cell holds one to three runs. By A21, a clean cell says
only that the fault didn't show in those runs.

## Counterexamples

**Method 1, the power-on start: two runs, one clean and one fail.**
- **The fail:** 0CFR505 A on 11-26 at 16:41, at 5.05 V. Its checker began 4–6.5 s after power-on, and it had 2,666
  ROMREADS mismatches. So a power-on start doesn't prevent the fault.
- **The clean run:** 0CFR495 A, at 4.95 V.
- **A22's reading, fixed before the 16:41 run:** "0cfr505 again ... Fails: the start method doesn't explain 4.95 V's
  clean result." Run A has already failed, so that step can't close clean.

**Method 2, J18 while the runner waited: 15 fails:** −1C B four times (11-24 17:04, 18:58 and 22:30; 11-25 00:14),
−1L B three times (14:47, 17:23 and 21:20), 0CFLR B 21:50 and A 23:21, 0CFR B 00:17 and A 02:25, 0CFR512 A and B,
0CFRNC B, and 0CFR515 B (by A20's rule). So a reset seconds before the checker doesn't prevent the fault. The 9 clean
runs: −1NC B, T1 B, L2 B (23:30 and 15:49), −1L512 B 17:56, 0CFLT B, 0CFLR B 22:58, 0CFRH B and 0CFR495 B.

**Method 3, the loader already waiting: 29 fails.**
- 3a (17): −1C A six times, −1L A five times, 0CFR A four times, 0CFR515 A, and 0CFR505 A at 15:39.
- 3b (10): −1C B (15:25 and 14:15), L2 B 15:16, L2 A 15:35, −1L B (16:24 and 19:56), 0CFLR B 23:34, 0CFR B (01:40
  and 03:52), and 0CFR505 B.
- 3c: 0CFR B 14:32. 3d: 0CFR B 02:39.

The 28 clean runs:
- 3a (19): −1H A twice, −1NC A, 0CF A, T1 A, L1 A, L2 A three times, −1L512 A twice, 0CFL A twice, 0CFLT A, 0CFLV A,
  0CFLR A twice, 0CFRH A and 0CFRNC A;
- 3b (8): −1H B, 0CF B, L1 B, L2 B 21:47, −1L512 B 16:53, 0CFL B twice, and 0CFLV B;
- 3d: −1H B 16:22.

**Method 4, no cart:** 5 fails (0CFRX A and B, 0CFRXNC A and B, 0X B on 11-26 at 13:59) and 5 clean runs (−1 A and
B, 0X A and B at 05:06, 0X A at 13:46).

## Time since reset

Failing runs exist with both short and long waits.
- **Short, with bounds under 30 s: 7 fails.** 0CFR505 A at 16:41 (4–6.5 s, a power-on), 0CFR512 A (4–10 s), 0CFR515
  B (4–10 s), −1L B 17:23 (4–11 s), 0CFLR A 23:21 (4–14 s), −1L B 21:20 (4–22 s) and 0CFLR B 21:50 (4–27 s). The other
  nine method-2 fails have the same 6 s estimate but wider hard bounds. The clean runs with bounds under 30 s are −1NC
  B, L2 B 15:49, 0CFLT B, 0CFRH B, 0CFR495 A and 0CFR495 B.
- **Long, 13 minutes or more: 13 fails:** every 3b fail and the three no-cart run-B fails. The longest is L2 A on
  11-25 at 15:35: 32–34 minutes after the last reset, with the loader waiting 340 s after the previous run ended.
  Others: −1C B on 11-25 at 14:15 (15–17 min, the loader waiting 63 s), 0CFR505 B (14–23 min) and 0CFLR B 23:34
  (13.1–13.2 min). Ten clean runs also came 13 minutes or more after their reset, from −1 B to 0X B 05:19.
- **The loader's waiting time** is measured for the 3b runs: 9–340 s. Fails and clean runs both sit at 9–13 s, and
  the one 340 s wait failed. In the 3a runs the loader waited from the owner's reset, between 6 s and 40 min, and fails
  and clean runs both span that range: 0CFR515 A failed after 83–129 s, and −1L512 A at 17:40 was clean after
  105–263 s.

**Time since power-on** is separate from time since reset in only a few places. Every run B came at least one full
run after its power-on. In the 3a and no-cart run As the owner powered on and pressed J18 together, so the two times
are close (an inference from the owner's messages). Only the two power-on starts are known to have started their
checker within 30 s of power-on, and one of them failed.

## What can't be told from the record

- **Whether the start method had anything to do with 4.95 V's clean step.** Power-on starts and J18 starts both fail
  elsewhere. The record can't separate 4.95 V's start from its level within that one step; that is what A22's A/B/A
  is for.
- **The reset-to-checker time in the 36 3a runs,** beyond its bounds. The owner's message gives only the latest moment
  the reset could have come.
- **Why the checker started 50 s (0CFR512 B) and 45 s (0CFR A 02:25) after the owner reported pressing J18.**
  `raw.txt` starts at the checker, so the NAKs and any refused blocks before it aren't saved. A late press, a press
  that didn't reset the CPU, and a slow loader would all leave the same record.
- **Why the ACE was silent at the start of every method-2 run.** Three of those were run As, and two followed a
  power-on by the owner within about 3 minutes (0CFR512 A, and 0CFR A at 02:23).
- **Whether 0CFR's restart into the loader after its crash** on 11-26 (14:31) was a reset on `RESB`.
- **The exact time of the owner's actions.** They are timed only by messages typed afterwards. The voice prompts'
  times come from `runsay.sh`'s schedule (at 30 s, then every 90 s), not from a log.

Under A21, each clean run above shows only that the fault didn't show in that run. Each failing run shows that the
fault can happen after that start, on that machine. A claim that the start method matters needs its own test, with
its readings fixed before it runs.
