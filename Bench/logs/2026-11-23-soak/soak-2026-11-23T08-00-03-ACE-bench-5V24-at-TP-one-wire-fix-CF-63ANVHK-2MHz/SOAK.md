# P18 soak, run B (the one-wire fix), 2026-11-23T08-00-03

Started 2026-11-23T08:00:21.237Z; finished 2026-11-23T08:04:11.874Z.
HW_PRESENT FF; jobs 7; hangs 0; unexpected resets 0.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | writecheck | 08:00:24 | clean | HW FF |
| 2 | step4d | 08:00:51 | clean | 0 failures, 16 passes (VIAON build) |
| 3 | check-ram | 08:01:29 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |
| 4 | writecheck | 08:02:05 | clean | HW FF |
| 5 | step4d | 08:02:31 | clean | 0 failures, 16 passes (VIAON build) |
| 6 | check-ram | 08:03:10 | clean | SEED FAILS 000000; SWEEP W00 B55 XAA FAILS 000000; SWEEP W00 BAA X55 FAILS 000000; SWEEP W00 B00 XFF FAILS 000000; SWEEP W00 BFF X00 FAILS 000000; SWEEP W01 B55 XAA FAILS 000000; SWEEP W01 BAA X55 FAILS 000000; SWEEP W01 B00 XFF FAILS 000000; SWEEP W01 BFF X00 FAILS 000000; PASS 1 FAILS 000000; PASS 2 FAILS 000000; PASS 3 FAILS 000000; TOTAL 000000 |
| 7 | writecheck | 08:03:46 | clean | HW FF |

## Totals

- writecheck: 3 runs, 3 clean, 0 errors
- step4d: 2 runs, 2 clean, 0 errors
- check-ram: 2 runs, 2 clean, 0 errors
