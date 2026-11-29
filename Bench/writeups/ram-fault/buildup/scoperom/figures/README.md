# SCOPEROM figures in the Claude Doc

The source of the two widgets in "The Alliance RAM Read Fault" (Claude Docs), kept here so they can be rebuilt.

- `read-cycle-drawing.jsx` is widget `8beec92c-1b0e`: a to-scale drawing of one read of `$3C` at 2 MHz. The source
  here is the first version; the published one moves three labels left of the CPU-latch line and drops the +245 tick.
- `scope-captures-chart.jsx` is widget `036dc9d0-b850`: the raw samples (4 ns apart) of two bad reads and the good
  read of the same byte 16 cycles earlier, at both pins. The data comes from `logs/scoperom-2026-11-27/L4b/captures/017-miss-other.json`
  (D0) and `L8/captures/013-miss-probe.json` (D5), with times measured from each read's PHI2 rise (2.5 V crossing).
  The published version drops the +70 and +230 ticks.
