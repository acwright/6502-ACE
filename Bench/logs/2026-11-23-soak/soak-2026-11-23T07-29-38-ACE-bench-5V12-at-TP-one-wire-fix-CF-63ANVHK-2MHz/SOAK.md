# P18 soak, run B (the one-wire fix), 2026-11-23T07-29-38

Started 2026-11-23T07:29:52.880Z; finished 2026-11-23T07:33:43.111Z.
HW_PRESENT FF; jobs 7; hangs 0; unexpected resets 0.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | writecheck | 07:29:56 | clean | HW FF |
| 2 | step4d | 07:30:22 | clean | 0 failures, 16 passes (VIAON build) |
| 3 | check-ram | 07:31:00 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |
| 4 | writecheck | 07:31:36 | clean | HW FF |
| 5 | step4d | 07:32:03 | clean | 0 failures, 16 passes (VIAON build) |
| 6 | check-ram | 07:32:41 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |
| 7 | writecheck | 07:33:17 | clean | HW FF |

## Totals

- writecheck: 3 runs, 3 clean, 0 errors
- step4d: 2 runs, 2 clean, 0 errors
- check-ram: 2 runs, 2 clean, 0 errors
