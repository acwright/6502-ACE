# SCOPEROM leg L8: summary

Written by `watch.py` at 2026-11-27T23:54:27Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** U1 the second WDC W65C02S6TPG-14 (the change; owner's photo: A6F180.2 2349G002, the same markings as the first CPU, but a different chip); U7 Alliance AS6C62256-55PCN 2303 lot CU35010B0862G (as built, not moved since L6); U14 TI SN74HC00N 54AG5VM G4 (as built, back from L6); U8 scope ROM scoperom.bin (a301ae63) on an AT28C256; no cart; J1 2 MHz; SW69 all closed; probes on D5: CH1 U1 pin 37, CH2 U1 pin 28, CH3 U7 pin 17 (CH2 and then CH3 re-clipped after two void starts)
- **VCC at TP1–TP2:** after power-on 5.16 V; at the evaluation 5.16 V (the owner's meter)
- **J9 at the evaluation (DMM, the owner):** PB4 and PB5 low; PB0–PB3, PB6 and PB7 high. The misses since power-on were on D4 and D5; the 6 "other" misses are D4 alone.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 18 (other 6, probe 12)
- **Reference captures:** 32
- **Alerts:** 2026-11-27T22:51:31Z A miss on leg L8.; 2026-11-27T22:51:55Z A miss on leg L8.; 2026-11-27T23:01:02Z A miss on leg L8.; 2026-11-27T23:02:09Z A miss on leg L8.; 2026-11-27T23:07:17Z A miss on leg L8.; 2026-11-27T23:08:36Z A miss on leg L8.; 2026-11-27T23:11:35Z A miss on leg L8.; 2026-11-27T23:14:34Z A miss on leg L8.; 2026-11-27T23:15:39Z A miss on leg L8.; 2026-11-27T23:18:37Z A miss on leg L8.; 2026-11-27T23:21:27Z A miss on leg L8.; 2026-11-27T23:22:10Z A miss on leg L8.; 2026-11-27T23:33:36Z A miss on leg L8.; 2026-11-27T23:37:14Z A miss on leg L8.; 2026-11-27T23:43:03Z A miss on leg L8.; 2026-11-27T23:47:00Z A miss on leg L8.; 2026-11-27T23:47:25Z A miss on leg L8.; 2026-11-27T23:47:39Z A miss on leg L8.; 2026-11-27T23:50:56Z Leg L8 has run 60 minutes, with 18 misses. The leg can end.

## D5 around the page-byte read's PHI2 fall

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.028 V (SD 0.008, n 32) | 0.277 V (SD 0.036, n 32) | 0.044 V (SD 0.010, n 32) | 0.315 V (SD 0.034, n 32) |
| Probed-bit misses (D5) | 5.165 V (SD 0.010, n 12) | 5.380 V (SD 0.047, n 12) | 5.173 V (SD 0.012, n 12) | 5.479 V (SD 0.058, n 12) |
| Earlier good reads in the misses' windows | -0.033 V (SD 0.008, n 48) | 0.216 V (SD 0.051, n 48) | 0.028 V (SD 0.008, n 48) | 0.362 V (SD 0.066, n 48) |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
