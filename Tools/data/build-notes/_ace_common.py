"""What both ACE build guides print about the boards, the jumpers and the programmed parts."""
import re
from guide import *  # noqa: F401,F403

NEEDS = {
    ('ACE Board', '1.0'): 'Changes 1–7 in this guide; 8 and 9 are optional',
    ('ACE RAM Patch', '1.1'): 'Change 7 fits it. Never fit a Rev 1.0 patch: its decode is wrong',
    ('ACE CF Adapter', '1.0'): 'Nothing: build it from its parts list. Its silkscreen calls the STORAGE plug J21 and the CF socket J3',
    ('ACE Board', '1.1'): 'Nothing by hand: Rev 1.1 makes every Rev 1.0 change on the PCB',
    ('ACE CF Adapter', '1.1'): 'Nothing by hand. Made for JLCPCB assembly; J1, the STORAGE plug, is soldered by hand',
    ('ACE SD Adapter Bottom', '1.1'): 'Nothing by hand. Flash the ASDA Controller firmware into its Pico 2. In place of the CF Adapter',
    ('ACE SD Adapter Top', '1.1'): 'Nothing by hand. Stacks on the Bottom and carries the SD card socket',
}


BIOS = 'BIOS 2.2.0 or later'


def rtc(rev):
    """What U18 takes: on the boards page in the Rev 1.0 guide, with the parts that matter in the Rev 1.1 guide."""
    return f'''<p><b>The RTC</b>, U18, takes a DS1511Y+, the part every ACE has been tested with, or the RTC Adapter from AC6502-COB, a DS1501 and its crystal on a plug{", or, on Rev 1.1 only, a DS1501YN+, which runs on the board's crystal Y2" if rev == "1.1" else ""}. Both alternatives are untested. With either, keep the CR2032 in BT1, its only backup, and use {BIOS}, which clears the DS1501's Crystal Select bit at every boot.</p>'''


JOYSTICKS = """<h3>Joysticks</h3>
<p>A DB-9 stick goes in J6 (JOYSTICK A) or J8 (JOYSTICK B). The <b>GPIO Helper</b> from AC6502-COB, with its D-pad and four buttons, goes on the box headers instead, J10 (PORT A) or J9 (PORT B): they carry the same lines, so use one or the other on a port. Join the helper's J1 (PORT A) to the header with a 12-way ribbon cable, and leave its J2 empty: that side and its eight LEDs are for experimenting with the 65C22, the BIOS doesn't use them, and the LEDs load the lines the keyboard shares. <code>JOY(1)</code> reads PORT B and <code>JOY(2)</code> PORT A.</p>"""


def boards_page(G):
    rev = G['rev']
    lab = labels(G['boards'])
    rows = []
    for repo, board, r in G['boards']:
        status, label = lab.get((repo, board, r), ('', ''))
        status = re.sub(r'^Made\. Yes, ', 'Made, tested ', status)
        rows.append([f'<b>{board}</b>', r, f'<b>{label}</b>. {status}', NEEDS[(board, r)]])
    bios = BIOS
    other = ('The ACE SD Adapter, the CF Adapter\'s SD-card replacement, has only a Rev 1.1, and is in the ACE Rev 1.1 '
             'guide. Its two boards take the CF Adapter\'s place on the STORAGE header, on either ACE Board.' if rev == '1.0' else
             'An ACE Board Rev 1.0 is in the ACE Rev 1.0 guide: it needs hand work this guide doesn\'t cover. The ACE CF '
             'Adapter Rev 1.0 and Rev 1.1 are the same circuit, and either fits either ACE Board.')
    return f'''
{h2(None, "The boards in this build")}
{table(["Board", "Rev", "Label", "What it needs"], rows, ["92pt", "26pt", "150pt", None])}
<p style="margin-top:4pt">{other} The label says how far each board is proven: <b>Tested</b> on a built board, a <b>Proven design</b> copied from tested circuits, or <b>Untested</b>.</p>
{rtc(rev) + JOYSTICKS if rev == "1.0" else ""}
{h2(None, "Jumpers and switches to set before the first power-on")}
{jumper_table([(repo, b, r) for repo, b, r in G['boards']])}
<p style="margin-top:4pt"><b>SW69, IO ENABLE:</b> all eight switches on. Each switch is one I/O window, IO1 to IO8; switching one off hides that card from the BIOS.</p>
{h2(None, "The programmed parts")}
{table(["Part", "Program it with", "How"], [
    ["U8, AT28C256", f"{bios}, from AC6502-BIOS", "An EEPROM programmer, such as a TL866, before the chip goes in its socket"],
    ["U6, ATmega1284", "The AB Controller firmware in this repository", "Out of its socket, in a TL866-class programmer, with PlatformIO: <code>pio run -e atmega1284 -t upload</code> in <code>Firmware/AB Controller/</code>. It writes the fuses too" + (". Change 5 has the details" if rev == "1.0" else "")],
    ["U3, the video card", "A PICO9918 PRO v2.0 running AC6502-PICOVDP v1.0.0", "Solder a header pin into its <code>MDE1</code> pad, then load the release's <code>.uf2</code> with <code>picotool</code>: the README's <i>Video card</i> section has each step"],
] + ([["The ACE SD Adapter's Pico 2", "The ASDA Controller firmware in this repository", "Lift the Top off, hold BOOTSEL and copy <code>ASDA Controller.uf2</code> to the drive that appears"]] if rev == "1.1" else []), ["98pt", "150pt", None])}
'''
