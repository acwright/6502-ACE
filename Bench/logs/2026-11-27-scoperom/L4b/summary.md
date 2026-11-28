# SCOPEROM leg L4b: summary

Written by `watch.py` at 2026-11-27T21:19:59Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** U1 WDC W65C02S6TPG-14 A6F180.2 2349G002 (the first CPU); U7 the second Alliance AS6C62256-55PCN 2625 CU38037B05W1G (as in L4); U14 TI SN74HC00N 54AG5VM G4; U8 scope ROM scoperom.bin (a301ae63) on an AT28C256; no cart; J1 2 MHz; SW69 all closed; PROBES MOVED for this leg: CH2 on D0 at U1 pin 33, CH3 on D0 at U7 pin 11 (CH1 PHI2 and CH4 PA0 unchanged); the D5 labels in the summary mean D0 here
- **VCC at TP1–TP2:** after power-on 5.16 V; at the evaluation 5.16 V (the owner's meter)
- **J9 at the evaluation (DMM, the owner):** only PB0 low; PB1–PB7 high. Every miss since power-on was on D0 alone.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 2 (other 2)
- **Reference captures:** 33
- **Alerts:** 2026-11-27T20:39:22Z A miss on leg L4b.; 2026-11-27T20:42:27Z A miss on leg L4b.

## D5 around the page-byte read's PHI2 fall (in this leg the probes were on D0: read "D5" as D0)

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.022 V (SD 0.010, n 33) | 0.176 V (SD 0.024, n 33) | 0.030 V (SD 0.011, n 33) | 0.319 V (SD 0.032, n 33) |
| Probed-bit misses (D5) | — | — | — | — |
| Earlier good reads in the misses' windows | — | — | — | — |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
