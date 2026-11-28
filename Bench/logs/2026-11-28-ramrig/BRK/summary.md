# SCOPEROM leg BRK: summary

Written by `watch.py` at 2026-11-28T17:34:45Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** RAMRIG BRK, the rig on the ACE's brick; RAM Alliance AS6C62256 (the second Alliance, 2625, lot CU38037B05W1G); 74HC00 TI SN74HC00N 54AG5VM G4 (the ACE's U14, borrowed); Mega normal build 546ff8ad (dump paced); probes CH1 PHI2 at 74HC00 pin 10, CH2 D5 at Mega A5, CH3 D5 at RAM pin 17, CH4 D51
- **VCC:** 5.20 V on the breadboard at power-on (the owner's meter), from the ACE's own brick. The Mega stays on its own regulator. Not read at the end, by the owner's ruling for the series. The rig has no TP1–TP2.
- **J9:** the rig keeps it as `j9=`, which was `FF` (no bit cleared) in all 60 lines. The last line, at 17:31:37.3 UTC, with the dump: `RR normal n=27801 r=896749056 sb=00 sc=00 j9=FF l=0 t=976 q=D b=0 c=0 B=0 C=0 d=0 f=-`, followed by an empty log (`riglog.log`).
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 0 (none)
- **Reference captures:** 32
- **Alerts:** 2026-11-28T17:33:11Z No miss on leg BRK in 60 minutes.

## D5 around the page-byte read's PHI2 fall

On the rig, the watcher's "U1" column is CH2, D5 at the Mega's A5 (the CPU end), and its "U7" column is CH3, D5 at the RAM's pin 17.

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.024 V (SD 0.010, n 32) | 0.358 V (SD 0.054, n 32) | 0.045 V (SD 0.009, n 32) | 0.115 V (SD 0.023, n 32) |
| Probed-bit misses (D5) | — | — | — | — |
| Earlier good reads in the misses' windows | — | — | — | — |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
