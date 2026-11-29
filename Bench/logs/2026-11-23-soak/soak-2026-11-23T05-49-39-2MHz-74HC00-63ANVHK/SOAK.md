# P18 soak, run B (the one-wire fix), 2026-11-23T05-49-39

Started 2026-11-23T05:49:51.426Z; finished 2026-11-23T05:51:31.636Z.
HW_PRESENT FF; jobs 3; hangs 0; unexpected resets 0.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | writecheck | 05:49:54 | clean | HW FF |
| 2 | step4d | 05:50:21 | clean | 0 failures, 16 passes (VIAON build) |
| 3 | check-ram | 05:50:59 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |

## Totals

- writecheck: 1 runs, 1 clean, 0 errors
- step4d: 1 runs, 1 clean, 0 errors
- check-ram: 1 runs, 1 clean, 0 errors
