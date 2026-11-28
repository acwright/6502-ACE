# SCOPEROM leg L1: summary

Written by `watch.py` at 2026-11-27T18:01:18Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** U1 WDC W65C02S6TPG-14 A6F180.2 2349G002 (the first CPU); U7 Alliance AS6C62256-55PCN 2303 lot CU35010B0862G; U14 TI SN74HC00N 54AG5VM G4; U8 scope ROM scoperom.bin (a301ae63) on an AT28C256; no cart; J1 2 MHz; SW69 all closed
- **VCC at TP1–TP2:** after power-on 5.13 V; at the evaluation 5.14 V (the owner's meter)
- **J9 at the evaluation (DMM, the owner):** only PB5 low; PB0–PB4, PB6 and PB7 high. Every miss since power-on was in D5 alone.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 2 (probe 2)
- **Reference captures:** 30
- **Alerts:** 2026-11-27T17:47:00Z A miss on leg L1.; 2026-11-27T17:47:28Z A miss on leg L1.

## D5 around the page-byte read's PHI2 fall

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.030 V (SD 0.007, n 29) | 0.184 V (SD 0.028, n 29) | 0.044 V (SD 0.006, n 29) | 0.327 V (SD 0.027, n 29) |
| Probed-bit misses (D5) | 5.159 V (SD 0.000, n 2) | 5.335 V (SD 0.000, n 2) | 5.164 V (SD 0.000, n 2) | 5.410 V (SD 0.000, n 2) |
| Earlier good reads in the misses' windows | -0.027 V (SD 0.004, n 8) | 0.159 V (SD 0.021, n 8) | 0.031 V (SD 0.003, n 8) | 0.350 V (SD 0.052, n 8) |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
