# L6, first start: void (no heartbeat)

- **2026-11-27 21:29:28 UTC:** watcher started; the owner powered on (VCC 5.16 V). No reference pulse on PA0 in about
  95 s. The agent stopped the watcher at 21:31:06 UTC before any leg capture and ran `probecheck.py`
  (`probecheck/`).
- **What the scope showed, the power on:**
  - CH1, PHI2 at U1 pin 37: running, 500.0 ns period, high 5.10–5.12 V.
  - CH2, D5 at U1 pin 28: about 5.14 V (4.80–5.38) on every cycle, never switching.
  - CH3, D5 at U7 pin 17: about 0.04 V (−0.20–0.34) on every cycle, never switching.
  - CH4, PA0 at J10 pin 4: high, 4.91–5.30 V, no pulses.
- **Read:** the clock runs but the ROM's loop isn't. CH2 and CH3 should be the same net, D5, yet they sit at opposite
  levels, so one probe or one chip leg isn't on that net. To check with the power off: U7's seating and legs (pin 17
  especially, and pin 22), U14's seating and orientation, and the clips at U1 pin 28 and U7 pin 17.
- **The cause (owner, after power-off):** the Alliance 2303 in U7 was seated one pin down, chip pin 1 in socket pin 2
  and so on. So chip pin 28 (VCC) sat in socket pin 27 (`/WE`, driven from U14), chip pins 14 (GND) and 15 (DQ3) hung
  below the socket, and socket pins 1 and 28 were empty. The machine was powered so for about 3 minutes (21:29:28 to
  about 21:32:30 UTC, through the probe check). The owner reseated it. Whether the 2303 or U14's `WB` gate was harmed
  isn't known; the next start's probe check is the first look.
