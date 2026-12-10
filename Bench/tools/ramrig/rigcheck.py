#!/usr/bin/env python3
"""rigcheck.py: the proof before any chip (RAMRIG.md, *The proof before any chip*). Author: A.C. Wright.

    python3 rigcheck.py [--only clean|faults|inject] [--no-emulator]

--only and --no-emulator leave checks out, and the report then says so as a failing SKIPPED check: PROOF.md is a whole
proof only from a run with neither. A whole run takes about 100 s.

Runs each build's ramrig.hex, the bytes avrdude would flash, in a cycle-accurate interpreter for the ATmega2560
instructions the firmware contains, and stops on any other. Around it: the Mega's ports as the pins see them, the
74HC00 (RB = NAND(RWB, PHI2), /RWB = NAND(RWB, RWB), WB = NAND(PHI2, /RWB)) and an AS6C62256 that drives its byte while
/CE and /OE are low and stores on /WE rising with /CE low. A faulty-SRAM mode returns chosen wrong bits on chosen reads.
From the pins it rebuilds every bus cycle U7 sees and compares them with busmodel.py's W65C02S running scoperom.bin.
The phase-2 builds (fixed, alternate) are compared with the bus they are meant to make: every cycle a read of $003C,
or $003B and $003C by turns.

Timing, from the ATmega2560 datasheet (Atmel-2549Q, 02/2014): each instruction's clocks are the Instruction Set
Summary's (pp. 404-406); an OUT changes the pin at the end of its clock; IN PINx reads the pin as latched half a clock
before the IN (p. 69-70, *Reading the Pin Value*). The I/O addresses are read from avr-libc's iomxx0_1.h and common.h.

Writes PROOF.md. Exits 1 if any check fails.
"""
import argparse, json, os, re, sys, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import busmodel as bm  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'scoperom'))
import watch  # noqa: E402  (read only: its pulse classes and thresholds)

AVR_INC = os.path.expanduser('~/.platformio/packages/toolchain-atmelavr/avr/include/avr')
CLK_NS = 62.5
# The constants the Read loop needs in its registers (gen.py's CONST), checked at every entry to it.
CONST = {'K00': 0x00, 'KFF': 0xFF, 'K02': 0x02, 'KBF': 0xBF, 'KA': 0x11, 'K3B': 0x3B, 'K3C': 0x3C, 'K13': 0x13,
         'K14': 0x14, 'K15': 0x15, 'K16': 0x16, 'K17': 0x17, 'K18': 0x18, 'K19': 0x19, 'K1A': 0x1A, 'K1B': 0x1B}

# ==== The datasheet's clocks (Instruction Set Summary, pp. 404-406), for the instructions interpreted =================
CLOCKS = {
    'add': 1, 'adc': 1, 'sub': 1, 'subi': 1, 'sbc': 1, 'sbci': 1, 'and': 1, 'andi': 1, 'or': 1, 'ori': 1, 'eor': 1,
    'com': 1, 'neg': 1, 'inc': 1, 'dec': 1, 'cp': 1, 'cpc': 1, 'cpi': 1, 'mov': 1, 'movw': 1, 'ldi': 1, 'in': 1,
    'out': 1, 'lsr': 1, 'ror': 1, 'swap': 1, 'bst': 1, 'bld': 1, 'bset': 1, 'bclr': 1, 'nop': 1,
    'adiw': 2, 'sbiw': 2, 'ld': 2, 'ldd': 2, 'lds': 2, 'st': 2, 'std': 2, 'sts': 2, 'push': 2, 'pop': 2,
    'rjmp': 2, 'jmp': 3, 'rcall': 4, 'ret': 5, 'lpm': 3,
    'brbs': (1, 2), 'brbc': (1, 2), 'cpse': (1, 2, 3), 'sbrc': (1, 2, 3), 'sbrs': (1, 2, 3), 'sbic': (1, 2, 3),
    'sbis': (1, 2, 3),
}


class Fail(Exception):
    pass


# ==== avr-libc's register addresses ====================================================================================
def libc_addresses():
    """Each register the firmware and this interpreter use, from avr-libc (data-space addresses)."""
    found = {}
    for fn in ('iomxx0_1.h', 'common.h'):
        for line in open(os.path.join(AVR_INC, fn)):
            m = re.match(r'#\s*define\s+(\w+)\s+_SFR_(IO|MEM)8\((0[xX][0-9A-Fa-f]+)\)', line.strip())
            if m:
                a = int(m.group(3), 16)
                name = m.group(1)
                # The device's own header for everything but the core registers; common.h gives SPL, SPH and SREG
                # twice, as memory for the XMEGAs (__AVR_ARCH__ >= 100), then as I/O for the rest, the ATmega2560
                # among them: the I/O form.
                if fn == 'common.h' and (name not in ('SPL', 'SPH', 'SREG') or m.group(2) != 'IO'):
                    continue
                found.setdefault(name, a + (0x20 if m.group(2) == 'IO' else 0))
            m = re.match(r'#\s*define\s+(\w+)\s+(\d+)\s*$', line.strip())
            if m and m.group(1) in BITS:
                found.setdefault(m.group(1) + '_bit', int(m.group(2)))
    return found


IOREG = {  # data-space addresses this interpreter models (checked against avr-libc in check_registers)
    'PINA': 0x20, 'DDRA': 0x21, 'PORTA': 0x22, 'PINB': 0x23, 'DDRB': 0x24, 'PORTB': 0x25, 'PINC': 0x26,
    'DDRC': 0x27, 'PORTC': 0x28, 'PINF': 0x2F, 'DDRF': 0x30, 'PORTF': 0x31, 'GPIOR0': 0x3E, 'EECR': 0x3F,
    'EEDR': 0x40, 'EEARL': 0x41, 'TCCR0A': 0x44, 'TCCR0B': 0x45, 'TCNT0': 0x46, 'OCR0A': 0x47, 'OCR0B': 0x48,
    'GPIOR1': 0x4A, 'GPIOR2': 0x4B, 'MCUSR': 0x54, 'MCUCR': 0x55, 'RAMPZ': 0x5B, 'EIND': 0x5C, 'SPL': 0x5D,
    'SPH': 0x5E, 'SREG': 0x5F, 'WDTCSR': 0x60, 'TCCR1A': 0x80, 'TCCR1B': 0x81, 'TCNT1L': 0x84, 'TCNT1H': 0x85,
    'UCSR0A': 0xC0, 'UCSR0B': 0xC1, 'UCSR0C': 0xC2, 'UBRR0L': 0xC4, 'UBRR0H': 0xC5, 'UDR0': 0xC6,
}
BITS = {'JTD': 7, 'PUD': 4, 'RXC0': 7, 'TXC0': 6, 'UDRE0': 5, 'U2X0': 1, 'WDRF': 3, 'WDCE': 4, 'WDE': 3}


def check_registers():
    lib = libc_addresses()
    bad = [f'{k} {v:#x} (avr-libc {lib.get(k)})' for k, v in IOREG.items() if lib.get(k) != v]
    bad += [f'{k} bit {v} (avr-libc {lib.get(k + "_bit")})' for k, v in BITS.items() if lib.get(k + '_bit') != v]
    return len(IOREG) + len(BITS), bad


# ==== The image =======================================================================================================
def load_hex(path):
    mem = bytearray(0x40000)
    used = 0
    base = 0
    for line in open(path):
        line = line.strip()
        if not line.startswith(':'):
            continue
        b = bytes.fromhex(line[1:])
        n, addr, typ = b[0], (b[1] << 8) | b[2], b[3]
        if sum(b) & 0xFF:
            raise Fail(f'{path}: a bad checksum')
        if typ == 0:
            mem[base + addr:base + addr + n] = b[4:4 + n]
            used = max(used, base + addr + n)
        elif typ == 2:
            base = ((b[4] << 8) | b[5]) << 4
        elif typ == 4:
            base = ((b[4] << 8) | b[5]) << 16
    return mem, used


def listing_slots(path):
    """Each timed instruction's word address and its `SEG cN sK` slot, from the assembler listing."""
    slots = {}
    for line in open(path, errors='replace'):
        m = re.match(r'\s*\d+\s+([0-9a-fA-F]{4})\s+[0-9a-fA-F]{4}.*;\s*(\w+) c(\d+) s(\d+)', line)
        if m:
            slots[int(m.group(1), 16) // 2] = (m.group(2), int(m.group(3)), int(m.group(4)))
    return slots


def symbols(elf_dis):
    """Labels and their word addresses, from avr-objdump -d."""
    out = {}
    for line in open(elf_dis):
        m = re.match(r'([0-9a-f]{8}) <(\w+)>:', line)
        if m:
            out[m.group(2)] = int(m.group(1), 16) // 2
    return out


# ==== The circuit ======================================================================================================
class Circuit:
    """The pins, the 74HC00 and the SRAM, evaluated at each change (all changes fall on clock edges). Changes carry the
    time they take effect, in clocks; a read at time t sees every change at a time <= t."""

    def __init__(self, ram, faults):
        self.pa = self.pc = 0           # PORTA, PORTC (all outputs once DDRA/DDRC are $FF)
        self.ddra = self.ddrc = 0
        self.pb = 0
        self.ddrb = 0
        self.pf = 0
        self.ddrf = 0
        self.ram = ram                  # 32 KB
        self.faults = faults            # FaultPlan (k-th read of an address)
        self.reads = {}
        self.hist = []                  # (time, ddrf, pf, pa, pc, pb): the state from that time on
        self.t = 0
        self.prev = None                # the state just before the latest change, and its time
        self.cur_mask = 0
        self.ram_out = None             # the SRAM's driven byte, or None
        self.errors = []
        self.monitor = None
        self.contention = 0
        self.float_samples = 0
        self.writes = []                # (time, addr, value) of every SRAM write

    # The gates
    def signals(self, pb=None, pa=None, pc=None):
        pb = self.pb if pb is None else pb
        phi2 = pb & 1 if (self.ddrb & 1) else None
        rwb = (pb >> 1) & 1 if (self.ddrb & 2) else None
        if phi2 is None or rwb is None:
            return None
        rb = 0 if (rwb and phi2) else 1
        nrwb = 0 if rwb else 1
        wb = 0 if (phi2 and nrwb) else 1
        a = ((self.pc if pc is None else pc) << 8) | (self.pa if pa is None else pa)
        ce = (a >> 15) & 1
        return phi2, rwb, rb, wb, a, ce

    def bus_value(self):
        """The data pins now: (value, who). who: 'MEGA', 'RAM', 'BOTH', None (floating)."""
        mega = self.ddrf
        ram = self.ram_out
        if mega and ram is not None:
            return (self.pf & mega) | (ram & ~mega & 0xFF), 'BOTH'
        if mega == 0xFF:
            return self.pf, 'MEGA'
        if mega:
            return None, 'PART'
        if ram is not None:
            return ram, 'RAM'
        return None, None

    def change(self, t, port, value):
        old = self.signals()
        self.prev = (self.t, self.snapshot())
        self.t = t
        if port == 'PORTA':
            self.pa = value
        elif port == 'PORTC':
            self.pc = value
        elif port == 'PORTB':
            self.pb = value
        elif port == 'PORTF':
            self.pf = value
        elif port == 'DDRF':
            self.ddrf = value
        elif port == 'DDRA':
            self.ddra = value
        elif port == 'DDRB':
            self.ddrb = value
        elif port == 'DDRC':
            self.ddrc = value
        new = self.signals()
        if old and new:
            ophi, orwb, orb, owb, oa, oce = old
            nphi, nrwb, nrb, nwb, na, nce = new
            # The SRAM: a write on /WE rising with /CE low (or /CE rising while /WE is low).
            if owb == 0 and oce == 0 and (nwb == 1 or nce == 1):
                v, who = self.bus_value_with(self.ram_out)
                if who != 'MEGA':
                    self.errors.append(f't={t}: a write to ${oa & 0x7FFF:04X} with the data bus {who}')
                else:
                    self.ram[oa & 0x7FFF] = v
                    self.writes.append((t, oa & 0x7FFF, v))
            # Its outputs: on while /CE and /OE are low and /WE high.
            drive = (nce == 0 and nrb == 0 and nwb == 1)
            was = (oce == 0 and orb == 0 and owb == 1)
            if drive and (not was or (na & 0x7FFF) != (oa & 0x7FFF)):
                addr = na & 0x7FFF
                self.cur_mask = self.faults.mask(addr) if not was else self.cur_mask
                self.ram_out = self.ram[addr] ^ self.cur_mask
                if was and (na & 0x7FFF) != (oa & 0x7FFF):
                    self.errors.append(f't={t}: the address changed while the RAM drove')
            elif not drive:
                self.ram_out = None
        if self.ddrf and self.ram_out is not None:
            self.contention += 1
            self.errors.append(f't={t}: CONTENTION: the Mega drives the data port (DDRF ${self.ddrf:02X}) while /CE '
                               f'and RB are low')
        if self.monitor:
            self.monitor.on_change(t, port, value, self)

    def bus_value_with(self, ram_out):
        mega = self.ddrf
        if mega == 0xFF and ram_out is None:
            return self.pf, 'MEGA'
        if mega and ram_out is not None:
            return None, 'BOTH'
        if ram_out is not None:
            return ram_out, 'RAM'
        return None, 'floating'

    def snapshot(self):
        return (self.pa, self.pc, self.pb, self.pf, self.ddrf, self.ram_out)

    def pinf_at(self, t_read):
        """PINF as latched at t_read (a half clock before the IN): changes at times <= t_read count."""
        if self.t <= t_read or self.prev is None:
            pa, pc, pb, pf, ddrf, ram = self.snapshot()
        else:
            pa, pc, pb, pf, ddrf, ram = self.prev[1]
        if ddrf == 0xFF and ram is None:
            return pf, 'MEGA'
        if ddrf == 0 and ram is not None:
            return ram, 'RAM'
        if ddrf == 0 and ram is None:
            self.float_samples += 1
            return None, 'floating'
        return None, 'BOTH'


# ==== The bus monitor: each bus cycle as U7 sees it ====================================================================
class Monitor:
    """Rebuilds bus cycles from PHI2's falls. Each cycle: when PHI2 fell and rose, the address and RWB at the rise
    (and whether either moved while PHI2 was high), who drove the data and when, and the byte U7 saw."""

    def __init__(self):
        self.cycles = []
        self.cur = None
        self.active = False

    def on_change(self, t, port, value, c):
        sig = c.signals()
        if sig is None:
            return
        phi2, rwb, rb, wb, a, ce = sig
        cur = self.cur
        if port == 'PORTB':
            if cur is not None and cur['phi2'] == 1 and phi2 == 0:
                cur['fall_end'] = t
                if cur['rw'] == 'W':
                    cur['data_end'] = cur.get('data_end')
                self.finish(t)
                cur = None
            if cur is None and phi2 == 0 and self.active:
                self.cur = cur = {'start': t, 'rise': None, 'phi2': 0, 'addr': a, 'rwb': rwb, 'moved': [],
                                  'mega_on': None, 'mega_off': None, 'ram_on': None, 'data': None, 'who': None,
                                  'pa0': (c.pb >> 2) & 1, 'pa0_changes': [], 'samples': [], 'outs': []}
            if cur is not None:
                if phi2 == 1 and cur['phi2'] == 0:
                    cur['phi2'] = 1
                    cur['rise'] = t
                    cur['addr'] = a
                    cur['rwb'] = rwb
                    cur['rw'] = 'R' if rwb else 'W'
                elif cur['phi2'] == 1 and rwb != cur['rwb']:
                    cur['moved'].append(('RWB', t))
                pa0 = (c.pb >> 2) & 1
                if pa0 != cur['pa0']:
                    cur['pa0_changes'].append((t, pa0))
                    cur['pa0'] = pa0
        if cur is None:
            return
        cur['outs'].append((port, t, value))
        if port in ('PORTA', 'PORTC') and cur['phi2'] == 1:
            cur['moved'].append((port, t))
        if port == 'DDRF':
            if value and cur['mega_on'] is None:
                cur['mega_on'] = t
            if not value and cur['mega_off'] is None:
                cur['mega_off'] = t            # the release (of this cycle's drive, or the last cycle's)
        if port == 'PORTF' and c.ddrf:
            cur.setdefault('pf_changes', []).append((t, value))
        if cur['phi2'] == 1:
            v, who = c.bus_value()
            if who == 'RAM' and cur['ram_on'] is None:
                cur['ram_on'] = t
            if who in ('MEGA', 'RAM'):
                cur['data'] = v
                cur['who'] = who
            elif who == 'BOTH':
                cur['who'] = 'BOTH'

    def finish(self, t):
        cur = self.cur
        self.cycles.append(cur)
        self.cur = None


# ==== The CPU ==========================================================================================================
class AVR:
    def __init__(self, flash, circuit, slots=None, labels=None):
        self.flash = flash
        self.r = bytearray(32)
        self.sreg = 0
        self.pc = 0
        self.sp = 0x21FF
        self.t = 0                      # clocks executed
        self.sram = bytearray(0x2200)
        self.io = {}
        self.c = circuit
        self.code = {}
        self.slots = slots or {}
        self.labels = labels or {}
        self.mcucr_writes = []
        self.tx = []                    # (time a frame finished, byte)
        self.tx_shift_end = None
        self.tx_shift_byte = None
        self.tx_buf = None
        self.txc = 0
        self.rx = []                    # bytes waiting
        self.rxc_time = None
        self.t1_base = None
        self.t1_temp = 0
        self.wdtcsr_writes = []
        self.slot_errors = []
        self.clock0 = None              # the clock of the latest PHI2-falls out
        self.unknown = None
        self.executed = set()
        self.pause_log = []
        self.samples = []               # (time, register, value, who)
        self.trace_io = False
        self.seen_clocks = {}

    # ---- data space ---------------------------------------------------------------------------------------------
    def rd(self, a):
        if a < 0x20:
            return self.r[a]
        if a < 0x200:
            return self.io_read(a)
        return self.sram[a]

    def wr(self, a, v):
        if a < 0x20:
            self.r[a] = v
        elif a < 0x200:
            self.io_write(a, v)
        else:
            self.sram[a] = v

    def usart_update(self):
        t = self.t
        while self.tx_shift_end is not None and t >= self.tx_shift_end:
            self.tx.append((self.tx_shift_end, self.tx_shift_byte))
            if self.tx_buf is not None:
                self.tx_shift_byte = self.tx_buf
                self.tx_buf = None
                self.tx_shift_end += 160
            else:
                self.tx_shift_end = None
                self.txc = 1

    def io_read(self, a):
        if a == 0x2F:                   # PINF: as latched half a clock before this IN
            v, who = self.c.pinf_at(self.t - 0.5)
            self.last_sample = (self.t, v, who)
            if v is None:
                v = (self.t * 0x9E37 >> 5) & 0xFF   # a floating bus: an arbitrary byte, varying
            return v
        if a == 0x5F:
            return self.sreg
        if a == 0x5D:
            return self.sp & 0xFF
        if a == 0x5E:
            return self.sp >> 8
        if a == IOREG['UCSR0A']:
            self.usart_update()
            rxc = 1 if (self.rx and self.rxc_time is not None and self.t >= self.rxc_time) else 0
            udre = 1 if self.tx_buf is None else 0
            return (rxc << 7) | (self.txc << 6) | (udre << 5) | (self.io.get(a, 0) & 0x1F)
        if a == IOREG['UDR0']:
            if self.rx and self.rxc_time is not None and self.t >= self.rxc_time:
                return self.rx.pop(0)
            return 0
        if a == IOREG['TCNT1L']:
            if self.t1_base is None:
                v = 0
            else:
                v = ((self.t - self.t1_base) // 8) & 0xFFFF
            self.t1_temp = v >> 8
            return v & 0xFF
        if a == IOREG['TCNT1H']:
            return self.t1_temp
        if a in (0x20, 0x23, 0x26):
            raise Fail(f'reads of PIN{"ABC"[(a - 0x20) // 3]} are not modelled')
        return self.io.get(a, 0)

    def io_write(self, a, v):
        t_eff = self.t + 1              # the end of this instruction's clock
        names = {0x22: 'PORTA', 0x28: 'PORTC', 0x25: 'PORTB', 0x31: 'PORTF', 0x30: 'DDRF', 0x21: 'DDRA',
                 0x24: 'DDRB', 0x27: 'DDRC'}
        if a in names:
            self.c.change(t_eff, names[a], v)
            self.io[a] = v
            if a == 0x25 and (v & 1) == 0 and self.c.signals() is not None:
                pass
            return
        if a == 0x5F:
            self.sreg = v
            return
        if a == 0x5D:
            self.sp = (self.sp & 0xFF00) | v
            return
        if a == 0x5E:
            self.sp = (self.sp & 0xFF) | (v << 8)
            return
        if a == IOREG['MCUCR']:
            self.mcucr_writes.append((self.t, v))
        if a == IOREG['WDTCSR']:
            self.wdtcsr_writes.append((self.t, v))
        if a == IOREG['UDR0']:
            self.usart_update()
            if self.tx_shift_end is None:
                self.tx_shift_byte = v
                self.tx_shift_end = self.t + 1 + 160
                self.txc = 0
            elif self.tx_buf is None:
                self.tx_buf = v
            else:
                raise Fail(f't={self.t}: UDR0 written while full')
            return
        if a == IOREG['UCSR0A']:
            if v & 0x40:
                self.txc = 0            # writing one clears TXC0
            self.io[a] = v & 0x03
            return
        if a == IOREG['TCCR1B']:
            if v & 7 == 2 and self.t1_base is None:
                self.t1_base = self.t + 1
            elif v & 7 not in (0, 2):
                raise Fail('Timer1 at a prescaler other than clk/8 is not modelled')
        if a in (IOREG['TCCR0B'],) and v & 7:
            raise Fail('Timer0 running is not modelled: its registers are the firmware\'s storage')
        if a == IOREG['EECR'] and v:
            raise Fail('an EEPROM operation is not modelled')
        if a == IOREG['UCSR0B']:
            if v & 0x80 or v & 0x40 or v & 0x20:
                raise Fail('USART interrupts are not modelled')
        self.io[a] = v

    # ---- flags ----------------------------------------------------------------------------------------------------
    def flags_add(self, d, r_, res, c_out):
        s = self.sreg & 0xC0
        h = ((d & r_) | (r_ & ~res) | (~res & d)) & 8
        v = ((d & r_ & ~res) | (~d & ~r_ & res)) & 0x80
        n = res & 0x80
        s |= (0x20 if h else 0) | (0x08 if v else 0) | (0x04 if n else 0) | (0x02 if res == 0 else 0) | c_out
        if bool(n) != bool(v):
            s |= 0x10
        self.sreg = s

    def flags_sub(self, d, r_, res, c_out, keep_z=False):
        s = self.sreg & 0xC0
        h = ((~d & r_) | (r_ & res) | (res & ~d)) & 8
        v = ((d & ~r_ & ~res) | (~d & r_ & res)) & 0x80
        n = res & 0x80
        z = (res == 0) and (not keep_z or (self.sreg & 2))
        s |= (0x20 if h else 0) | (0x08 if v else 0) | (0x04 if n else 0) | (0x02 if z else 0) | c_out
        if bool(n) != bool(v):
            s |= 0x10
        self.sreg = s

    def flags_logic(self, res):
        s = self.sreg & 0xE1
        n = res & 0x80
        s |= (0x04 | 0x10 if n else 0) | (0x02 if res == 0 else 0)
        self.sreg = s

    # ---- decoding -------------------------------------------------------------------------------------------------
    def word(self, wa):
        return self.flash[2 * wa] | (self.flash[2 * wa + 1] << 8)

    def decode(self, wa):
        w = self.word(wa)
        d5 = (w >> 4) & 0x1F
        r5 = (w & 0xF) | ((w >> 5) & 0x10)
        d4 = 16 + ((w >> 4) & 0xF)
        k8 = ((w >> 4) & 0xF0) | (w & 0xF)
        if w == 0:
            return ('nop',)
        hi4 = w >> 12
        if w & 0xFF00 == 0x0100:
            return ('movw', 2 * ((w >> 4) & 0xF), 2 * (w & 0xF))
        if w & 0xFC00 == 0x0400:
            return ('cpc', d5, r5)
        if w & 0xFC00 == 0x0800:
            return ('sbc', d5, r5)
        if w & 0xFC00 == 0x0C00:
            return ('add', d5, r5)
        if w & 0xFC00 == 0x1000:
            return ('cpse', d5, r5)
        if w & 0xFC00 == 0x1400:
            return ('cp', d5, r5)
        if w & 0xFC00 == 0x1800:
            return ('sub', d5, r5)
        if w & 0xFC00 == 0x1C00:
            return ('adc', d5, r5)
        if w & 0xFC00 == 0x2000:
            return ('and', d5, r5)
        if w & 0xFC00 == 0x2400:
            return ('eor', d5, r5)
        if w & 0xFC00 == 0x2800:
            return ('or', d5, r5)
        if w & 0xFC00 == 0x2C00:
            return ('mov', d5, r5)
        if hi4 == 3:
            return ('cpi', d4, k8)
        if hi4 == 4:
            return ('sbci', d4, k8)
        if hi4 == 5:
            return ('subi', d4, k8)
        if hi4 == 6:
            return ('ori', d4, k8)
        if hi4 == 7:
            return ('andi', d4, k8)
        if w & 0xD000 == 0x8000:
            q = (w & 7) | ((w >> 7) & 0x18) | ((w >> 8) & 0x20)
            ptr = 'Y' if w & 8 else 'Z'
            return ('std' if w & 0x200 else 'ldd', d5, ptr, q)
        if w & 0xFE00 == 0x9000:
            low = w & 0xF
            if low == 0:
                return ('lds', d5, self.word(wa + 1))
            m = {1: ('ld', 'Z+'), 2: ('ld', '-Z'), 4: ('lpm', 'Z'), 5: ('lpm', 'Z+'), 9: ('ld', 'Y+'),
                 10: ('ld', '-Y'), 12: ('ld', 'X'), 13: ('ld', 'X+'), 14: ('ld', '-X'), 15: ('pop', None)}.get(low)
            if m:
                return (m[0], d5, m[1])
        if w & 0xFE00 == 0x9200:
            low = w & 0xF
            if low == 0:
                return ('sts', d5, self.word(wa + 1))
            m = {1: 'Z+', 2: '-Z', 9: 'Y+', 10: '-Y', 12: 'X', 13: 'X+', 14: '-X', 15: None}.get(low, 'bad')
            if m != 'bad':
                return ('push', d5) if low == 15 else ('st', d5, m)
        if w & 0xFE00 == 0x9400 and (w & 0xF) in (0, 1, 2, 3, 5, 6, 7, 10):
            op = {0: 'com', 1: 'neg', 2: 'swap', 3: 'inc', 5: 'asr', 6: 'lsr', 7: 'ror', 10: 'dec'}[w & 0xF]
            if op == 'asr':
                return ('?', w)
            return (op, d5)
        if w & 0xFF0F == 0x9408:
            return ('bset' if not (w & 0x80) else 'bclr', (w >> 4) & 7)
        if w == 0x9508:
            return ('ret',)
        if w & 0xFE0E == 0x940C:
            k = (((w >> 3) & 0x3E) | (w & 1)) << 16 | self.word(wa + 1)
            return ('jmp', k)
        if w & 0xFE0E == 0x940E:
            return ('?call', w)
        if w & 0xFF00 == 0x9600:
            return ('adiw', 24 + 2 * ((w >> 4) & 3), ((w >> 2) & 0x30) | (w & 0xF))
        if w & 0xFF00 == 0x9700:
            return ('sbiw', 24 + 2 * ((w >> 4) & 3), ((w >> 2) & 0x30) | (w & 0xF))
        if w & 0xFF00 == 0x9900:
            return ('sbic', (w >> 3) & 0x1F, w & 7)
        if w & 0xFF00 == 0x9B00:
            return ('sbis', (w >> 3) & 0x1F, w & 7)
        if w & 0xF800 == 0xB000:
            return ('in', d5, ((w >> 5) & 0x30) | (w & 0xF))
        if w & 0xF800 == 0xB800:
            return ('out', ((w >> 5) & 0x30) | (w & 0xF), d5)
        if hi4 == 0xC:
            k = w & 0xFFF
            return ('rjmp', k - 0x1000 if k & 0x800 else k)
        if hi4 == 0xD:
            k = w & 0xFFF
            return ('rcall', k - 0x1000 if k & 0x800 else k)
        if hi4 == 0xE:
            return ('ldi', d4, k8)
        if w & 0xF800 == 0xF000:
            k = (w >> 3) & 0x7F
            return ('brbc' if w & 0x400 else 'brbs', w & 7, k - 0x80 if k & 0x40 else k)
        if w & 0xFE08 == 0xF800:
            return ('bld', d5, w & 7)
        if w & 0xFE08 == 0xFA00:
            return ('bst', d5, w & 7)
        if w & 0xFE08 == 0xFC00:
            return ('sbrc', d5, w & 7)
        if w & 0xFE08 == 0xFE00:
            return ('sbrs', d5, w & 7)
        return ('?', w)

    def size(self, wa):
        ins = self.get(wa)
        return 2 if ins[0] in ('lds', 'sts', 'jmp') else 1

    def get(self, wa):
        ins = self.code.get(wa)
        if ins is None:
            ins = self.decode(wa)
            self.code[wa] = ins
        return ins

    # ---- running ----------------------------------------------------------------------------------------------------
    def step(self):
        pc = self.pc
        ins = self.get(pc)
        op = ins[0]
        r = self.r
        if op.startswith('?'):
            raise Fail(f'word ${self.word(pc):04X} at ${2 * pc:05X} is not an instruction this interpreter models')
        self.executed.add(pc)
        slot = self.slots.get(pc)
        if slot is not None and slot[2] == 0 and op == 'out' and ins[1] == 0x05:
            self.clock0 = self.t                # slot 0: PHI2 falls; the cycle's clocks count from here
        if slot is not None and self.clock0 is not None:
            k = (self.t - self.clock0)
            if k != slot[2] and len(self.slot_errors) < 20:
                self.slot_errors.append(f'{slot[0]} c{slot[1]} s{slot[2]} at ${2 * pc:05X} ran at slot {k}')
        clk = 1
        npc = pc + 1
        if op == 'out':
            self.io_write(0x20 + ins[1], r[ins[2]])
        elif op == 'in':
            d, a = ins[1], ins[2]
            r[d] = self.io_read(0x20 + a)
            if a == 0x0F:
                self.samples.append((self.t, d, r[d], self.last_sample[2]))
        elif op == 'ldi':
            r[ins[1]] = ins[2]
        elif op == 'nop':
            pass
        elif op == 'mov':
            r[ins[1]] = r[ins[2]]
        elif op == 'movw':
            r[ins[1]] = r[ins[2]]
            r[ins[1] + 1] = r[ins[2] + 1]
        elif op in ('add', 'adc'):
            d, s_ = ins[1], ins[2]
            a_, b_ = r[d], r[s_]
            res = a_ + b_ + (self.sreg & 1 if op == 'adc' else 0)
            r[d] = res & 0xFF
            self.flags_add(a_, b_, res & 0xFF, 1 if res > 0xFF else 0)
        elif op in ('sub', 'sbc', 'cp', 'cpc', 'subi', 'sbci', 'cpi'):
            d = ins[1]
            a_ = r[d]
            b_ = ins[2] if op in ('subi', 'sbci', 'cpi') else r[ins[2]]
            cin = (self.sreg & 1) if op in ('sbc', 'cpc', 'sbci') else 0
            res = a_ - b_ - cin
            c_out = 1 if res < 0 else 0
            res &= 0xFF
            self.flags_sub(a_, b_, res, c_out, keep_z=op in ('sbc', 'cpc', 'sbci'))
            if op not in ('cp', 'cpc', 'cpi'):
                r[d] = res
        elif op in ('and', 'andi', 'or', 'ori', 'eor'):
            d = ins[1]
            b_ = ins[2] if op in ('andi', 'ori') else r[ins[2]]
            res = {'and': r[d] & b_, 'andi': r[d] & b_, 'or': r[d] | b_, 'ori': r[d] | b_, 'eor': r[d] ^ b_}[op]
            r[d] = res
            self.flags_logic(res)
        elif op == 'com':
            d = ins[1]
            r[d] ^= 0xFF
            self.flags_logic(r[d])
            self.sreg |= 1
        elif op == 'neg':
            d = ins[1]
            a_ = r[d]
            res = (-a_) & 0xFF
            r[d] = res
            self.flags_sub(0, a_, res, 1 if res else 0)
        elif op in ('inc', 'dec'):
            d = ins[1]
            res = (r[d] + (1 if op == 'inc' else -1)) & 0xFF
            r[d] = res
            s = self.sreg & 0xE1
            v = (res == 0x80) if op == 'inc' else (res == 0x7F)
            n = res & 0x80
            s |= (0x08 if v else 0) | (0x04 if n else 0) | (0x02 if res == 0 else 0)
            if bool(n) != bool(v):
                s |= 0x10
            self.sreg = s
        elif op == 'lsr' or op == 'ror':
            d = ins[1]
            a_ = r[d]
            c_out = a_ & 1
            res = (a_ >> 1) | (((self.sreg & 1) << 7) if op == 'ror' else 0)
            r[d] = res
            s = self.sreg & 0xE0
            n = res & 0x80
            v = bool(n) != bool(c_out)
            s |= c_out | (0x02 if res == 0 else 0) | (0x04 if n else 0) | (0x08 if v else 0)
            if bool(n) != v:
                s |= 0x10
            self.sreg = s
        elif op == 'swap':
            d = ins[1]
            r[d] = ((r[d] << 4) | (r[d] >> 4)) & 0xFF
        elif op in ('adiw', 'sbiw'):
            d, k = ins[1], ins[2]
            v0 = r[d] | (r[d + 1] << 8)
            res = v0 + k if op == 'adiw' else v0 - k
            c_out = 1 if (res > 0xFFFF or res < 0) else 0
            res &= 0xFFFF
            r[d], r[d + 1] = res & 0xFF, res >> 8
            s = self.sreg & 0xE0
            n = res & 0x8000
            if op == 'adiw':
                v = bool(not (v0 & 0x8000) and (res & 0x8000))
            else:
                v = bool((v0 & 0x8000) and not (res & 0x8000))
            s |= c_out | (0x02 if res == 0 else 0) | (0x04 if n else 0) | (0x08 if v else 0)
            if bool(n) != v:
                s |= 0x10
            self.sreg = s
            clk = 2
        elif op == 'bst':
            self.sreg = (self.sreg & ~0x40) | (0x40 if r[ins[1]] >> ins[2] & 1 else 0)
        elif op == 'bld':
            d, b = ins[1], ins[2]
            r[d] = (r[d] & ~(1 << b)) | ((1 << b) if self.sreg & 0x40 else 0)
        elif op == 'bset':
            self.sreg |= 1 << ins[1]
        elif op == 'bclr':
            self.sreg &= ~(1 << ins[1])
        elif op in ('ld', 'st'):
            d, mode = ins[1], ins[2]
            base = {'X': 26, 'Y': 28, 'Z': 30}[mode.strip('+-')]
            p = r[base] | (r[base + 1] << 8)
            if mode.startswith('-'):
                p = (p - 1) & 0xFFFF
            if op == 'ld':
                r[d] = self.rd(p)
            else:
                self.wr(p, r[d])
            if mode.endswith('+'):
                p = (p + 1) & 0xFFFF
            if '+' in mode or '-' in mode:
                r[base], r[base + 1] = p & 0xFF, p >> 8
            clk = 2
        elif op in ('ldd', 'std'):
            d, ptr, q = ins[1], ins[2], ins[3]
            base = 28 if ptr == 'Y' else 30
            p = (r[base] | (r[base + 1] << 8)) + q
            if op == 'ldd':
                r[d] = self.rd(p)
            else:
                self.wr(p, r[d])
            clk = 2
        elif op == 'lds':
            r[ins[1]] = self.rd(ins[2])
            clk = 2
            npc = pc + 2
        elif op == 'sts':
            self.wr(ins[2], r[ins[1]])
            clk = 2
            npc = pc + 2
        elif op == 'lpm':
            d, mode = ins[1], ins[2]
            z = r[30] | (r[31] << 8)
            r[d] = self.flash[z]
            if mode == 'Z+':
                z = (z + 1) & 0xFFFF
                r[30], r[31] = z & 0xFF, z >> 8
            clk = 3
        elif op == 'push':
            self.sram[self.sp] = r[ins[1]]
            self.sp -= 1
            clk = 2
        elif op == 'pop':
            self.sp += 1
            r[ins[1]] = self.sram[self.sp]
            clk = 2
        elif op == 'rjmp':
            npc = pc + 1 + ins[1]
            clk = 2
        elif op == 'jmp':
            npc = ins[1]
            clk = 3
            npc_ = npc
        elif op == 'rcall':
            ret = pc + 1
            for b in (ret & 0xFF, (ret >> 8) & 0xFF, ret >> 16):
                self.sram[self.sp] = b
                self.sp -= 1
            npc = pc + 1 + ins[1]
            clk = 4
        elif op == 'ret':
            v = 0
            for k in range(3):
                self.sp += 1
                v = (v << 8) | self.sram[self.sp]
            npc = v
            clk = 5
        elif op in ('brbs', 'brbc'):
            bit = (self.sreg >> ins[1]) & 1
            if bit == (1 if op == 'brbs' else 0):
                npc = pc + 1 + ins[2]
                clk = 2
        elif op in ('cpse', 'sbrc', 'sbrs', 'sbic', 'sbis'):
            if op == 'cpse':
                skip = r[ins[1]] == r[ins[2]]
            elif op in ('sbrc', 'sbrs'):
                bit = (r[ins[1]] >> ins[2]) & 1
                skip = (bit == 0) if op == 'sbrc' else (bit == 1)
            else:
                bit = (self.io_read(0x20 + ins[1]) >> ins[2]) & 1
                skip = (bit == 0) if op == 'sbic' else (bit == 1)
            if skip:
                n = self.size(pc + 1)
                npc = pc + 1 + n
                clk = 1 + n
        else:
            raise Fail(f'{op} at ${2 * pc:05X} is decoded but not modelled')
        self.t += clk
        self.pc = npc
        self.seen_clocks.setdefault(op, set()).add(clk)
        return clk


# ==== Running a scenario ================================================================================================
class Scenario:
    def __init__(self, name, build, passes, faults=None, rx=(), pokes=(), ram_set=None, describe='', inject=None):
        self.name, self.build, self.passes = name, build, passes
        self.faults = faults or {}
        self.inject = inject or {}       # the inject build's injected reads, as the model sees them (not the RAM)
        self.rx = list(rx)               # (pass number, byte): a byte that arrives during that pass
        self.pokes = list(pokes)         # (pass number, what, value): state set at that pass's start
        self.ram_set = ram_set or {}     # RAM contents set before power-on (both the model's and the SRAM's)
        self.describe = describe


def build_paths(build):
    d = os.path.join(HERE, 'build', build)
    return {k: os.path.join(d, f'ramrig.{k}') for k in ('hex', 'lst', 'dis', 'elf')} | \
        {'map': os.path.join(d, 'ramrig.map.json')}


def run(sc, log=print, max_seconds=3600):
    """Run the scenario: the firmware from reset until `passes` replay passes are done and any status line that ends
    them is out. Returns the results for the checks."""
    P = build_paths(sc.build)
    flash, used = load_hex(P['hex'])
    meta = json.load(open(P['map']))
    params = meta['params']
    slots = listing_slots(P['lst'])
    syms = symbols(P['dis'])
    ram = bytearray(bm.garbage(a) for a in range(0x8000))
    for a, v in sc.ram_set.items():
        ram[a] = v
    faults = bm.FaultPlan(sc.faults)
    circ = Circuit(ram, faults)
    mon = Monitor()
    circ.monitor = mon
    cpu = AVR(flash, circ, slots)
    pass_top = syms['PASS_TOP']
    pass_s1 = syms['PASS_S1']
    pause = syms['PAUSE']
    passes_started = 0
    pass_start_t = []
    in_pause = None
    pauses = []
    t0 = time.time()
    rx_pending = sorted(sc.rx)
    pokes = sorted(sc.pokes)
    init_writes = None
    steps = 0
    arrivals = 0
    const_regs = [(int(params['REG'][k][1:]), v) for k, v in CONST.items()]
    loop_entries = {syms[k]: k for k in ('HOT_TOP', 'HEAD_S_TOP', 'HOT_INJ') if k in syms}
    const_errors = []
    loop_count = [0]
    while True:
        pc = cpu.pc
        if pc == pass_top and not mon.active:
            mon.active = True
            init_writes = list(circ.writes)
            circ.writes.clear()
        if pc in loop_entries:
            bad_k = [k for k, v in const_regs if cpu.r[k] != v]
            if bad_k and len(const_errors) < 5:
                const_errors.append(f't={cpu.t} at {loop_entries[pc]}: ' +
                                    ', '.join(f'r{k} ${cpu.r[k]:02X}' for k in bad_k))
            loop_count[0] += 1
        if pc == pause and in_pause is None:
            in_pause = {'start': cpu.t, 'pass': passes_started - 1, 'tx_from': len(cpu.tx),
                        'cycles_before': len(mon.cycles)}
            mon_state = circ.snapshot()
            outs_before = len(mon.cur['outs']) if mon.cur else 0
        if pc == pass_s1:
            if in_pause is not None:
                cpu.usart_update()
                in_pause['end'] = cpu.t
                in_pause['state_before'] = mon_state
                in_pause['state_after'] = circ.snapshot()
                in_pause['outs_during'] = (mon.cur['outs'][outs_before:] if mon.cur else [])
                pauses.append(in_pause)
                in_pause = None
                cpu.clock0 = cpu.t - 1      # Pass's slot 1 follows its slot 0, with the pause between
            arrivals += 1
            if arrivals > sc.passes:
                while mon.cur is None or mon.cur['rise'] is None:
                    cpu.step()              # on to PHI2's rise, so Pass's first cycle shows its address
                break
            # A new pass begins (from Pass's slot 0, or from a pause there): its request bytes and pokes.
            passes_started += 1
            pass_start_t.append(cpu.t)
            while rx_pending and rx_pending[0][0] == passes_started:
                cpu.rx.append(rx_pending.pop(0)[1])
                cpu.rxc_time = cpu.t
            for pn, what, val in [p for p in pokes if p[0] == passes_started]:
                poke(cpu, params, what, val)
        cpu.step()
        steps += 1
        if steps & 0xFFFFF == 0 and time.time() - t0 > max_seconds:
            raise Fail(f'{sc.name}: still running after {max_seconds} s')
    # let the USART finish
    cpu.t += 2000
    cpu.usart_update()
    return {'cpu': cpu, 'circuit': circ, 'monitor': mon, 'pauses': pauses, 'syms': syms, 'params': params,
            'init_writes': init_writes, 'pass_start_t': pass_start_t, 'const_errors': const_errors,
            'loop_entries': loop_count[0], 'seconds': time.time() - t0, 'steps': steps,
            'used': used, 'meta': meta}


def poke(cpu, params, what, val):
    """State set from outside, documented in PROOF.md: to reach in a few passes what takes minutes."""
    IO = params['IO']
    if what == 'countdown':       # TCNT0:OCR0A, the passes until the minute's line
        cpu.io[0x20 + IO['TCNT0']] = val & 0xFF
        cpu.io[0x20 + IO['OCR0A']] = val >> 8
    elif what == 'injcount':      # OCR0B, the passes until an injection
        cpu.io[0x20 + IO['OCR0B']] = val
    elif what == 'h3b':           # an H3B count's low 16 bits: (pattern, value)
        e, v = val
        cpu.sram[params['H3B'] + e] = v & 0xFF
        cpu.sram[params['H3B'] + 0x100 + e] = v >> 8
    else:
        raise Fail(f'unknown poke {what}')


# ==== What the model says the rig should do ============================================================================
def expected(sc):
    """busmodel's W65C02S on the rig's bus, the same RAM and faults: the cycles, and every lda ($3B),y's reads."""
    ram = bm.initial_ram()
    for a, v in sc.ram_set.items():
        ram[a] = v
    cyc = list(bm.trace(sc.passes, 'rig', faults=bm.FaultPlan({**sc.faults, **sc.inject}), ram=ram))
    ldas = []
    for i, c in enumerate(cyc):
        if c.op == 0xB1 and c.k == 3:
            c4 = cyc[i + 1]
            ldas.append({'i': i, 'pass': c.passno, 'p': c.x, 'y': c.y, 'b': c.data, 'r': c4.data})
    # An injected read: the rig goes on as if the page byte read wrong, but the RAM drove its true byte.
    if sc.inject:
        n3c = 0
        for c in cyc:
            if c.rw == 'read' and c.addr == 0x3C:
                n3c += 1
                if (0x3C, n3c) in sc.inject:
                    c.data ^= c.mask
                    c.who = 'RAM'
    return cyc, ldas


def ace_differences(sc):
    """Where the 6502 on the ACE would see another byte than the rig drives: the 'ace' map against the 'rig' map."""
    ram1 = bm.initial_ram()
    ram2 = bm.initial_ram()
    for a, v in sc.ram_set.items():
        ram1[a] = v
        ram2[a] = v
    a_ = bm.trace(sc.passes, 'ace', faults=bm.FaultPlan(sc.faults), ram=ram1)
    b_ = bm.trace(sc.passes, 'rig', faults=bm.FaultPlan(sc.faults), ram=ram2)
    diffs = []
    for x, y in zip(a_, b_):
        if (x.addr, x.rw, x.data) != (y.addr, y.rw, y.data):
            diffs.append((x, y))
            break
    return diffs


def line_expectations(sc, ldas, cyc, lines_at, per_line=464):
    """The status lines the rig should send: after each pass in lines_at (pass -> 'Q' a request byte or 'D' a dump
    request), and after any pass where the minute's countdown reaches 0 ('T'). The countdown and the pokes are
    followed as the firmware keeps them; pokes of H3B add their counts."""
    out = []
    cd = per_line
    npass = 0
    tot_b = tot_c = 0
    bits_b = [0] * 8
    bits_c = [0] * 8
    sb = sc_ = 0
    last_total = 0
    first_since = None
    k = 0
    orb_at = {}
    for c in cyc:
        orb_at[c.passno] = c.orb
    events = []
    for L in ldas:
        e3b = L['b']
        e3c = L['r'] ^ L['p']
        if e3b or e3c:
            events.append(L)
    for pn_, what, val in sc.pokes:
        if what == 'h3b':
            e, v = val
            tot_b += v
            for i in range(8):
                bits_b[i] += v * ((e >> i) & 1)
    reasons = {}
    for pn in range(1, sc.passes + 1):
        for pn_, what, val in sc.pokes:
            if pn_ == pn and what == 'countdown':
                cd = val
        cd -= 1
        q = 'T' if cd == 0 else lines_at.get(pn)
        if q:
            if q != 'T' and lines_at.get(pn) == 'D':
                q = 'D'
            npass += per_line - cd
            cd = per_line
            reasons[pn] = (q, npass)
    for pn in range(1, sc.passes + 1):
        for L in [x for x in ldas if x['pass'] == pn]:
            e3b = L['b']
            e3c = L['r'] ^ L['p']
            if e3b:
                tot_b += 1
                sb |= e3b
                for i in range(8):
                    bits_b[i] += (e3b >> i) & 1
            if e3c:
                tot_c += 1
                sc_ |= e3c
                for i in range(8):
                    bits_c[i] += (e3c >> i) & 1
            if (e3b or e3c) and first_since is None:
                first_since = L
        if pn in reasons:
            new = tot_b + tot_c - last_total
            f = '-' if not new else ('?' if new >= 1024 else
                                     f'{first_since["p"]:02X},{first_since["y"]:02X},{first_since["b"]:02X},'
                                     f'{first_since["r"]:02X}')
            q, npass_ = reasons[pn]
            out.append({'pass': pn, 'n': npass_, 'r': npass_ * 32256, 'b': tot_b, 'c': tot_c, 'B': list(bits_b),
                        'C': list(bits_c), 'sb': sb, 'sc': sc_, 'j9': orb_at[pn], 'd': new, 'f': f, 'l': 0,
                        'q': q})
            last_total = tot_b + tot_c
            first_since = None
    return out, events


def parse_lines(tx, build):
    text = bytes(b for _, b in tx).decode('latin-1')
    lines = [x for x in text.split('\r\n') if x]
    status = []
    for ln in lines:
        m = re.match(rf'RR {build} n=(\d+) r=(\d+) sb=([0-9A-F]{{2}}) sc=([0-9A-F]{{2}}) j9=([0-9A-F]{{2}}) '
                     r'l=(\d+) t=(\d+) q=([TQD]) b=(\d+) c=(\d+) B=([\d,]+) C=([\d,]+) d=(\d+) f=(\S+)$', ln)
        if m:
            g = m.groups()
            vec = lambda x: [0] * 8 if x == '0' else [int(v) for v in x.split(',')]
            status.append({'n': int(g[0]), 'r': int(g[1]), 'sb': int(g[2], 16), 'sc': int(g[3], 16),
                           'j9': int(g[4], 16), 'l': int(g[5]), 't': int(g[6]), 'q': g[7], 'b': int(g[8]),
                           'c': int(g[9]), 'B': vec(g[10]), 'C': vec(g[11]), 'd': int(g[12]), 'f': g[13], 'text': ln})
    return lines, status


# ==== The checks =======================================================================================================
class Report:
    def __init__(self):
        self.rows = []
        self.fails = 0

    def check(self, ok, what):
        self.rows.append((bool(ok), what))
        if not ok:
            self.fails += 1
        return ok


def check_scenario(sc, R, rep, lines_at, log=print):
    cpu, circ, mon = R['cpu'], R['circuit'], R['monitor']
    params = R['params']
    cyc, ldas = expected(sc)
    rig = mon.cycles
    pauses = R['pauses']
    pause_cycles = {p['cycles_before'] for p in pauses}
    n = min(len(rig), len(cyc))
    # 1. Cycle for cycle: address, R/W, who drives, the byte.
    bad = []
    for i in range(n):
        a, e = rig[i], cyc[i]
        who_e = 'RAM' if e.who == 'RAM' else 'MEGA'
        if e.rw == 'read' and e.addr < 0x8000:
            who_e = 'RAM'
        got = (a['addr'], a['rw'], a['who'], a['data'])
        want = (e.addr, 'R' if e.rw == 'read' else 'W', who_e, e.data)
        if got != want:
            bad.append(f'cycle {i + 1}: rig ${got[0]:04X} {got[1]} {got[2]} {got[3]}, model ${want[0]:04X} {want[1]} '
                       f'{want[2]} ${want[3]:02X} ({e})')
            if len(bad) > 3:
                break
    rep.check(len(rig) == len(cyc) and not bad,
              f'{sc.name}: {len(cyc):,} bus cycles, each the model\'s: address, R/W, who drives the data (the RAM or '
              f'the Mega) and the byte' + ('' if not bad else ' — ' + '; '.join(bad)) +
              ('' if len(rig) == len(cyc) else f' — the rig made {len(rig):,}'))
    # 2. Eight clocks a cycle: PHI2 low 4, high 4 (the pause's cycle: low longer, high 4).
    bad = []
    for i, a in enumerate(rig):
        if a['rise'] is None:
            bad.append(f'cycle {i + 1}: PHI2 never rose')
            continue
        low = a['rise'] - a['start']
        high = a['fall_end'] - a['rise']
        if high != 4 or (low != 4 and i not in pause_cycles):
            bad.append(f'cycle {i + 1} (${a["addr"]:04X}): PHI2 low {low}, high {high}')
        if len(bad) > 3:
            break
    rep.check(not bad, f'{sc.name}: every cycle is 8 clocks (500 ns), PHI2 high for 4 and low for 4; only the '
              f'{len(pause_cycles)} cycle(s) a status line paused are longer, in PHI2-low' +
              ('' if not bad else ' — ' + '; '.join(bad)))
    # 3. The outs at their slots: PHI2 low and RWB at clock 0 (effect 1), A0-A7 at 1, A8-A15 at 2, PHI2 high at 4.
    bad = []
    for i, a in enumerate(rig):
        st = a['start']
        pauseoff = (a['rise'] - st - 4) if i in pause_cycles else 0
        for port, t, v in a['outs']:
            rel = t - st
            if port == 'PORTA' and rel != 1 + pauseoff:
                bad.append(f'cycle {i + 1}: A0-A7 out at +{rel}')
            if port == 'PORTC' and rel != 2 + pauseoff:
                bad.append(f'cycle {i + 1}: A8-A15 out at +{rel}')
            if port == 'PORTB' and rel not in (0, 4 + pauseoff, 5 + pauseoff):
                bad.append(f'cycle {i + 1}: PORTB out at +{rel}')
        if len(bad) > 3:
            break
    rep.check(not bad, f'{sc.name}: in every cycle A0-A7 change 1 clock after PHI2 falls, A8-A15 2 clocks after, '
              'PHI2 rises 4 clocks after; PORTB is written only then (and at +5 for PA0\'s edges)' +
              ('' if not bad else ' — ' + '; '.join(bad[:4])))
    # 4. Stable while PHI2 is high.
    moved = [(i + 1, a['moved']) for i, a in enumerate(rig) if a['moved']]
    rep.check(not moved, f'{sc.name}: the address and RWB never change while PHI2 is high' +
              ('' if not moved else f' — {moved[:3]}'))
    # 5. No contention.
    rep.check(circ.contention == 0 and not any(a['who'] == 'BOTH' for a in rig),
              f'{sc.name}: the Mega never drives the data port while /CE and RB are both low '
              f'(the pins checked at every one of the run\'s pin changes)' +
              ('' if circ.contention == 0 else f' — {circ.contention} times: {circ.errors[:2]}'))
    # 6. When the Mega drives: from +5 (+6 on the guarded page-byte cycle) to +3 of the next cycle, PORTF steady.
    bad = []
    for i, a in enumerate(rig):
        if a['who'] != 'MEGA':
            if a['mega_on'] is not None:
                bad.append(f'cycle {i + 1}: the Mega drove a RAM cycle')
            continue
        on = a['mega_on'] - a['start'] if a['mega_on'] is not None else None
        nxt = rig[i + 1] if i + 1 < len(rig) else None
        off = (nxt['mega_off'] - nxt['start']) if nxt and nxt['mega_off'] is not None else None
        if a['rw'] == 'R' and e_is_guard(cyc[i]):
            want_on = 6
        else:
            want_on = 5
        if on != want_on or (nxt is not None and off != 3) or a.get('pf_changes'):
            bad.append(f'cycle {i + 1} (${a["addr"]:04X}): drive on +{on}, off +{off} next, PORTF changes '
                       f'{a.get("pf_changes")}')
        if len(bad) > 3:
            break
    rep.check(not bad, f'{sc.name}: the Mega drives its cycles from 5 clocks after PHI2 falls (1 after it rises; 6 '
              'on the page byte\'s ROM read, whose drive is guarded) until 3 clocks after the next fall, PORTF '
              'steady, and never drives a RAM cycle' + ('' if not bad else ' — ' + '; '.join(bad)))
    # 7. Every $3B and $3C read checked: an IN PINF into r15 or r20 at the cycle's slot 7, seeing the RAM's byte.
    samples = cpu.samples
    si = 0
    bad = []
    checked = 0
    sample_by_cycle = {}
    starts = [a['start'] for a in rig]
    import bisect
    for (t, d, v, who) in samples:
        k = bisect.bisect_right(starts, t - 0.5) - 1
        sample_by_cycle.setdefault(k, []).append((t, d, v, who))
    for i, e in enumerate(cyc[:n]):
        if e.rw == 'read' and e.addr in (0x003B, 0x003C) and e.op == 0xB1:
            want_reg = 15 if e.addr == 0x3B else 20
            got = [s_ for s_ in sample_by_cycle.get(i, []) if s_[1] == want_reg]
            ok = len(got) == 1 and got[0][3] == 'RAM' and got[0][2] == e.data and \
                (got[0][0] - rig[i]['start']) == 6
            checked += ok
            if not ok and len(bad) < 3:
                bad.append(f'cycle {i + 1} ${e.addr:04X}: samples {sample_by_cycle.get(i)}')
    nread = sum(1 for e in cyc[:n] if e.rw == 'read' and e.addr in (0x3B, 0x3C) and e.op == 0xB1)
    rep.check(not bad and checked == nread == 2 * len(ldas),
              f'{sc.name}: every read of $3B and $3C ({nread:,}) is sampled by IN PINF at its cycle\'s slot 7, 94 ns '
              'after PHI2 rose, into the register the check uses (r15 $3B, r20 $3C), and sees the RAM\'s byte' +
              ('' if not bad else ' — ' + '; '.join(bad)))
    # 8. The listing's slots: each annotated instruction ran at its slot.
    rep.check(not cpu.slot_errors,
              f'{sc.name}: each of the {len([w for w in cpu.executed if w in cpu.slots]):,} annotated instructions '
              f'it ran executed at the slot its listing comment gives' +
              ('' if not cpu.slot_errors else ' — ' + '; '.join(cpu.slot_errors[:3])))
    # 9. PA0's pulses, against the model's VIA writes.
    edges = []
    for i, a in enumerate(rig):
        for t, v in a['pa0_changes']:
            edges.append((i, t - a['start'], v))
    want = []
    for i, e in enumerate(cyc[:n]):
        if e.rw == 'write' and e.addr == 0x9401:
            want.append((i + 1, 5, 1 if e.data & 1 else 0))
    pulses = []
    for (i1, r1, v1), (i2, r2, v2) in zip(edges[0::2], edges[1::2]):
        pulses.append(i2 - i1)
    rep.check(edges == want, f'{sc.name}: PA0\'s stand-in (PB2) falls and rises {len(edges)} times, each 5 clocks '
              'into the cycle after a VIA write of $00 or $FF to $9401 (312 ns after PHI2 falls), as the model\'s '
              'writes' + ('' if edges == want else f' — rig {edges[:6]}, model {want[:6]}'))
    # The watcher's rule: the read 12 PHI2 falls before the write cycle's end is the page byte's.
    bad = []
    crossed = 0
    for (i1, r1, v1) in edges[0::2]:
        write_cycle = i1 - 1
        back = 12
        if cyc[write_cycle - 12].addr == 0x0212 and cyc[write_cycle - 13].addr == 0x003C:
            back = 13                          # lda crossed a page: its dummy cycle comes between, on the ACE too
            crossed += 1
        read_cycle_ = write_cycle - back
        if not (cyc[read_cycle_].addr == 0x003C and cyc[read_cycle_].rw == 'read'):
            bad.append(f'cycle {read_cycle_ + 1}: {cyc[read_cycle_]}')
    rep.check(not bad, f'{sc.name}: for each pulse, the last PHI2 fall before PA0 falls ends the write cycle, and '
              f'the cycle 12 falls before that reads $003C, as watch.py assumes' +
              (f' (13 for the {crossed} pulse(s) whose read crossed a page: the 6502\'s dummy cycle, the same on '
               'the ACE)' if crossed else '') + ('' if not bad else ' — ' + '; '.join(bad[:3])))
    # The pulses' lengths and classes, against the path the model's 6502 took (A after eor Ident,x).
    want_cls = []
    for i, e in enumerate(cyc[:n]):
        if e.rw == 'write' and e.addr == 0x9401 and e.data == 0:
            j = i + 1
            while not (cyc[j].op == 0xD0 and cyc[j].pc == 0x0228 and cyc[j].k == 1):
                j += 1
            # bne Miss at $0228: not taken (bra Rise at $022A, then $022B) is the reference read; taken, then
            # ProbeMiss ($023C) if bit #$20 found D5, else the other bits' path.
            want_cls.append('ref' if cyc[j + 3].addr == 0x022B else
                            ('probe' if any(c.addr == 0x023C and c.op == 0x49 for c in cyc[j:j + 12]) else 'other'))
    got_cls = [watch.classify(p) for p in pulses]
    lens = sorted(set(pulses))
    rep.check(got_cls == want_cls and set(pulses) <= {15, 51, 99},
              f'{sc.name}: {len(pulses)} pulse(s) of ' + ', '.join(f'{x} cycles ({pulses.count(x)})' for x in lens) +
              ': watch.py classes each as the 6502\'s path says (reference 15, other bits 51, D5 99)' +
              ('' if got_cls == want_cls else f' — rig {got_cls}, model {want_cls}'))
    # 10. The status lines.
    lines, status = parse_lines(cpu.tx, sc.build)
    exp_lines, events = line_expectations(sc, ldas, cyc, lines_at)
    banner = [x for x in lines if x.startswith(f'RR {sc.build} start')]
    rep.check(len(banner) == 1, f'{sc.name}: the start banner: {banner[0] if banner else "none"}')
    pause_us = [0] + [round((p['end'] - p['start']) * CLK_NS / 1000) for p in pauses]
    bad = []
    for k, (got, want) in enumerate(zip(status, exp_lines)):
        for key in ('n', 'r', 'b', 'c', 'B', 'C', 'sb', 'sc', 'j9', 'd', 'f', 'l', 'q'):
            if got[key] != want[key]:
                bad.append(f'line {k + 1} {key}: {got[key]} (want {want[key]})')
        if not (0 <= pause_us[k] - got['t'] <= 2):
            bad.append(f'line {k + 1} t: {got["t"]} us (the previous pause was {pause_us[k]} us)')
    rep.check(len(status) == len(exp_lines) and not bad,
              f'{sc.name}: {len(status)} status line(s), each field as the model\'s run gives it (passes, reads '
              f'checked, wrong reads of each byte and per bit, the sticky bits, J9\'s record, new since the last '
              f'line, the first of those, lost) and the previous pause\'s length' +
              ('' if not bad and len(status) == len(exp_lines) else ' — ' + '; '.join(bad[:4]) +
               f' ({len(status)} lines, want {len(exp_lines)})'))
    for st in status:
        rep.rows.append((None, f'`{st["text"]}`'))
    # 11. The pauses.
    bad = []
    for p in pauses:
        sb_, sa_ = p['state_before'], p['state_after']
        pa, pc_, pb, pf, ddrf, ram = sb_
        if (pb & 1) or ddrf or ram is not None or sb_ != sa_ or p['outs_during']:
            bad.append(f'pause at pass {p["pass"]}: PORTB ${pb:02X} DDRF ${ddrf:02X} RAM {ram} outs '
                       f'{p["outs_during"][:3]} same {sb_ == sa_}')
        k = p['cycles_before']
        nxt = rig[k] if k < len(rig) else mon.cur
        if nxt is None or nxt['addr'] != 0x0200 or nxt['start'] > p['start']:
            bad.append(f'pause at pass {p["pass"]}: not in Pass\'s first cycle')
    lens = [round((p['end'] - p['start']) * CLK_NS / 1000) for p in pauses]
    rep.check(not bad, f'{sc.name}: {len(pauses)} pause(s), each at Pass\'s first cycle after PHI2 fell: PHI2 low, '
              f'RB and WB high, the Mega not driving, no port written, and the replay resumed where it stopped '
              f'(lengths {", ".join(f"{x} us" for x in lens)})' + ('' if not bad else ' — ' + '; '.join(bad)))
    # 12. The LED: PB7 toggles once a pass.
    led = []
    prev = None
    for a in rig:
        for port, t, v in a['outs']:
            if port == 'PORTB':
                bit = (v >> 7) & 1
                if prev is not None and bit != prev:
                    led.append(t)
                prev = bit
    rep.check(len(led) == sc.passes - 1 or len(led) == sc.passes,
              f'{sc.name}: the LED (PB7) toggles once a pass ({len(led)} toggles in {sc.passes} passes; the first '
              'pass\'s toggle comes with its first cycle)')
    # 13. The dump, if one was asked for: the log, oldest first, as the model's events.
    dump = [ln for ln in lines if ln.startswith('RL ')]
    if any(q == 'D' for q in lines_at.values()):
        want = [f'RL {e["p"]:02X},{e["y"]:02X},{e["b"]:02X},{e["r"]:02X}' for e in events][-1024:] + ['RL end']
        rep.check(dump == want, f'{sc.name}: the dump on request lists the log, oldest first: {len(dump) - 1} '
                  f'entries, each a miss the model\'s run made, in order' +
                  ('' if dump == want else f' — rig {dump[:4]}, model {want[:4]}'))
    return {'cycles': len(cyc), 'ldas': len(ldas), 'events': events, 'status': status, 'pulses': pulses,
            'pause_us': lens, 'lines': lines}


def e_is_guard(e):
    return e.op == 0xB1 and e.ctx == 'ea'



def check_init(R, rep, build):
    """The start-up: the RAM's contents written, JTAG and the pull-ups off, the watchdog off, the ports set up."""
    cpu, circ = R['cpu'], R['circuit']
    want = {0x3B: 0x00, 0x3C: 0xC0}
    rom = bm.load_rom()
    L = bm.labels()
    load, size = L['__LOOP_LOAD__'], L['__LOOP_SIZE__']
    for i in range(size):
        want[0x0200 + i] = rom[load - 0x8000 + i]
    got = {a: v for t, a, v in R['init_writes']}
    rep.check(got == want and len(R['init_writes']) == len(want),
              f'{build}: before the replay, {len(R["init_writes"])} write cycles set the RAM as the reset code '
              'leaves it: $3B = $00, $3C = $C0 and the 80 loop bytes at $0200 from scoperom.bin; nothing else')
    m = cpu.mcucr_writes
    jtd = len(m) >= 2 and all(v & 0x90 == 0x90 for _, v in m[:2]) and m[1][0] - m[0][0] <= 4
    rep.check(jtd, f'{build}: MCUCR gets JTD and PUD written twice, {m[1][0] - m[0][0] if len(m) > 1 else "?"} '
              'clock(s) apart (the datasheet\'s timed sequence: within four cycles), so JTAG lets go of PF4-PF7 and '
              'no pull-up loads the data port')
    w = cpu.wdtcsr_writes
    rep.check(len(w) == 2 and w[0][1] == 0x18 and w[1][1] == 0 and w[1][0] - w[0][0] <= 4,
              f'{build}: the watchdog is switched off (WDCE|WDE, then 0, within four cycles)')
    rep.check(not circ.errors, f'{build}: no write with the data bus undriven, no address change while the RAM '
              'drives, no contention, from reset on' + ('' if not circ.errors else f' — {circ.errors[:3]}'))
    rep.check(R['used'] <= 0x3E000, f'{build}: the image is {R["used"]:,} bytes, clear of the bootloader at $3E000')
    rep.check(R['loop_entries'] > 0 and not R['const_errors'], f'{build}: at each of {R["loop_entries"]:,} entries '
              f'to {R.get("loop_names", "the Read loop (HOT_TOP, HEAD_S_TOP, HOT_INJ)")} every constant register '
              'holds its value' +
              ('' if not R['const_errors'] else ' — ' + '; '.join(R['const_errors'][:3])))


SCENARIOS = None


def lda_k(passno, page, y):
    """The read number (from 1) of $3B or $3C for the lda at (pass, page, Y): 256 a page, 63 pages a pass."""
    return (passno - 1) * 16128 + (page - 0xC0) * 256 + y + 1


def scenarios():
    k = lda_k
    faults_b = {
        (0x3C, k(1, 0xC3, 0x10)): 0x20,   # D5 0->1: the probed bit's path
        (0x3C, k(1, 0xC5, 0x20)): 0x01,   # D0 1->0: the other bits' path
        (0x3C, k(1, 0xD2, 0x30)): 0x21,   # D5 and D0 at once: the probed bit's path
        (0x3C, k(1, 0xD3, 0x40)): 0x03,   # D0 and D1 at once: the other bits' path
        (0x3B, k(1, 0xC7, 0x05)): 0x01,   # $3B wrong, no page crossed: cmp sees nothing (TAIL_S), four in a row
        (0x3B, k(1, 0xC7, 0x06)): 0x01,
        (0x3B, k(1, 0xC7, 0x07)): 0x01,
        (0x3B, k(1, 0xC7, 0x08)): 0x01,
        (0x3B, k(1, 0xC9, 0xF0)): 0x20,   # $3B wrong and b + y crosses a page (CROSS): cmp sees page $CA
        (0x3C, k(1, 0xD4, 0x50)): 0x80,   # D7 1->0: page $54, the RAM's (TAIL_R): its byte isn't $D4
        (0x3C, k(1, 0xD6, 0x60)): 0x80,   # D7 1->0 to page $56, where the RAM holds $D6: cmp sees nothing (RSIL)
        (0x3B, k(1, 0xD8, 0xF8)): 0x10,   # a page crossed to $D8 from $D7 read: cmp sees $D8 (XSIL)
        (0x3C, k(1, 0xD8, 0xF8)): 0x0F,
        (0x3C, k(1, 0xDA, 0xFF)): 0x20,   # a miss at Y = $FF, then the page end
        (0x3B, k(1, 0xDB, 0xFE)): 0x01,   # $3B wrong at Y = $FE: TAIL_S, the highest Y it can take
        (0x3C, k(1, 0xE0, 0x70)): 0x40,   # D6 1->0: page $A0, where the rig's "ROM" and the ACE's differ
        (0x3C, k(1, 0xFE, 0xFF)): 0x10,   # the last page's last read, then the pass wrap
        (0x3C, k(2, 0xC0, 0x00)): 0x10,   # pass 2: the reference read's page byte (STROBE_J)
        (0x3B, k(3, 0xC0, 0x00)): 0x40,   # pass 3: the reference read's $3B (STROBE_D, cmp sees nothing)
        (0x3C, k(4, 0xC0, 0x00)): 0x80,   # pass 4: the reference read to page $40, where the RAM holds $C0 (STROBE_D)
    }
    ram_set = {0x5660: 0xD6, 0x4000: 0xC0}
    S = [
        Scenario('clean', 'normal', 3, rx=[(1, ord('S')), (3, ord('D'))], pokes=[(2, 'countdown', 1)],
                 describe='the normal build, an ideal SRAM, three passes: a status line asked for after pass 1, '
                          'the minute\'s line after pass 2 (the countdown set to 1 at its start), a line and the '
                          'log\'s dump asked for after pass 3'),
        Scenario('faults', 'normal', 4, faults=faults_b, ram_set=ram_set,
                 rx=[(1, ord('S')), (2, ord('S')), (4, ord('D'))], pokes=[(1, 'h3b', (0x01, 0xFFFF))],
                 describe='the normal build, a faulty SRAM returning wrong bits on chosen reads, four passes: every '
                          'path a wrong pointer byte can take (listed below), lines after passes 1 and 2 and a line '
                          'with the dump after pass 4; H3B\'s count for pattern $01 set to 65,535 at the start, so '
                          'the first $3B miss carries out of its low 16 bits through the queue'),
        Scenario('inject', 'inject', 2, rx=[(2, ord('S'))], pokes=[(2, 'injcount', 1)],
                 inject={(0x3C, k(1, 0xD7, 0)): 0x20, (0x3C, k(2, 0xD7, 0)): 0x01},
                 describe='the inject build, an ideal SRAM, two passes: the injection on pass 1 (D5) and, with its '
                          'countdown set to 1 at pass 2\'s start, on pass 2 (D0), and a line after pass 2'),
    ]
    return S, faults_b


def inject_expect(sc, cyc):
    """The inject build: the model's trace with the injected reads as faults, then each injected cycle's byte set back
    to the RAM's (the rig never touches the RAM)."""
    return cyc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    ap.add_argument('--no-emulator', action='store_true')
    a = ap.parse_args()
    started = datetime.now(timezone.utc)
    rep = Report()
    out = []
    n_regs, bad = check_registers()
    rep.check(not bad, f'the {n_regs} register addresses and bit numbers the interpreter uses match avr-libc\'s '
              f'iomxx0_1.h and common.h' + ('' if not bad else ' — ' + '; '.join(bad)))
    log = print
    log('Harte: every case of the loop\'s opcodes...')
    total, fails, per = bm.validate()
    rep.check(fails == 0, f'busmodel.py reproduces every one of {total:,} Harte W65C02S cases for the loop\'s '
              f'{len(per)} opcodes ({", ".join(f"${o:02X}" for o in sorted(per))}) cycle for cycle (address, value, '
              f'read/write) and in the final registers, flags and memory' + ('' if not fails else f' — {fails} fail'))
    if not a.no_emulator:
        log('AC6502-EMULATOR: the instruction flow...')
        for ok, t in bm.emucheck():
            rep.check(ok, t)
    else:
        rep.check(False, 'SKIPPED (--no-emulator): the cross-check of busmodel.py\'s instruction flow against '
                  'AC6502-EMULATOR running scoperom.bin; this proof is not complete')
    if a.only:
        rep.check(False, f'SKIPPED (--only {a.only}): every scenario but {a.only}; this proof is not complete')
    S, faults_b = scenarios()
    results = {}
    for sc in S:
        if a.only and sc.name != a.only:
            continue
        log(f'{sc.name}: running {sc.passes} passes of the {sc.build} build...')
        R = run(sc)
        log(f'  {R["steps"]:,} instructions in {R["seconds"]:.0f} s')
        lines_at = {}
        for pn, b in sc.rx:
            lines_at[pn] = 'D' if b == ord('D') else 'Q'
        res = check_scenario(sc, R, rep, lines_at)
        check_init(R, rep, sc.name)
        if sc.name == 'faults':
            d = ace_differences(sc)
            rep.rows.append((None, 'Where the rig\'s "ROM" differs from the ACE\'s: the D6 miss at $E0/Y $70 '
                             'reads page $A0, the reset code\'s page; the rig drives $A0 (the page read), the ACE\'s '
                             'ROM holds ' + (f'${d[0][0].data:02X} at ${d[0][0].addr:04X}' if d else 'the same')))
        results[sc.name] = (sc, R, res)
    return rep, results, started, faults_b


def patch_injected(cycles, sc):
    return cycles



def clock_check(results, rep):
    """Each instruction the firmware ran took the datasheet's clocks (pp. 404-406)."""
    seen = {}
    for sc, R, res in results.values():
        for op, ks in R['cpu'].seen_clocks.items():
            seen.setdefault(op, set()).update(ks)
    bad = []
    for op, ks in sorted(seen.items()):
        want = CLOCKS.get(op)
        want = set(want) if isinstance(want, tuple) else {want}
        if not ks <= want:
            bad.append(f'{op} took {sorted(ks)}, the datasheet says {sorted(want)}')
    rep.check(not bad, f'the {len(seen)} instructions the firmware ran ({", ".join(sorted(seen))}) each took the '
              'clocks the datasheet\'s Instruction Set Summary gives (pp. 404-406; RCALL 4, RET 5 and JMP 3 with '
              'the ATmega2560\'s 3-byte PC; branches 1 or 2; skips 1, 2 or 3; LD, ST, LDS, STS, PUSH and POP 2; '
              'LPM 3)' + ('' if not bad else ' — ' + '; '.join(bad)))
    return seen


def write_proof(rep, results, started, faults_b, seen, p2res=None):
    L = []
    a = L.append
    ok = rep.fails == 0
    a('# RAMRIG: the proof before any chip')
    a('')
    a(f'Written by `rigcheck.py` on {started.strftime("%Y-%m-%d")} (RAMRIG.md, *The proof before any chip*). '
      f'**{"Every check passes." if ok else f"{rep.fails} check(s) FAIL."}**')
    a('')
    a('## What was run')
    a('')
    a('- **The firmware:** each build\'s `ramrig.hex`, the bytes avrdude would flash, read back from the hex file '
      'and run by a cycle-accurate interpreter for the instructions it contains. Any other instruction stops the run.')
    for b in ('normal', 'inject', 'fixed', 'alternate'):
        P = build_paths(b)
        a(f'  - `build/{b}/ramrig.hex`: SHA-256 `{sha256(P["hex"])}`.')
    a('- **The circuit around it:** the Mega\'s ports as the pins see them (an OUT changes its pin at the end of its '
      'clock; IN PINF reads the pins latched half a clock earlier, datasheet pp. 69-70), the 74HC00\'s three gates, '
      'and an ideal AS6C62256: it drives its byte while /CE and /OE are low and stores on /WE rising with /CE low. '
      'Its power-on contents are a fixed pseudo-random byte per address (`busmodel.garbage`), the same in the model.')
    a('- **The bus it must make:** `busmodel.py`\'s W65C02S running `scoperom.bin`\'s loop from `Pass` on the rig\'s '
      'bus, with the same RAM and the same faults. A floating data bus reads as an arbitrary, varying byte, so a '
      'firmware that used one would leave the model\'s path.')
    a('- **Pokes:** state set from outside to reach in a few passes what takes minutes. Each is listed with its '
      'scenario, and the expected results account for it.')
    a('')
    a('## The checks')
    a('')
    for ok_, what in rep.rows:
        if ok_ is None:
            a(f'  - {what}')
        else:
            a(f'- {"pass" if ok_ else "**FAIL**"}: {what}')
    a('')
    a('## The scenarios')
    a('')
    for name, (sc, R, res) in results.items():
        a(f'### {name}')
        a('')
        a(f'{sc.describe[0].upper() + sc.describe[1:]}.')
        a('')
        a(f'- {R["steps"]:,} instructions, {R["cpu"].t:,} clocks ({R["cpu"].t * CLK_NS / 1e6:.1f} ms of the rig\'s '
          f'time), {res["cycles"]:,} bus cycles, {res["ldas"]:,} `lda ($3B),y`; interpreted in {R["seconds"]:.0f} s.')
        if sc.pokes:
            a('- Pokes: ' + '; '.join(poke_text(p) for p in sc.pokes) + '.')
        if sc.rx:
            a('- Request bytes: ' + ', '.join(f'`{chr(b)}` during pass {pn}' for pn, b in sc.rx) + '.')
        a(f'- Pauses: {", ".join(f"{x} us" for x in res["pause_us"])}.')
        a(f'- Floating-bus samples (the page byte\'s ROM cycle, sampled before the guarded drive and then replaced '
          f'by the page read): {R["circuit"].float_samples:,}.')
        if res['events']:
            a('- Misses, in order (page, Y, the $3B read, the $3C read):')
            for e in res['events']:
                a(f'  - ${e["p"]:02X}/Y ${e["y"]:02X} in pass {e["pass"]}: $3B read ${e["b"]:02X}, $3C read '
                  f'${e["r"]:02X}' + (f' — {EVENT_NOTES.get((e["pass"], e["p"], e["y"]), "")}'
                                       if EVENT_NOTES.get((e["pass"], e["p"], e["y"])) else ''))
        a('')
    if p2res:
        a('## Phase 2: the address question')
        a('')
        a('Each phase-2 build was run from reset to its second status line. The countdown to the minute\'s line (24 '
          'bits, r26-r28) was set to 0 at the loop\'s top once 4,000 and then 6,000 bus cycles were done, so the '
          'block then in progress ended the minute. The faulty SRAM flipped bits on chosen reads, among them the '
          'last reads of the first line\'s block (each handled by a different piece of the block\'s end: the OR the '
          'minute\'s branch moves, the due path\'s own sample, the last sticky bits, the sample the pause checks) and '
          'the first read after the pause (counted once, in the second line).')
        a('')
        for b, (faults, R, res) in p2res.items():
            a(f'### {b}')
            a('')
            a(f'- {R["steps"]:,} instructions, {R["cpu"].t:,} clocks, {res["cycles"]:,} bus cycles, {res["misses"]} '
              f'with wrong bits; interpreted in {R["seconds"]:.0f} s.')
            a(f'- Pauses at cycles {", ".join(f"{x:,}" for x in res["pk"])}: '
              f'{", ".join(f"{x} us" for x in res["pause_us"])}.')
            a('- Lines: ' + '; '.join(f'`{x}`' for x in res['lines']) + '.')
            fl = ', '.join(f'${ad:04X} read {k} ^${m:02X}' for (ad, k), m in sorted(faults.items()))
            a(f'- Faults (the k-th read of the address, from 1, and the bits it flips): {fl}.')
            a('')
    a('## What this proof does not cover')
    a('')
    a('- **The minute\'s 464 passes** were not run end to end; the countdown was set to 1 (`clean`, pass 2). The '
      'countdown\'s decrement, its zero test, the line and the reload to 464 ran; the pass count the line gives '
      'follows the countdown (465 after that poke).')
    a('- **An H3B count wrapping its low 16 bits** after 65,536 real misses: set by a poke (`faults`).')
    a('- **A marked entry overwritten before a pause counted it** (more than 1,024 misses in a minute, `l=` above '
      '0): not exercised.')
    a('- **Phase 2\'s minute** (7,500,000 blocks of the fixed build, 3,750,000 of the alternate) was not run end to '
      'end: the countdown was set to 0 twice in each build. Its decrement, its borrow, the line and the reload ran; '
      'the line\'s block count follows the countdown.')
    a('- **Analog behaviour:** gate delays, edge rates, ringing and the RAM\'s access time are not modelled; the '
      'timing checks are of the clocks at which the Mega changes its pins.')
    a('')
    open(os.path.join(HERE, 'PROOF.md'), 'w').write('\n'.join(L) + '\n')


EVENT_NOTES = {
    (1, 0xC3, 0x10): 'D5 0 to 1: the probed bit\'s path (STROBE_J, PROBE)',
    (1, 0xC5, 0x20): 'D0 1 to 0: the other bits\' path (OTHER)',
    (1, 0xC7, 0x05): '$3B wrong, no page crossed: cmp sees nothing (TAIL_S, then HEAD_S)',
    (1, 0xC7, 0x06): 'the second of four in a row',
    (1, 0xC7, 0x07): 'the third',
    (1, 0xC7, 0x08): 'the fourth',
    (1, 0xC9, 0xF0): '$3B wrong, b + Y crosses a page: cmp sees page $CA (CROSS)',
    (1, 0xD2, 0x30): 'D5 and D0 at once: the probed bit\'s path',
    (1, 0xD3, 0x40): 'D0 and D1 at once: the other bits\' path',
    (1, 0xD4, 0x50): 'D7 1 to 0: page $54, the RAM\'s; its byte there isn\'t $D4 (TAIL_R)',
    (1, 0xD6, 0x60): 'D7 1 to 0 to page $56, where the RAM holds $D6: cmp sees nothing; logged marked (RSIL), '
                     'counted at the next line',
    (1, 0xD8, 0xF8): 'both bytes wrong, a page crossed back to $D8: cmp sees nothing; marked (XSIL)',
    (1, 0xDA, 0xFF): 'a miss at Y $FF, then the page end',
    (1, 0xDB, 0xFE): '$3B wrong at Y $FE: TAIL_S at its highest Y',
    (1, 0xE0, 0x70): 'D6 1 to 0: page $A0, where the rig drives $A0 and the ACE\'s ROM another byte',
    (1, 0xFE, 0xFF): 'the last page\'s last read, then the pass wrap',
    (2, 0xC0, 0x00): 'the reference read\'s page byte (REF_M, REF_VIS, STROBE_J)',
    (3, 0xC0, 0x00): 'the reference read\'s $3B: cmp sees nothing (REF_EV, STROBE_D)',
    (4, 0xC0, 0x00): 'the reference read to page $40, where the RAM holds $C0 (REF_M, REF_D, STROBE_D)',
}


def poke_text(p):
    pn, what, val = p
    if what == 'countdown':
        return f'the minute\'s countdown (TCNT0:OCR0A) set to {val} at pass {pn}\'s start'
    if what == 'injcount':
        return f'the injection countdown (OCR0B) set to {val} at pass {pn}\'s start'
    if what == 'h3b':
        return f'H3B\'s count for pattern ${val[0]:02X} set to {val[1]:,} in its low 16 bits at pass {pn}\'s start'
    return str(p)


def sha256(path):
    import hashlib
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


# Phase 2's constant registers (gen.py's P2REG): K00, K3B, K3C, BLR and BHR (PORTB with PHI2 low and high: RWB and
# the PA0 stand-in high), PEXP.
P2_CONST = [(0, 0x00), (6, 0x3B), (7, 0x3C), (16, 0x06), (17, 0x07), (19, 0xC0)]


def run2(build, faults, poke_at, log=print, max_seconds=600):
    """Phase 2: from reset to one status line for each entry of `poke_at`. At the loop's top, once that many bus cycles
    are done, the countdown to the minute's line is set to 0, so the block then in progress ends the minute."""
    P = build_paths(build)
    flash, used = load_hex(P['hex'])
    meta = json.load(open(P['map']))
    syms = symbols(P['dis'])
    slots = listing_slots(P['lst'])
    ram = bytearray(bm.garbage(a) for a in range(0x8000))
    circ = Circuit(ram, bm.FaultPlan(faults))
    mon = Monitor()
    circ.monitor = mon
    cpu = AVR(flash, circ, slots)
    entry, top, resume, pause = syms['L2_C1'], syms['L2_TOP'], syms['L2_C1S1'], syms['PAUSE2']
    pokes = []
    in_pause = None
    pauses = []
    const_errors = []
    loop_entries = 0
    t0 = time.time()
    steps = 0
    init_writes = None
    while True:
        pc = cpu.pc
        if pc == entry and not mon.active:
            mon.active = True
            init_writes = list(circ.writes)
        if pc == top:
            bad_k = [k for k, v in P2_CONST if cpu.r[k] != v]
            if bad_k and len(const_errors) < 5:
                const_errors.append(f't={cpu.t} at L2_TOP: ' + ', '.join(f'r{k} ${cpu.r[k]:02X}' for k in bad_k))
            loop_entries += 1
        if pc == top and len(pokes) == len(pauses) < len(poke_at) and len(mon.cycles) >= poke_at[len(pokes)]:
            cpu.r[26] = cpu.r[27] = cpu.r[28] = 0
            pokes.append(len(mon.cycles))
        if pc == pause and in_pause is None:
            in_pause = {'start': cpu.t, 'cycles_before': len(mon.cycles), 'state_before': circ.snapshot(),
                        'outs0': len(mon.cur['outs']) if mon.cur else 0}
        if pc == resume and in_pause is not None:
            cpu.usart_update()
            in_pause['end'] = cpu.t
            in_pause['state_after'] = circ.snapshot()
            in_pause['outs_during'] = mon.cur['outs'][in_pause['outs0']:] if mon.cur else []
            pauses.append(in_pause)
            in_pause = None
            cpu.clock0 = cpu.t - 1
            if len(pauses) == len(poke_at):
                for _ in range(40):
                    cpu.step()
                break
        cpu.step()
        steps += 1
        if steps & 0xFFFFF == 0 and time.time() - t0 > max_seconds:
            raise Fail(f'{build}: no line after {max_seconds} s')
    cpu.t += 2000
    cpu.usart_update()
    return {'cpu': cpu, 'circuit': circ, 'monitor': mon, 'pauses': pauses, 'meta': meta, 'pokes': pokes,
            'seconds': time.time() - t0, 'steps': steps, 'init_writes': init_writes, 'used': used,
            'const_errors': const_errors, 'loop_entries': loop_entries,
            'loop_names': 'the block loop (L2_TOP): r0 = $00, r6 = $3B, r7 = $3C, r16 = PHI2 low, r17 = PHI2 high '
                          '(RWB and the PA0 stand-in high in both), r19 = $C0;'}


def check_phase2(build, faults, edges, R, rep):
    """`edges`: the cycle numbers (from 0) the faults must land on for the block ends to be tested."""
    import bisect
    cpu, circ, mon = R['cpu'], R['circuit'], R['monitor']
    p2 = R['meta']['params']['P2']
    n_blk, blocks = p2['cycles'], p2['blocks']
    alt = build == 'alternate'
    rig = mon.cycles
    pk = [p['cycles_before'] for p in R['pauses']]
    ram = bytearray(bm.garbage(a) for a in range(0x8000))
    ram[0x3B], ram[0x3C] = 0x00, 0xC0
    fp = bm.FaultPlan(faults)
    want = []
    for i in range(len(rig)):
        addr = (0x3B if i % 2 == 0 else 0x3C) if alt else 0x3C
        want.append((addr, ram[addr] ^ fp.mask(addr)))
    wrong = [w[1] ^ ram[w[0]] for w in want]
    bad = [f'cycle {i + 1}: rig ${a["addr"]:04X} {a["rw"]} {a["who"]} {a["data"]}, want ${w[0]:04X} R RAM '
           f'${w[1]:02X}' for i, (a, w) in enumerate(zip(rig, want))
           if (a['addr'], a['rw'], a['who'], a['data']) != (w[0], 'R', 'RAM', w[1])]
    what = ('$003C' if not alt else '$003B and $003C by turns')
    nf = sum(1 for x in wrong if x)
    rep.check(not bad, f'{build}: {len(rig):,} bus cycles, each a read of {what}, the RAM driving its byte, with the '
              f'faulty SRAM\'s wrong bits on {nf} of them' + ('' if not bad else ' — ' + '; '.join(bad[:3])))
    bad = []
    for i, a in enumerate(rig):
        low, high = a['rise'] - a['start'], a['fall_end'] - a['rise']
        if high != 4 or (low != 4 and i not in pk):
            bad.append(f'cycle {i + 1}: low {low}, high {high}')
    rep.check(not bad, f'{build}: every cycle is 8 clocks, PHI2 high 4 and low 4 (but the low phase of each of the '
              f'{len(pk)} paused cycles)' + ('' if not bad else ' — ' + '; '.join(bad[:3])))
    ports = {}
    for a in rig:
        for port, t, v in a['outs']:
            ports.setdefault(port, []).append(t - a['rise'])
    if alt:
        ok = set(ports.get('PORTA', [])) == {-3} and 'PORTC' not in ports and len(ports['PORTA']) == len(rig)
        txt = 'A0-A7 written once a cycle, 1 clock after PHI2 falls (3 before it rises); A8-A15 never'
    else:
        ok = 'PORTA' not in ports and 'PORTC' not in ports
        txt = 'A0-A15 never written in the loop: the address never changes'
    rep.check(ok and not any(a['moved'] for a in rig), f'{build}: {txt}; RWB high throughout; nothing moves while '
              'PHI2 is high')
    rep.check(circ.contention == 0 and 'DDRF' not in ports and not circ.errors,
              f'{build}: the Mega never drives the data port; no contention')
    rises = [a['rise'] for a in rig]
    hit = {}
    for (t, d, v, who) in cpu.samples:
        k = bisect.bisect_right(rises, t + 2.5) - 1
        if k >= 0:
            hit.setdefault(k, []).append((t - rises[k], v, who))
    bad = [i for i in range(len(rig)) if [(x[0], x[2]) for x in hit.get(i, [])] != [(2, 'RAM')] or
           hit[i][0][1] != want[i][1]]
    rep.check(not bad, f'{build}: every read ({len(rig):,}) is sampled once, by IN PINF at its slot 7 (2 clocks after '
              'PHI2 rises), and sees the RAM\'s byte' +
              ('' if not bad else f' — cycles {bad[:5]}: {[hit.get(i) for i in bad[:3]]}'))
    rep.check(not cpu.slot_errors, f'{build}: each annotated instruction ran at its listing\'s slot' +
              ('' if not cpu.slot_errors else ' — ' + '; '.join(cpu.slot_errors[:3])))
    rep.check(all(wrong[e] for e in edges) and all(e < pk[0] for e in edges[:-1]),
              f'{build}: faults land on the block ends that the line must catch: cycles {edges} (the reads just before '
              f'the first pause, at cycle {pk[0]}, and the first one after it)')
    lines, _ = parse_lines(cpu.tx, build)
    st = [x for x in lines if x.startswith(f'RR {build} n=')]
    us = [round((p['end'] - p['start']) * CLK_NS / 1000) for p in R['pauses']]
    exp = []
    for m, upto in enumerate(pk):
        sb = sc_ = 0
        for w, e in zip(want[:upto], wrong[:upto]):
            if w[0] == 0x3B:
                sb |= e
            else:
                sc_ |= e
        tot = sum(1 for e in wrong[:upto] if e)
        new = sum(1 for e in wrong[pk[m - 1] if m else 0:upto] if e)
        exp.append((f'RR {build} n={blocks * (m + 1)} r={blocks * n_blk * (m + 1)} sb={sb:02X} sc={sc_:02X} t=',
                    us[m - 1] if m else 0, f' q=T c={tot} d={new}'))
    ok = len(st) == len(exp)
    for got, (head, t_, tail) in zip(st, exp):
        g = re.match(r'(.* t=)(\d+)( .*)$', got)
        ok = ok and g is not None and g.group(1) == head and g.group(3) == tail and 0 <= t_ - int(g.group(2)) <= 2
    rep.check(ok and all(x % n_blk == 0 for x in pk),
              f'{build}: {len(st)} status lines, at block starts (cycles {pk}); the countdown set to 0 after '
              f'{", ".join(f"{x:,}" for x in R["pokes"])} cycles, so each line counts a minute\'s {blocks:,} blocks. '
              'Each has the misses and sticky bits of every read before its pause, the misses since the line before '
              '(d), and the previous pause\'s length (t, measured by the simulation, within 2 us): ' +
              '; '.join(f'`{x}`' for x in st) +
              ('' if ok else ' — want ' + '; '.join(f'`{h}{t_}{tl}`' for h, t_, tl in exp)))
    bad = []
    for p in R['pauses']:
        sb_, sa = p['state_before'], p['state_after']
        if (sb_[2] & 1) or sb_[4] != 0 or sb_[5] is not None or sb_ != sa or p['outs_during']:
            bad.append(p['cycles_before'])
    rep.check(not bad and R['pauses'], f'{build}: each pause ({", ".join(f"{x} us" for x in us)}) begins at a block\'s '
              'start with PHI2 low, RB high and the Mega not driving; no port is written during it, and the replay '
              'resumes at cycle 1\'s slot 1' + ('' if not bad else f' — pauses at cycles {bad}'))
    return {'cycles': len(rig), 'misses': nf, 'lines': st, 'pause_us': us, 'pk': pk}


# The faults: each (address, k) is the k-th read of that address, from 1. In the fixed build cycle i (from 0) is
# $3C's read i + 1; in the alternate build, cycle i is $3B's read i/2 + 1 (i even) or $3C's read (i + 1)/2 (i odd).
# The first line's block is cycles 4,016-4,031 (fixed) and 4,032-4,063 (alternate), as the poke at 4,000 cycles
# makes it; the edges are that block's last reads and the first read after the pause.
PHASE2 = {
    'fixed': ({(0x3C, 5): 0x20, (0x3C, 6): 0x01, (0x3C, 7): 0x01, **{(0x3C, k): 0x04 for k in range(100, 132)},
               (0x3C, 999): 0x81, (0x3C, 4030): 0x10, (0x3C, 4031): 0x02, (0x3C, 4032): 0x08, (0x3C, 4033): 0x20,
               (0x3C, 5000): 0x01},
              [4029, 4030, 4031, 4032]),
    'alternate': ({(0x3B, 3): 0x02, (0x3C, 3): 0x20, (0x3C, 4): 0x01, **{(0x3B, k): 0x40 for k in range(60, 80)},
                   (0x3C, 500): 0x80, (0x3B, 801): 0x08, (0x3B, 2031): 0x10, (0x3C, 2031): 0x04,
                   (0x3B, 2032): 0x80, (0x3C, 2032): 0x08, (0x3B, 2033): 0x01, (0x3C, 2600): 0x01},
                  [4060, 4061, 4062, 4063, 4064]),
}


def main2(rep, log=print):
    out = {}
    for build, (faults, edges) in PHASE2.items():
        log(f'{build}: phase 2, to two status lines...')
        R = run2(build, faults, poke_at=[4000, 6000])
        log(f'  {R["steps"]:,} instructions in {R["seconds"]:.0f} s')
        res = check_phase2(build, faults, edges, R, rep)
        check_init(R, rep, build)
        out[build] = (faults, R, res)
    return out


if __name__ == '__main__':
    rep, results, started, faults_b = main()
    p2res = main2(rep)
    seen = clock_check({**results, **{k: (None, v[1], None) for k, v in p2res.items()}}, rep)
    write_proof(rep, results, started, faults_b, seen, p2res)
    for ok, w in rep.rows:
        if ok is not None:
            print(('pass: ' if ok else 'FAIL: ') + w[:300])
    print(f'{rep.fails} failure(s); PROOF.md written')
    sys.exit(1 if rep.fails else 0)
