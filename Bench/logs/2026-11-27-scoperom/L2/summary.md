# SCOPEROM leg L2: summary

Written by `watch.py` at 2026-11-27T19:30:46Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** U1 WDC W65C02S6TPG-14 A6F180.2 2349G002 (the first CPU); U7 Hitachi HM62256LP-70 JAPAN 0432 03225993 (markings from the owner's photo; the watcher's line said "to follow"); U14 TI SN74HC00N 54AG5VM G4; U8 scope ROM scoperom.bin (a301ae63) on an AT28C256; no cart; J1 2 MHz; SW69 all closed
- **VCC at TP1–TP2:** after power-on 5.16 V; at the evaluation 5.15 V (the owner's meter)
- **J9 at the evaluation (DMM, the owner):** all high, PB0–PB7. No bit missed since power-on.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 0 (none)
- **Reference captures:** 32
- **Alerts:** 2026-11-27T19:27:05Z No miss on leg L2 in 60 minutes.

## D5 around the page-byte read's PHI2 fall

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.028 V (SD 0.007, n 32) | 0.153 V (SD 0.034, n 32) | 0.038 V (SD 0.010, n 32) | 0.278 V (SD 0.023, n 32) |
| Probed-bit misses (D5) | — | — | — | — |
| Earlier good reads in the misses' windows | — | — | — | — |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
