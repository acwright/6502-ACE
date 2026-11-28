# SCOPEROM leg L4: summary

Written by `watch.py` at 2026-11-27T19:58:42Z. 2 MHz. ROM `scoperom.bin` SHA-256 `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025`.

## The bench

- **Parts:** U1 WDC W65C02S6TPG-14 A6F180.2 2349G002 (the first CPU); U7 the second Alliance AS6C62256-55PCN 2625 CU38037B05W1G, new, never in a circuit before (markings from the owner's photo; the watcher's line said "to follow"); U14 TI SN74HC00N 54AG5VM G4; U8 scope ROM scoperom.bin (a301ae63) on an AT28C256; no cart; J1 2 MHz; SW69 all closed
- **VCC at TP1–TP2:** after power-on 5.16 V; at the evaluation 5.16 V (the owner's meter)
- **J9 at the evaluation (DMM, the owner):** PB0 and PB5 low; PB1–PB4, PB6 and PB7 high. The misses since power-on were on D0 and D5; the 19 "other" misses are D0 alone.
- **Scope:** RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4; settings in `settings.json`

## What the watcher saw

- **Misses captured:** 20 (other 19, probe 1)
- **Reference captures:** 23
- **Alerts:** 2026-11-27T19:39:02Z A miss on leg L4.; 2026-11-27T19:39:43Z A miss on leg L4.; 2026-11-27T19:40:00Z A miss on leg L4.; 2026-11-27T19:40:19Z A miss on leg L4.; 2026-11-27T19:41:39Z A miss on leg L4.; 2026-11-27T19:41:49Z A miss on leg L4.; 2026-11-27T19:42:00Z A miss on leg L4.; 2026-11-27T19:43:03Z A miss on leg L4.; 2026-11-27T19:44:23Z A miss on leg L4.; 2026-11-27T19:45:01Z A miss on leg L4.; 2026-11-27T19:45:10Z A miss on leg L4.; 2026-11-27T19:46:11Z A miss on leg L4.; 2026-11-27T19:46:57Z A miss on leg L4.; 2026-11-27T19:47:18Z A miss on leg L4.; 2026-11-27T19:47:27Z A miss on leg L4.; 2026-11-27T19:47:59Z A miss on leg L4.; 2026-11-27T19:48:10Z A miss on leg L4.; 2026-11-27T19:48:27Z A miss on leg L4.; 2026-11-27T19:50:12Z A miss on leg L4.; 2026-11-27T19:50:21Z A miss on leg L4.

## D5 around the page-byte read's PHI2 fall

| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |
|---|---|---|---|---|
| Reference reads ($C0) | -0.030 V (SD 0.010, n 23) | 0.211 V (SD 0.042, n 23) | 0.040 V (SD 0.010, n 23) | 0.312 V (SD 0.034, n 23) |
| Probed-bit misses (D5) | 5.169 V (SD 0.000, n 1) | 5.335 V (SD 0.000, n 1) | 5.164 V (SD 0.000, n 1) | 5.459 V (SD 0.000, n 1) |
| Earlier good reads in the misses' windows | -0.037 V (SD 0.004, n 4) | 0.171 V (SD 0.024, n 4) | 0.022 V (SD 0.008, n 4) | 0.344 V (SD 0.060, n 4) |

Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, *The readings*) are made at the evaluation, from the captures, not here.
