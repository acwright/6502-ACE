"""The ACE Rev 1.1 build guide: the ACE Board Rev 1.1, with the ACE CF Adapter Rev 1.1 or the ACE SD Adapter Rev 1.1.
Rev 1.1 makes every Rev 1.0 change on the PCB, so the guide has no hand work: it gives the parts that matter, the
jumpers, the programmed parts, the meter check and the first power-on. forge's build-notes/guides.py builds it into
Docs/Build Guide/Rev 1.1/ACE Build Guide.pdf."""
from guide import *  # noqa: F401,F403
from _ace_common import boards_page, rtc, JOYSTICKS

GUIDE = {
    'computer': 'ACE',
    'rev': '1.1',
    'boards': [('ACE', 'ACE Board', '1.1'), ('ACE', 'ACE CF Adapter', '1.1'),
               ('ACE', 'ACE SD Adapter Bottom', '1.1'), ('ACE', 'ACE SD Adapter Top', '1.1')],
    'svgs': {'ace': ('ACE', 'ACE Board', '1.1')},
}

PARTS = [
    ['U7, the RAM', 'Hitachi HM62256LP-70, from Jameco (82472)', 'The parts list orders it. Don\'t substitute the Alliance AS6C62256 the silkscreen of older revisions named: it has misread on the family\'s machines, now and then returning a byte with one bit wrong.'],
    ['U14', '74HC00', 'The gate that makes the RAM\'s <code>RB</code> and <code>WB</code>, as the parts list says.'],
    ['U4, the ACIA', 'Rockwell R6551AP, from Jameco', 'Out of production. Leave JP1 and JP2 open for it. The stock BIOS works with it. A W65C51 needs JP1 and JP2 closed and is at the builder\'s risk: the stock BIOS doesn\'t work with it.'],
    ['U2, the VIA', 'W65C22N', 'Leave JP3 bridged for it. A W65C22S drives its interrupt high as well as low: cut JP3 to fit one.'],
    ['U9, the SID', 'ARMSID', 'Every tested build uses one. Rev 1.1 has no <code>VDD</code> header: the ARMSID needs nothing at pin 28.'],
    ['U3, the video card', 'PICO9918 PRO v2.0', 'Running AC6502-PICOVDP. RP2040 PICO9918 boards (v1.x) can\'t run it. Rev 1.1 has the <code>/INT</code> diode on the board, so the card goes straight in its socket.'],
    ['U18, the RTC', 'DS1511Y+, or a DS1501YN+, or the RTC Adapter', 'See <i>The RTC</i> below. Y2, the DS1501\'s 6 pF crystal, is fitted with any of them: lay its can flat on its pad and solder it there.'],
    ['U6', 'ATmega1284', 'The keyboard controller, programmed with the AB Controller firmware.'],
    ['BT1', 'CR2032 holder', 'The tested boards\' BAT-HLD-001-THM is obsolete; the parts list orders its listed continuation.'],
]


NONE = none('<b>Hand work: none.</b> Build each board from its Rev 1.1 parts list in <code>BOM.md</code>, set the jumpers on page 2, and program the parts listed there.')
NOT_MADE = info("<b>No ACE Board Rev 1.1 has been made yet.</b> This guide comes from its files, and the first build is checked against it. Each board's label, on page 2, says how far it is proven.")
POWER = warn("<b>Power:</b> use a center-positive 5 V supply only. The barrel jack goes straight to the power switch, so <code>VCC</code> gets the supply's full 5 V, and nothing on the board protects it from a reversed supply.")


def pages(G):
    p1 = f'''
<h1>ACE Rev 1.1: Build Guide</h1>
<p class="sub">How to build an ACE from Rev 1.1 boards. Rev 1.1 makes on its PCB every change the Rev 1.0 guide makes by hand, so a Rev 1.1 build needs its parts lists, the jumpers and the programmed parts on these pages, and nothing more.</p>
{NONE}
{NOT_MADE}
{render('ACE', 'ACE Board', '1.1', width='88%')}
<div class="cap" style="text-align:center"><b>The ACE Board Rev 1.1,</b> rendered from its PCB.</div>
{POWER}
<h3>Audio</h3>
<p>J11 (AUDIO L) and J14 (AUDIO R), the two RCA jacks, both carry the SID's one output, so a stereo amplifier's two inputs each get the sound. Either jack alone gives all of it, so one can be left off. J15, the AUDIO header, carries the same signal for a jack on a case: pin 1 the signal, pin 2 ground.</p>
{JOYSTICKS}
'''
    p3 = f'''
{h2(None, "The parts that matter")}
{table(["Where", "Fit", "Why"], PARTS, ["86pt", "150pt", None])}
<div style="margin-top:6pt">{rtc('1.1')}</div>
<h3>The clock</h3>
<p>X1, a 16 MHz can, clocks the ATmega, and U5 divides it for the 65C02, the VIA, the ACIA and the SID. J1, PHI2 SELECT, picks 1 MHz (pins 1 and 2), the speed every AC6502 is tested at, or 2 MHz (pins 2 and 3), at the builder's risk. On Rev 1.1 all four chips follow J1.</p>
<h3>The keyboard</h3>
<p>Fit the keyswitches after every socket and the underside parts, while the board still lies flat. R39 and R40 are 10 kΩ pull-ups on the PS/2 lines, fitted on Rev 1.1.</p>
{h2(None, "Check the board with the meter, with no power on")}
<p>Use the continuity beep, with every chip in its socket.</p>
{table(["From", "To", "What this checks", "Expect"], [
    ["J19 pin 1 (VCC)", "J19 pin 2 (GND)", "VCC and GND not shorted", "<b>No steady beep.</b> A short chirp is the capacitors charging"],
    ["U1 pin 8 (VCC)", "J19 pin 1", "The CPU has power", "Beep"],
    ["U1 pin 21 (GND)", "J19 pin 2", "The CPU has ground", "Beep"],
], ["92pt", "92pt", None, "150pt"])}
<div class="warn" style="margin-top:6pt"><b>A steady beep from VCC to GND:</b> don't power the ACE. Look for a chip in its socket the wrong way round, a solder bridge, or a part in the wrong holes.</div>
'''
    p4 = f'''
{h2(None, "First power-on")}
{boxes("SW69, IO ENABLE: all eight switches on.", "J1 on pins 1 and 2, J2 and J4 on pins 1 and 2, JP1 and JP2 open, JP3 bridged (page 2).", "A center-positive 5 V supply. Switch on.")}
<p>With the video card running AC6502-PICOVDP and BIOS 2.2.0, the screen shows the AC6502 logo, then <code>AC6502 BIOS v2.2</code>, <code>BASIC v2.0 30718 BYTES FREE</code> and the cards the BIOS found: <code>RAM RTC CF SER VIA SID VDP</code>. If <code>VDP</code> is missing, the card isn't running AC6502-PICOVDP.</p>
<h3>Which cards did the BIOS find?</h3>
<p>Type this at BASIC:</p>
<pre>PRINT PEEK(781)</pre>
<p>With everything fitted it prints <b>255</b>. Each card the BIOS doesn't find takes its own value off that total:</p>
<table style="width:auto"><tr><th>RAM, $8000</th><th>RAM, $8400</th><th>RTC</th><th>CF</th><th>Serial</th><th>VIA</th><th>SID</th><th>Video</th></tr>
<tr><td>1</td><td>2</td><td>4</td><td>8</td><td>16</td><td>32</td><td>64</td><td>128</td></tr></table>
<p style="margin-top:5pt">The CF value counts the storage card on either adapter: the ACE SD Adapter answers where the CF Adapter's card does.</p>
<h3>Does the banked RAM work?</h3>
<p>This program writes each bank of both windows and reads it back, then writes to the addresses next to the bank register and checks that the bank didn't move. It takes about a minute.</p>
<pre>NEW
10 E=0
20 FOR W=0 TO 1
30 D=32768+1024*W:R=D+1023
40 FOR B=0 TO 255:POKE R,B:POKE D,B:NEXT
50 FOR B=0 TO 255:POKE R,B:IF PEEK(D)&lt;&gt;B THEN E=E+1
60 NEXT
70 POKE R,7:POKE D,165:POKE R,8:POKE D,90:POKE R,7
80 FOR A=255 TO 767 STEP 256:POKE D+A,0:NEXT
90 POKE D+768,0:POKE D+1022,0
100 IF PEEK(D)&lt;&gt;165 THEN E=E+1000
110 NEXT W
120 IF PEEK(32768)&lt;&gt;165 THEN E=E+1000
130 PRINT "ERRORS:";E
RUN</pre>
<p>It should print <b>ERRORS: 0</b>. A count under 1000 means banks that don't hold their data; 1000 or more means a write moved the bank.</p>
<h3>Keyboard, serial and reset</h3>
{boxes("The keyboard types at BASIC.", "The reset button, SW70, restarts the machine to the same boot screen.", "Serial works at 19200 baud over a null-modem DB-9 cable: the ACE's port is wired as DTE.")}
'''
    return [p1, boards_page(G), p3, p4]
