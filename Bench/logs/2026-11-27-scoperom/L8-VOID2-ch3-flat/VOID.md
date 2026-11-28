# L8, second start: void (CH3 still flat)

- **2026-11-27 22:47:31 UTC:** watcher started after the owner re-clipped the probe (the clip had looked right). The
  owner powered on (VCC 5.16 V).
- **Probe check (agent):** the same as the first start. CH2 (D5 at U1 pin 28) follows L2's D5 pattern on references
  2–4; CH3 (D5 at U7 pin 17) is flat near 0 V. Stopped at 22:48:19 UTC, during the start references.
- **The scope's CH3 settings** read back the same as in L6, when CH3 worked: 1 V/div, offset −2.5 V, 10×, DC, no
  bandwidth limit. So the fault is in the probe's path: the tip not touching metal, the tip on a ground, or the probe
  itself. The machine runs its loop from U7, so U7 pin 17 does carry D5.
