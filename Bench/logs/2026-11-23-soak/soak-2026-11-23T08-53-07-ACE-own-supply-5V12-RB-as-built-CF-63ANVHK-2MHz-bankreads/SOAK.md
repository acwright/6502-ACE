# P18 soak, run B (the one-wire fix), 2026-11-23T08-53-07

Started 2026-11-23T08:53:20.014Z; finished 2026-11-23T08:57:04.943Z.
HW_PRESENT ?; jobs 6; hangs 0; unexpected resets 0.

| # | Job | Started | Result | Detail |
|---|---|---|---|---|
| 1 | bankreads | 08:53:20 | FAIL | 3016 failures, 16 passes: control 2980, main abs 36, banked 0 |
| 2 | bankreads | 08:53:57 | FAIL | 3623 failures, 16 passes: control 3600, main abs 23, banked 0 |
| 3 | bankreads | 08:54:35 | FAIL | 3588 failures, 16 passes: control 3563, main abs 25, banked 0 |
| 4 | bankreads | 08:55:12 | FAIL | 3622 failures, 16 passes: control 3600, main abs 22, banked 0 |
| 5 | bankreads | 08:55:50 | FAIL | 3727 failures, 16 passes: control 3708, main abs 19, banked 0 |
| 6 | bankreads | 08:56:28 | FAIL | 3861 failures, 16 passes: control 3840, main abs 21, banked 0 |

## Totals

- writecheck: 0 runs, 0 clean, 0 errors
- step4d: 0 runs, 0 clean, 0 errors
- bankreads: 6 runs, 0 clean, 21437 errors
- check-ram: 0 runs, 0 clean, 0 errors
