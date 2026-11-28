# SCOPEROM leg BCi: summary

Written by `watch.py` at 2026-11-28T12:17:15Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** RAMRIG bench check, inject build 64df6faf; RAM Hitachi HM62256LP-70 JAPAN 0432 03225993; 74HC00 TI SN74HC00N 54AG5VM G4 (the ACE's U14, borrowed); probes CH1 PHI2 at 74HC00 pin 10, CH2 D5 at Mega A5, CH3 D5 at RAM pin 17, CH4 D51
- **VCC:** 4.97 V on the breadboard, read once for the series (owner's ruling, 2026-11-28).
- **J9:** the status line's `j9=DE` in every line (PB0 and PB5 cleared, by the injections), `riglog.log`.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 6 (other 3, probe 3)
- **Reference captures:** 6
- **Alerts:** 2026-11-28T12:15:45Z A miss on leg BCi.; 2026-11-28T12:15:55Z A miss on leg BCi.; 2026-11-28T12:16:05Z A miss on leg BCi.; 2026-11-28T12:16:16Z A miss on leg BCi.; 2026-11-28T12:16:26Z A miss on leg BCi.; 2026-11-28T12:16:37Z A miss on leg BCi.; 2026-11-28T12:16:37Z 6 misses on leg BCi. The leg can end.

## D5 around the page-byte read's PHI2 fall

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.039 V (SD 0.006, n 6) | 0.375 V (SD 0.054, n 6) | 0.049 V (SD 0.006, n 6) | 0.180 V (SD 0.023, n 6) |
| Probed-bit misses (D5) | -0.036 V (SD 0.005, n 3) | 0.359 V (SD 0.023, n 3) | 0.046 V (SD 0.005, n 3) | 0.180 V (SD 0.023, n 3) |
| Earlier good reads in the misses' windows | 4.829 V (SD 0.006, n 12) | 5.298 V (SD 0.072, n 12) | 4.849 V (SD 0.010, n 12) | 5.016 V (SD 0.035, n 12) |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
