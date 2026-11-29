# P18 soak, run B (the one-wire fix), 2026-11-22T23-22-08

Started 2026-11-22T23:23:35.662Z; last update 2026-11-22T23:27:54.425Z.
HW_PRESENT ?; jobs 4; hangs 0; unexpected resets 0.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | writecheck | 23:23:39 | clean | HW undefined |
| 2 | step4d | 23:24:30 | FAIL | 4369 failures, 16 passes |
| 3 | check-ram | 23:25:56 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |
| 4 | writecheck | 23:27:04 | clean | HW undefined |

## Totals

- writecheck: 2 runs, 2 clean, 0 errors
- step4d: 1 runs, 0 clean, 4369 errors
- check-ram: 1 runs, 1 clean, 0 errors
