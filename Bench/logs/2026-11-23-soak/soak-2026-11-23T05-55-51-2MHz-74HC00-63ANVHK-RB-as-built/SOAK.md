# P18 soak, run B (the one-wire fix), 2026-11-23T05-55-51

Started 2026-11-23T05:56:04.732Z; finished 2026-11-23T05:57:45.885Z.
HW_PRESENT FF; jobs 3; hangs 0; unexpected resets 0.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | writecheck | 05:56:08 | clean | HW FF |
| 2 | step4d | 05:56:34 | FAIL | 85 failures, 16 passes (VIAON build) |
| 3 | check-ram | 05:57:13 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |

## Totals

- writecheck: 1 runs, 1 clean, 0 errors
- step4d: 1 runs, 0 clean, 85 errors
- check-ram: 1 runs, 1 clean, 0 errors
