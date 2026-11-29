# P18 soak, run B (the one-wire fix), 2026-11-23T07-02-41

Started 2026-11-23T07:04:15.846Z; finished 2026-11-23T07:06:48.490Z.
HW_PRESENT ?; jobs 5; hangs 0; unexpected resets 1.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | step4d | 07:04:16 | clean | 0 failures, 16 passes (VIAON build) |
| 2 | step4d | 07:04:54 | clean | 0 failures, 16 passes (VIAON build) |
| 3 | step4d | 07:05:31 | RESET | the loader restarted mid-run |
| 4 | step4d | 07:06:05 | runner error | XMODEM block 3 refused ten times |
| 5 | step4d | 07:06:11 | clean | 0 failures, 16 passes (VIAON build) |

## Totals

- writecheck: 0 runs, 0 clean, 0 errors
- step4d: 5 runs, 3 clean, 0 errors
- check-ram: 0 runs, 0 clean, 0 errors
