# Revisions

Every revision of every board in this repository, and what is known about each. The dates of the checks are at the end.

**Status** says what has happened to a revision:

- **Made, matches order:** JLCPCB's own copy of the order is byte-identical to the production zip here, and the PCB file regenerates the same copper, mask, outline and holes. This compares files with the order. It says nothing about whether the board works: that's the **Label**.
- **Made, not compared:** the board exists, but its files haven't been compared with an order.
- **Ordered:** placed, and not yet arrived.
- **Drawn:** the files are complete, and the board hasn't been ordered.
- **Never made**, or **To confirm** where nothing on record says either way.

**Label** says whether a builder can rely on a revision. Make the newest revision of a board, and check its label first:

- **Tested:** This revision was built and tested.
- **Proven design:** Not built at this revision, but its circuit is proven. Either it is a tested revision's circuit, or each change copies a circuit built and tested on another board or on the bench, or is a textbook circuit that leaves everything the tested revision does as it was. Any other change is silkscreen text, part values, mounting holes, outline clean-up, parts moved a fraction of a millimetre onto their grid, capacitor pitch, socket outlines, a footprint swap with the same holes, a solder jumper's default, the solder mask or paste at a card edge, or tracks rerouted or pours refilled with DRC and the netlist check passing. A builder can treat it as tested.
- **Untested:** The circuit, the power path or the layout changed in a way that only a built board proves, or the board has never been built at all.

**Holes** is how far the corner mounting holes sit from the board's edges. The standard is 6 mm, and 5 mm on the ACE Board, the CF Adapter and the Keyboard Helper. A dash means a card or cart, which has no corner holes.

| Board | Rev | Status | Label | Order | Ordered | Made from | Tindie stock | Size (mm) | Holes | Top panel | Enclosure | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ACE Alliance RAM Patch | 1.0 | Made, not compared | **Untested**: a new board: the ACE Board's 32 KB RAM, an Alliance AS6C62256, on a plug in U7's socket, its data pins behind a 74HCT245. Made and built, not yet tested |  |  |  | — | 48.52×37.62 | — | — | — | JLCPCB order Y104, 2026-11-28 (PCBs only), made and built (owner, 2026-12-08); JLCPCB's copy of its files can't be downloaded, so it isn't compared |
| ACE Board | 1.0 | Made, matches order | **Tested** | Y91 | 2026-05-13 | `6502-ACE 83b1b1a` | — | 335×250 | 5 mm | yes | — |  |
| ACE Board | 1.1 | Drawn | **Proven design**: each change is a circuit already tested on a Rev 1.0: the ACE RAM Patch 1.1's bank-latch decode and the video card's `/INT` diode, both run on the bench, the ACIA's crystal jumpers, which ship open, and the GPIO Card's interrupt diode and jumper at the VIA, shipped bridged. The audio jack's pins are put right, `SOB` is tied high, the pull-ups are 10k, and the tracks are rerouted, with the decode check passing. The DS1501 option at U18, with its crystal `Y2`, is untested, and so are the 10k pull-ups on the PS/2 lines, a textbook circuit |  |  |  | — | 335×250 | 5 mm | yes | — |  |
| ACE CF Adapter | 1.0 | Made, matches order | **Tested** | Y89 | 2026-05-10 | `6502-ACE ef6370e` | — | 75×50 | 5 mm | yes | — |  |
| ACE CF Adapter | 1.1 | Drawn | **Proven design**: the same circuit as the tested Rev 1.0, renumbered and in surface-mount parts for JLCPCB assembly. The new LCSC socket fits the same footprint, but no board has been built with it yet |  |  |  | — | 75×50 | 5 mm | yes | — |  |
| ACE RAM Patch | 1.0 | Made, matches order | **Tested**: built and tested: its decode is wrong, and Rev 1.1 replaces it | Y94 | 2026-06-21 | `728f593` | — | 46×22 | — | — | — |  |
| ACE RAM Patch | 1.1 | Made, matches order | **Tested**: built and tested on an ACE Board Rev 1.0, 2026-11-03 | Y99 | 2026-09-24 | `a216b17` | — | 92.5×13 | — | — | — |  |
| ACE SD Adapter Bottom | 1.1 | Made, matches order | **Untested**: a new board: an SD card the stock BIOS takes for CompactFlash, with a built-in drive; the ACE SD Adapter Top, stacked on it, carries the SD card socket. Made and built: on an ACE at 1 and 2 MHz it passes its bench test on its built-in drive and an SD card; the scope check of its read hold is still to do | Y105 | 2026-11-28 | `2cded2b` | — | 75×50 | 5 mm | — | — |  |
| ACE SD Adapter Top | 1.1 | Made, matches order | **Untested**: the ACE SD Adapter Bottom's top board: the SD card socket, the LEDs and the SD card's 3.3 V regulator, stacked on the Bottom. Made and built: its SD card socket and LEDs work on an ACE at 1 and 2 MHz, with the Bottom | Y106 | 2026-11-28 | `2cded2b` | — | 75×50 | 5 mm | — | — | U5 was turned to 270° in JLCPCB's placement review of order Y106 |

JLCPCB's orders were checked on 2026-11-04: each production zip marked *Made, matches order* was compared byte for byte with JLCPCB's copy, and its PCB regenerated to the same copper, mask, outline and holes. Each time this table is written, every PCB is checked again against its production zip, for copper and drill holes. Tindie stock is from the listings as saved on 2026-10-23.

<!-- History: hand-written. Tools/revision-audit/register.py keeps everything from here to the end. -->

## History

What changed in each revision of each board, newest first. The table above has the facts about each one.

**Mounting holes, 2026-11-30.** Every mounting hole in the family is a `MountingHole` library footprint marked *not in schematic*, with a unique reference (`H1`, `H2`, ...), hidden, and no link to a schematic symbol; no schematic has a mounting hole (owner, 2026-11-30). Here: the ACE Board 1.0 and 1.1 (H1–H4 stay on the corners as the Keyboard Helper's are, the rest H5–H13; two were `REF**`, six were `H2` and three `H3`), and the ACE CF Adapter 1.0 and 1.1 and the ACE SD Adapter Bottom and Top 1.1, whose four `REF**` holes are H1–H4 in the same places on all three (the Top's footprint had no library name either). Made and ordered revisions were cleaned up too: the change is only to the PCB file, and a plot of every copper, paste, silkscreen, mask, outline and drill layer before and after is the same image. Only the mask layers' Gerber X2 attributes, which tag each hole pad with its reference, would read the new names. The production zips stay as JLCPCB received them.

**The generated logos on the boards, 2026-11-14.** Every revision not yet made now prints its logo exactly as `Tools/logos/generate.py` draws it. KiCad keeps a copy of each footprint in the PCB, so when the library's logos were redrawn from Bebas Neue the boards still carried the older traced copies. `Tools/logos/embed.py` put the library's logo into each of the 2 revisions here (ACE Board 1.1, ACE CF Adapter 1.1), keeping the centre of the print where it was, and its check in `derived-check.py` keeps them in step. The difference is under 0.02 mm on each, below what the silkscreen prints. `Tools/revision-audit/gproof.py` shows only the front silkscreen changed on each. Made revisions keep the logo they were made with.

**Title blocks, 2026-11-14.** Every schematic's and PCB's title block names the family as it is: `AC6502 <Board>`, not `6502 <Board>`, on all 6 revisions, the made ones included. The ACE RAM Patch's read `ACE RAM Patch`, with no family name. The title block is drawing-sheet text, which no Gerber layer carries: every PCB plots exactly as before (`Tools/revision-audit/gproof.py`), so no board and no label changed, and the made revisions' production zips are as JLCPCB received them. The schematic PDFs are regenerated. The production zip of each revision not yet made (2) is named from the title, so it is now `AC6502_<Board>_<Rev>.zip`, its contents unchanged. The board logos still read "6502". `Tools/revision-audit/audit.py` checks the titles.

**Reference text size, 2026-11-14.** Every reference printed on the silkscreen of a revision not yet made is 1.0 mm high and wide, with a 0.15 mm stroke, as 970 of the family's 991 already were. `Tools/revision-audit/audit.py` checks it. Resized: the ACE Board 1.1's BT1 (from 1.4 mm) and the ACE CF Adapter 1.1's J2 (from 1.27 mm with a 0.254 mm stroke). Each grew or shrank about its own centre, clear of pads and other silk. Silk only: no copper moved, and no label changed. The made revisions keep their silk as made.

**IC designators and values, 2026-11-13.** On every revision not yet made, each IC's designator sits centred at one short end of its footprint, the text running along that end, and a through-hole IC's value sits at the other end. Where the centre is taken, the text is aligned to the end's left or right edge. A surface-mount IC's value is hidden, because a small package leaves no room for it. A ZIF socket's texts sit on its silk outline, not its lever. `Tools/revision-audit/audit.py` checks the values. The ACE Board 1.1 already follows the rule, and the ACE CF Adapter 1.1 has no IC, so nothing here changed.

**The board logo's place, 2026-11-13.** Every board logo on a revision not yet made sits in one place for its kind of board. A card's or cart's logo reads bottom to top on the left, 2.5 mm from the edge and centred on the body; any other board's runs along its edge on the line of that edge's corner holes, centred or with its end 11.5 mm from the corner (`Tools/logos/standard.json`, checked by `Tools/logos/placement.py`). Moved, each by at most 2.5 mm: ACE Board 1.1 and ACE CF Adapter 1.1. Silk only: no copper moved, DRC is unchanged, and no label changed. The made revisions keep their logos where they are.

**JLCPCB's order-number marker, 2026-11-13.** The `JLCJLCJLCJLC` text is gone from the silkscreen of every revision not yet made: ACE Board 1.1 and ACE CF Adapter 1.1. It told JLCPCB where to print its order number. JLCPCB stopped printing order numbers in May 2026, and its help page now asks for the text not to be there. Only the front silkscreen changed, so no label did. The made revisions keep the text, which JLCPCB ignores.

**Schematic drawing, 2026-11-06.** Every schematic's 6502 bus, cart and card connectors are drawn one way, made revisions included: a short wire and a global label on each used pin, a no-connect flag on each unused one, and GND and VCC as global labels. Bus lines, bus entries and local labels for the bus are gone. Each label's name matches the board's silk. Where pins 4 and 6 carry `EXP1` and `EXP0`, or a cartridge grounds them, a note on the schematic says what `HRDB` does with them (see the README's *Extra pins*). No netlist changed, so no board did: the schematic PDFs are regenerated, and a few PCB files carry the new net names, as text only.

### ACE CF Adapter

**Rev 1.1** (drawn, not yet made; Rev 1.0 is sold first)

- Surface-mount parts, so JLCPCB can assemble the board as it does the ACE SD Adapter (owner, 2026-11-20). D1 is the ACE SD Adapter Top's `ACT` LED, a red 0805 (Lite-On LTST-C170KRKT), and R1–R5 are 0805 resistors (YAGEO RC0805FR), each with an LCSC number. The circuit is Rev 1.0's: the same parts on the same nets, in smaller packages. The CF socket was surface mount already, though its footprint was marked through-hole; it is now marked surface-mount, as its pads are, so JLCPCB's placement file includes it. J1, the right-angle header into the ACE Board, stays through-hole and is hand-soldered, as on the ACE SD Adapter Bottom. Placed and routed by the owner (2026-11-20).
- Annotated properly: `J21` is now `J1`, and `J3` is now `J2`. Rev 1.0 was never annotated, so those two numbers came from another project.
- The CF socket has an LCSC source, [C2962036](https://www.lcsc.com/product-detail/C2962036.html) (HOAUC HYCW01-CF50-395B), and JLCPCB's parts library lists it as an Extended part, with 457 in stock on 2026-11-04. On its datasheet it matches the footprint: 50 pads at 0.635 mm, locating holes 38.78 mm apart against the footprint's 38.74, and hold-down tabs in the same place. It hasn't been fitted to a board yet, so the first Rev 1.1 build will prove it.

**Rev 1.0**

- Initial release, and the board on sale. `Hardware/ACE CF Adapter/Rev 1.0/` and `Production/ACE CF Adapter/Rev 1.0/` match the boards JLCPCB made (order Y89). The Gerbers and drill files in the production zip are byte-for-byte what JLCPCB received. Its CF socket is hand-soldered: `101D-TAAB-R01`, in [BOM.md](BOM.md#ace-cf-adapter).

### ACE SD Adapter Bottom

**Rev 1.1**

- New board (owner, 2026-11-13): an SD card that the stock BIOS sees as the ACE CF Adapter's CompactFlash card, so a builder gets SD storage with no change to the BIOS. It takes the ACE CF Adapter's place on the ACE Board's `STORAGE` header, with the CF Adapter's outline, holes and connector. A Raspberry Pi Pico 2 module, on header pins, answers the eight CompactFlash registers through a 74LVC4245A (data, at 5 V on the bus) and a 74LVC541 (controls), with a 16 MB built-in drive (W25Q128JVFIQ) that answers when no card is in. The SD card socket is on the ACE SD Adapter Top, which stacks on this board through two 1x6 headers (J7 and J9 here). Its circuit is the COB Storage Card Pro 1.1's, part for part.
- It starts at Rev 1.1, as every new board in the family does (owner, 2026-11-13), so the family's boards stay one set of Rev 1.1s.
- First drawn with an RP2350A on the board; redrawn on a Pico 2 module, and split into two stacked boards so a full-size SD socket fits beside the module (owner, 2026-11-19).
- Its firmware is the ASDA Controller 1.0.0, in [`Firmware/ASDA Controller/`](./Firmware/ASDA%20Controller/), with the `.uf2` to flash onto the Pico 2.
- Drawn and placed; routed by the owner (2026-11-20). Made by JLCPCB (order Y105, ordered 2026-11-28), its surface-mount parts assembled; built by the owner. On an ACE on 2026-12-08 and 9 it passes its bench test at 1 and 2 MHz, on its built-in drive and an SD card ([Bench/LOG.md](Bench/LOG.md)).

### ACE SD Adapter Top

**Rev 1.1**

- New board (owner, 2026-11-19): the ACE SD Adapter Bottom's top board. It carries the full-size SD card socket, the medium and activity LEDs, and an AP2112K-3.3 that runs the SD card, on the Bottom's outline and holes. Its two 1x6 pin headers (J8 and J10), underneath, plug into the Bottom's sockets.
- Drawn and placed; routed by the owner (2026-11-20). Made by JLCPCB (order Y106, ordered 2026-11-28), its surface-mount parts assembled, with U5 turned to 270° in JLCPCB's placement review; built by the owner and run with the Bottom on 2026-12-08.

### ACE Alliance RAM Patch

**Rev 1.0**

- New board (owner, 2026-11-28), separate from the ACE RAM Patch: the ACE Board's 32 KB RAM, an Alliance AS6C62256, with its data pins behind a buffer. It plugs into U7's socket in place of the RAM, which moves to the patch's own socket, U1. `J1`, the plug, meets U7's socket pin for pin, and every pin passes straight through to U1 except D0–D7. The RAM's data pins go to the A side of U2, a 74HCT245, and `J1`'s D0–D7 to its B side. U3, a 74HC00, makes U2's controls from U7's own signals: U2 is on only while the RAM is selected (`A15` low) and `RB` or `WB` is low, and it drives the bus only during a read. The 74HCT245's TTL inputs take the Alliance's high outputs, which it guarantees only to 2.4 V. C1–C3 decouple U1–U3; C1 is left off for the first test of the RAM on the patch.
- U1's socket sits 5.08 mm right of `J1`, so its two rows of pins fall between `J1`'s, and the board is 48.52 × 37.62 mm. `J1` is two strips of 2.54 mm machined round pins on `6502 Parts:DIP-28 Plug`, the RTC Adapter's plug footprint (owner, 2026-11-28): the DIP's long pads, with a courtyard round each row of pins only and no 3D model. `J1`'s right-hand row lies inside U1's socket, so `J1` is soldered first and trimmed flush ([BOM.md](BOM.md#build-notes)). DRC excludes the 25 items this stacking makes, each with its reason in the project file: the courtyard round `J1`'s right-hand row overlaps U1's, those 14 pins sit inside U1's courtyard, and the two footprints' silkscreen lines cross along the top edge.
- Drawn and placed (2026-11-28); routed by the owner the same day. Made by JLCPCB (order Y104, ordered 2026-11-28, PCBs only) and built by the owner; not yet tested.

### ACE RAM Patch

**Rev 1.1**

- Replaces Rev 1.0, and fixes the bank register's decode. Rev 1.0 stopped the latches pulsing while the bus was idle, but still loaded a latch on any write to `$8300`–`$83FE` and `$80FF`–`$82FF` (and the same in the `$8400` window), not only on `$83FF` and `$87FF`: one of its gates NANDed two active-low terms, which ORs them. Rev 1.1 combines them with a NOR, the same eight gates as the ACE Board 1.1 (a 74HC00 and a 74HC02), so each latch loads only on a write to its own bank register while `PHI2` is high. `Tests/check-schematics.mjs` fails on Rev 1.0's decode and passes Rev 1.1's.
- Takes the place of both U12 and U13, chips and sockets, soldered underneath the ACE on pin headers, front side up, because the signals the fix needs (`A8`, `A9` and U17's output) never reach U13's socket, which is all Rev 1.0 plugged into.
- Tested on 2026-11-03. `Hardware/ACE RAM Patch/Rev 1.1/` and `Production/ACE RAM Patch/Rev 1.1/` match the boards JLCPCB made (order Y99). The Gerbers and drill files in the production zip are byte-for-byte what JLCPCB received.

**Rev 1.0**

- Initial release. Boards were made, and testing showed its decode is wrong, so don't fit one: use Rev 1.1. `Hardware/ACE RAM Patch/Rev 1.0/` and `Production/ACE RAM Patch/Rev 1.0/` match the boards JLCPCB made (order Y94). The Gerbers and drill files in the production zip are byte-for-byte what JLCPCB received.

### ACE Board

**Rev 1.1**

- Fixes the gating of the `LOADL` and `LOADH` latch-enable signals for the 74HC573 latches (`U21`, `U22`) that drive the AS6C4008 banked SRAM. In Rev 1.0 the final two decode gates (`U13C`/`U13D`) were NANDs, which left the latches pulsing while idle and allowed spurious loads on reads, so the latches never reliably held a bank value.
- The fix replaces the final NAND stage with a NOR function: `LOADL = NOR(SEL_L, WB)` and `LOADH = NOR(SEH_L, WB)`, holding each latch enable low out of window and only pulsing on an in-window write. This makes banked RAM work correctly with no firmware change.
- Implemented with one 74HC02 quad NOR beside the 74HC00 `U12`. Rev 1.0's second 74HC00 in this path is gone, and its designator, `U13`, now belongs to the 74HC02. Every gate of both chips is in use — the same eight gates as the ACE RAM Patch Rev 1.1: `U12A` makes `/(A9·A8)`; `U13C` NORs it with `U17`'s `/(A0–A7)` to select the bank register; `U13D` makes IO1 from `IO1B` and `U12D` makes `B18` from `IO2B`; `U12B` and `U12C` combine the select with IO1 and with `B18`; and `U13A` and `U13B` NOR those with `WB` to make `LOADL` and `LOADH`.
- Fixes the bank register's address decode. `U12B` combined `/(A9·A8)` (`U12A`) and `/(A0–A7)` (`U17`) with a NAND, which ORs the two conditions, so each latch also loaded on every write to `$8300`–`$83FE` and `$80FF`, `$81FF`, `$82FF` (and the same in the `$8400` window). `U13C` now combines them with a NOR, so each latch loads only on a write to `$83FF` or `$87FF`.
- `J1`, PHI2 SELECT, picks the CPU clock as on Rev 1.0: 1 MHz on pins 1 and 2, the standard, or 2 MHz on pins 2 and 3, at the builder's risk (tested 2026-11-11). Its middle pin is `PHI2` for the 65C02, the VIA, the ACIA, the SID and both slots, so the SID follows the CPU's clock. On Rev 1.0 the SID stays on U5's 1 MHz output (Q3) whatever `J1` says, and at 2 MHz it answers only every other access. Rev 1.1 was first drawn 1 MHz only, with `J1` removed (2026-09-24); The 2 MHz tests of 2026-11-11 brought it back.
- Adds the ACIA's optional crystal parts, as on the COB Serial Card: `R38` (1M) across XTLI and XTLO through solder jumper `JP1`, and `C32` (22 pF) from XTLI to ground through `JP2`. Both jumpers ship open, for the R6551AP. Close both for a Rockwell R65C51P1 or R65C51P2, whose oscillator won't start on a bare crystal (an R65C51P2 ran clean this way on a Serial Card on 2026-11-11), or for a WDC W65C51.
- U14, the 74HC00 that makes `RB` and `WB` from `PHI2` and `RWB`, and U7's `/OE` (pin 22), on `RB`, are as on Rev 1.0. U7's value is `HM62256LP-70`, the Hitachi the parts list orders for both revisions, where Rev 1.0's silkscreen says `AS6C62256` (owner, 2026-11-28). Rev 1.1 was drawn with a 74HCT00 at U14 (2026-11-11) and with U7's `/OE` on the inverted `RWB`, the one-wire fix (2026-11-23), after an Alliance AS6C62256 at U7 misread on the bench. Both came out on 2026-11-28 (owner), when the RAM became the Hitachi, which hasn't misread in testing.
- Adds `D4` (BAT85) between the video card's `/INT` (U3 pin 16) and `IRQB`, cathode toward U3. The Pico9918 drives `/INT` high as well as low, and without the diode it held `IRQB` high against every other interrupt source.
- Adds `R37`, a 10kΩ pull-up on `RESB`. The AB Controller firmware now only ever pulls `RESB` low, so the DS1511Y and cards on `CART` and `BUS` can reset the machine too.
- Adds `R39` and `R40`, 10kΩ pull-ups from `PS2CLK` and `PS2DATA` to `VCC` beside the PS/2 socket, `J13` (2026-11-22). Rev 1.0's PS/2 lines rest on the ATmega's internal pull-ups alone (about 20–50 kΩ), so a spike coupled from elsewhere on the board can cross the input threshold as a false clock edge and corrupt a key. The AB Controller firmware ignores such edges, and the resistors make the lines stiff enough that few spikes reach it. With the internal pull-up in parallel, each line sees about 7.5 kΩ, within a PS/2 host's usual range.
- Has no diode in the power path: the barrel jack (`J16`) goes straight to the power switch (`SW68`), so `VCC` gets the supply's full 5 V. Rev 1.1 was drawn with a 1N5819 (`D5`) there, against a reversed supply, but it dropped `VCC` to about 4.6 V, close to the 4.5 V floor of several parts and inside the DS1511Y's power-fail range, and it came out on 2026-11-16 (owner). Use a centre-positive 5 V supply, as on Rev 1.0.
- `Tests/check-schematics.mjs` checks the address decoding of Rev 1.1, and of Rev 1.0 with the ACE RAM Patch Rev 1.1 fitted, in every bus state. See [Checking the schematics](README.md#checking-the-schematics).
- Some pull-up resistors changed from 1kΩ to 10kΩ: `R2`–`R5` and `R27` are now 10kΩ. With a 1kΩ pull-up, a device that pulls `IRQB` low sinks 5 mA, more than the 3.2 mA that the W65C22's and W65C21's IRQ outputs are rated for; every CPU board in the family uses 10kΩ.
- Removes Rev 1.0's `R1`, the `SOB` pull-up. `SOB` is tied straight to VCC: it isn't on the bus, so nothing else drives it, and the W65C02S datasheet says an unused input-only pin is tied to VDD.
- Added `C31` (10µF electrolytic) at the power input for bulk decoupling capacitance.
- Keeps Rev 1.0's designators, so the two revisions can be compared part for part (owner, 2026-11-11: a part keeps its number from one revision to the next). Parts new in Rev 1.1 take numbers Rev 1.0 never used: `D4` and `D6` (BAT85), `R37` (the `RESB` pull-up), `R39` and `R40` (the PS/2 pull-ups), `C31` (the bulk capacitor) and `Y2` (the DS1501's crystal). The 74HC02 takes `U13`, the number of the Rev 1.0 74HC00 it replaces. A removed part's number is left unused. Rev 1.1 was re-annotated from 1 on 2026-09-24, and put back on 2026-11-11.
- The silkscreen says `SERIAL (DTE)` at `J12`, `MAX238CNG+` at `U10`, `ATmega1284` at `U6`, `ARMSID` at `U9`, `16 MHz` at `X1` and `1.8432 MHz` at `Y1`. Rev 1.0's say `DB9 MALE (DTE)`, `MAX238xNG+`, `ATmega1284-P`, `6581`, `16MHz` and `1.8432 Mhz`. Each now names the part the parts list orders, or the family's name for the connector, so the board says what to fit. `U18` says `DS1511Y / DS1501`, the two chips its socket takes, where Rev 1.0's says `DS1511Y`.
- J11 (`AUDIO L`) and J14 (`AUDIO R`) carry the SID's signal on their tip and ground on their sleeve (2026-11-15). Rev 1.0, and Rev 1.1 as first drawn, have them the wrong way round: Switchcraft's drawing for the PJRAN1X1U jacks puts the sleeve, ground, on the centred slot nearest the board edge (pad 1 of the `RCA Jack White` footprint) and the tip, the signal, on the two holes behind it (pads 2, the tip and its shunt), and the schematic drew the jacks with KiCad's `Conn_Coaxial` symbol, whose pin 1 is the centre contact, so the signal reached the sleeve. They now use the family's `RCA Jack White` symbol, as every other board's RCA jack does; no wire moved on the schematic, and the signal is routed to the jacks' pads 2 by the owner (2026-11-15). J15, the `AUDIO` header, was always right.
- Takes a DS1501 at `U18` as well as the DS1511Y (2026-11-20). The DS1511Y ($41.36 at Digi-Key, 2026-11-19) is a DS1501 with a 32.768 kHz crystal and a lithium cell in one module: the same registers, NVRAM and pinout, except that the module has no pins at 2, 3, 21 and 25, where the DS1501 has its crystal (`X1`, `X2`), a second ground and `VBAT`. Rev 1.1 adds `Y2`, a 6 pF crystal (Abracon AB26T), on pins 2 and 3, and ties pins 21 and 25 to GND, as the datasheet asks when `VBAUX` is the only backup. Either chip runs in the socket, with no jumper. With a DS1501 the CR2032 is its only backup, and its Crystal Select bit is cleared by the BIOS from 1.8 and 2.2.0 on ([6502-BIOS #4](https://github.com/acwright/6502-BIOS/issues/4)); `BOM.md`'s build notes have both. The DS1501 option is untested, so it is not part of the label.
- Removes Rev 1.0's `J5`, the `VDD` header for a real SID's 12 V supply, which the standard build never provided and which was never tested. `U9` pin 28 is left unconnected: the ARMSID needs nothing there. Its number, `J5`, is left unused.
- Adds `D6` (BAT85) between the VIA's interrupt output (U2 pin 21) and `IRQB`, cathode toward U2, with the solder jumper `JP3` across it, shipped bridged (2026-12-02): the GPIO Card's circuit. The W65C22N's output is open-drain and works as shipped. A W65C22S drives its output high as well as low, so on Rev 1.0, where the VIA is wired straight to `IRQB`, it would hold the line high against every other interrupt source; on Rev 1.1, cut `JP3` and it can be fitted. `D5`, an earlier draft's power diode, stays unused.
- The silkscreen and the schematic name U1 `W65C02S` and U2 `W65C22N`, the WDC parts the parts list orders, where Rev 1.0's say `65C02` and `65C22` (2026-12-02).

**Rev 1.0**

- Initial release, ordered from JLCPCB on 2026-05-13.
- `Hardware/ACE Board/Rev 1.0/` and `Production/ACE Board/Rev 1.0/` match that order, so their designators are the ones on the silkscreen. The Gerbers and drill files in the production zip are byte-for-byte what JLCPCB received.
