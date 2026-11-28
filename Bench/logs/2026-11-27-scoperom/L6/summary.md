# SCOPEROM leg L6: summary

Written by `watch.py` at 2026-11-27T22:38:12Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** U1 WDC W65C02S6TPG-14 A6F180.2 2349G002 (the first CPU); U7 Alliance AS6C62256-55PCN 2303 lot CU35010B0862G (the as-built chip, back from L1; reseated after it ran about 3 min seated one pin down in the void first start, see ../L6-VOID-no-heartbeat/VOID.md); U14 74HCT00 18ANHYM G4 (the change); U8 scope ROM scoperom.bin (a301ae63) on an AT28C256; no cart; J1 2 MHz; SW69 all closed; probes on D5: CH2 U1 pin 28, CH3 U7 pin 17
- **VCC at TP1–TP2:** after power-on 5.16 V; at the evaluation 5.16 V (the owner's meter)
- **J9 at the evaluation (DMM, the owner):** only PB4 low; PB0–PB3 and PB5–PB7 high. Every miss since power-on was on D4 alone.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 1 (other 1)
- **Reference captures:** 32
- **Alerts:** 2026-11-27T22:16:43Z A miss on leg L6.; 2026-11-27T22:35:59Z Leg L6 has run 60 minutes, with 1 miss. The leg can end.

## D5 around the page-byte read's PHI2 fall

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.031 V (SD 0.008, n 32) | 0.211 V (SD 0.029, n 32) | 0.045 V (SD 0.010, n 32) | 0.270 V (SD 0.027, n 32) |
| Probed-bit misses (D5) | — | — | — | — |
| Earlier good reads in the misses' windows | — | — | — | — |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
