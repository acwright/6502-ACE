# L1: the bench, as the owner reported it

- **2026-11-27, about 17:04:50 UTC:** powered on by the owner after the watcher was waiting (A22).
- **VCC at TP1–TP2 after power-on:** 5.13 V (owner's meter). PHI2's high level in capture 2 read 5.129 V.
- **Capture 1** came while the supply was rising: no PHI2 high level, and a 22.7-cycle pulse. It's a power-on transient,
  left out of the readings.
- **The on-board alignment check (capture 2, a reference read of page $C0):** D5 at the CPU, sampled 30–10 ns before
  each PHI2 fall from 10 cycles before the page-byte read to PA0's write 12 cycles after it, matched the program's bus
  bytes in all 22 cycles checked. So:
  - the read the watcher marks is the page-byte read;
  - the 12-cycle offset holds on the board;
  - CH2 is D5.

  PA0 falls 14.3 ns after the write cycle's PHI2 fall.

## At the evaluation

- **~17:52 UTC:** the owner returned at the alert. The alert was silenced, and the watcher kept capturing.
- **VCC at TP1–TP2:** 5.14 V (owner's meter). After power-on it read 5.13 V, so the two are within 0.05 V and the VCC
  rule holds.
- **17:59:52 UTC:** L1 ended at the owner's word ("We can end the run"), and the agent created `ACK`.
- **J9, read after the acknowledgement and before power-off:** only PB5 (pin 7) low. Every bit that read wrong
  since power-on was D5; no other bit flipped.
