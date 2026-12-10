> **Moved 2026-11-28.** The clean's runs are in AC6502-ACE `Bench/LOG.md` (2026-11-11) and `logs/2026-11-11-1mhz/`, and what they showed in AC6502-VCS `Bench/FLASH-CART-READS.md`.

# CART-CLEAN: an ultrasonic clean of the hand-built 1 MB Flash Cart (2026-11-11)

**Result, 2026-11-11 16:29–16:39: no change, so not flux.** Eight runs after the clean gave 1,016, 1,447, 1,750, 1,918,
2,168, 2,288, 2,409 and 2,505, against 1,134 to 2,216 before, with the same signature (`$CF` read as `$EF`/`$FF`, `$D7`
as `$F7`) and the same warm-up climb. The cart stays retired until the JLCPCB 1 MB cart, which tells this build from
the 1 MB design. Logs: `cart-reads/logs/step4d-2026-11-11T16-29-21-1M_cleaned_1MHz_run01` to `…run08`.

**Why.** The 1 MB cart fails in the ACE and the 512 KB cart doesn't. The suspect is flux residue left by the
hand build and its rework. Flux residue leaks current between pins, and it leaks more as the board warms, which
matches the 1 MB cart's failure count climbing through the first 10 minutes of every session. The likeliest
places are between the 0.5 mm pins of the two TSOP flash chips (U1, U2) and under them, where a brush can't
reach.

**The baseline to beat (2026-11-11, before cleaning).** ACE Rev 1.0 at 1 MHz, the 2303 RAM in U7, the 74HCT00 in
U14, SW69-6 open, the VGA unplugged. `step4d` from power-on, 16 runs back to back:
1,134, 1,519, 1,749, 1,892, 2,147, 2,084, 2,096, 2,216, 2,206, 2,302, 2,260, 2,244, 2,223, 2,235, 2,284, 2,298.
The bad reads were the pointer byte `$CF` read as `$EF` or `$FF`, and `$D7` read as `$F7`. The 512 KB cart in the
same ACE straight after gave 0 in all eight runs. Logs: `cart-reads/logs/step4d-2026-11-11T11-*-1M_1MHz_U14HCT_2303_run*`.

## The cart is safe in an ultrasonic bath

Its parts are surface-mounted ICs and ceramic capacitors only (AC6502-VCS `Production/Flash Cart/Rev 1.1/bom.csv`).
There's no crystal, oscillator, switch or socket, which are the parts ultrasound can damage.

## Never put IPA straight into the tank

Most ultrasonic cleaners aren't rated for flammable solvents, and a heated one certainly isn't. Use a jar in a
water bath instead:

- The board and the IPA go in a glass jar, or a heavy zip bag.
- The jar stands in the tank, which holds water with a drop of dish soap.
- The ultrasound passes through the water into the jar.
- The heater stays off.

## Fill levels

- **The tank:** fill the water to the maker's fill line, even for a small board. Running a tank below the line
  weakens the cleaning and can overheat the transducer. The water outside should come at least as high as the
  IPA inside the jar.
- **The jar:** just enough IPA to cover the board. Hold the board off the jar's floor, card edge up, so it doesn't
  rest on the bottom.

## Cleaning

1. Spray or brush on the flux remover first, to loosen the heavy residue.
2. Bathe the board in the strongest IPA on hand, 99%, or at least 91%. Rosin flux dissolves in alcohol, not water,
   and 70% IPA is 30% water, which would then have to be dried out from under the TSOPs.
3. Run the cleaner three to five minutes at a time. Between runs, rinse the board with fresh IPA and look under
   magnification for white haze, which is undissolved flux. Repeat until it's gone.

## Drying

Drying matters as much as cleaning: solvent or water trapped under a chip leaks too, and would spoil the test.

1. Blow under the TSOPs (U1, U2) and along the SOICs with compressed air.
2. Leave the board for several hours. An hour somewhere warm, around 50 °C, is better.

## The retest

**On the ACE, not the KIM.** The KIM ran this cart clean before it was cleaned (0 at 1 MHz, 2026-11-10), so a clean KIM
run afterwards can't show that cleaning changed anything. Only the ACE has a failing baseline to compare against.
Since the baseline, the ACE has had SW69-6 closed and a Serial Card at IO5 (2026-11-11 tests): put IO5 back on, take
the Serial Card out, and open SW69-6 again.

The same setup as the baseline: ACE at 1 MHz (J1 on pins 1–2), 2303 in U7, 74HCT00 in U14, SW69-6 open, VGA
unplugged. Change nothing else.

1. ACE powered off, the cleaned 1 MB cart in J17.
2. Start the daemon first, so the loader never starts with the port closed (it hangs if it does):
   `cd ~/Desktop/6502-WORKING/cart-reads && node daemon.mjs`
3. Queue eight runs. Only the first waits for the loader's power-on banner (`--after-boot`); the loader prints that
   banner once, so the rest go without the flag, or they wait for ever:
   `node daemon.mjs queue step4d --after-boot --label "1M_cleaned_1MHz_run01"`
   `for i in 2 3 4 5 6 7 8; do node daemon.mjs queue step4d --label "1M_cleaned_1MHz_run0$i"; done`
4. Power on. Eight runs take about 10 minutes and cover the warm-up.

**Reading it.**
- **0 in every run:** flux residue was the cause. The JLCPCB cart becomes a confirmation, not the deciding test,
  and the 1 MB cart can come off the retired list.
- **Much lower but not 0:** the clean helped; another clean or a closer look at U1/U2's joints is worth it.
- **About the same (over 1,000 a run):** not flux. The cart stays retired until the JLCPCB 1 MB cart, which tells
  this build from the 1 MB design.
