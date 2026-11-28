# SCOPEROM leg BC: summary

Written by `watch.py` at 2026-11-28T12:14:00Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** RAMRIG bench check; RAM Hitachi HM62256LP-70 JAPAN 0432 03225993; 74HC00 TI SN74HC00N 54AG5VM G4 (the ACE's U14, borrowed); Mega normal build ea83bbb4; probes CH1 PHI2 at 74HC00 pin 10, CH2 D5 at Mega A5, CH3 D5 at RAM pin 17, CH4 D51
- **VCC:** 4.97 V on the breadboard with the chips in, read once for the series (owner's ruling, 2026-11-28). The rig has no TP1–TP2.
- **J9:** the rig keeps it as the status line's `j9=`. It was `FF` (no bit cleared) in every line, and in the final line at 12:14:12.8 UTC: `RR normal n=4166 r=134378496 sb=00 sc=00 j9=FF l=0 t=955 q=Q b=0 c=0 B=0 C=0 d=0 f=-` (`riglog.log`).
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 0 (none)
- **Reference captures:** 21
- **Alerts:** 2026-11-28T12:11:50Z No miss on leg BC in 5 minutes.

## D5 around the page-byte read's PHI2 fall

On the rig, the watcher's "U1" column is CH2, D5 at the Mega's A5 (the CPU end), and its "U7" column is CH3, D5 at the RAM's pin 17.

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.040 V (SD 0.008, n 21) | 0.401 V (SD 0.067, n 21) | 0.049 V (SD 0.005, n 21) | 0.183 V (SD 0.022, n 21) |
| Probed-bit misses (D5) | — | — | — | — |
| Earlier good reads in the misses' windows | — | — | — | — |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
