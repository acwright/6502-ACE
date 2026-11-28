#!/usr/bin/env python3
"""riglog.py: log RAMRIG's status lines with UTC times (RAMRIG.md, *The runs*). Author: A.C. Wright.

    python3 riglog.py --out ../../logs/<date>-ramrig/T1/riglog.log [--port /dev/cu.usbmodemXXXX] [--minutes 60]
                      [--final] [--dump]

Reads the Mega's USB serial port at 1,000,000 baud and appends every line to the log, each after its UTC time:

    2026-11-28T14:02:11.347Z RR normal n=464 r=14966784 sb=00 sc=00 j9=FF l=0 t=861 q=T b=0 c=0 B=0 C=0 d=0 f=-

Every status line is a pause in the rig's bus (its length, in microseconds, is the next line's t=), so the log is
also the record of the pauses. A line with new misses since the line before (d= above 0) is also printed with
"MISS" in front. The phase-2 builds' lines (RR fixed ..., RR alternate ...) are logged the same way.

--minutes ends the log after that long; Ctrl-C ends it at any time. --final sends a byte asking for one more line
before ending, and --dump sends 'D', which asks for a line and then the rig's log of misses (RL lines, oldest first).
Either reply comes at the end of the pass in progress, within 130 ms.

Opening the port restarts the Mega: the Arduino's USB chip pulses its reset when the host raises DTR, as every open
does. So start riglog.py first, and the rig's count starts with it: its first line is the "start" banner.

pyserial is used if it imports; otherwise the port is opened with termios, and macOS's IOSSIOSPEED ioctl sets the
non-standard speed. (node-serialport reads nothing on this Mac; this does not use it.)
"""
import argparse, fcntl, glob, os, select, sys, termios, time
from datetime import datetime, timezone

BAUD = 1_000_000
IOSSIOSPEED = (0x80045402, 0x80085402)      # _IOW('T', 2, user_shspeed_t), then _IOW('T', 2, speed_t)


def utc():
    t = datetime.now(timezone.utc)
    return t.strftime('%Y-%m-%dT%H:%M:%S.') + f'{t.microsecond // 1000:03d}Z'


class Port:
    """The serial port: pyserial if it imports, else termios."""

    def __init__(self, path, baud=BAUD, log=print):
        self.path = path
        self.ser = None
        self.fd = None
        self.how = None
        try:
            import serial  # noqa: F401
            self.ser = serial.Serial()
            self.ser.port = path
            self.ser.baudrate = baud
            self.ser.timeout = 0.2
            try:
                self.ser.open()
            except Exception as e:                  # a pty can't take the speed: open it without one
                if 'Inappropriate ioctl' not in str(e) and 'Errno 25' not in str(e):
                    raise
                self.ser = serial.Serial(path, timeout=0.2)
                log(f'riglog: {path} would not take {baud:,} baud ({e}); opened at its default')
            self.how = f'pyserial {serial.__version__}'
            return
        except ImportError:
            pass
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attr = termios.tcgetattr(self.fd)
        iflag, oflag, cflag, lflag, ispeed, ospeed, cc = attr
        iflag = 0
        oflag = 0
        lflag = 0
        cflag = (cflag & ~(termios.CSIZE | termios.PARENB | termios.CSTOPB)) | termios.CS8 | termios.CREAD | \
            termios.CLOCAL
        cc[termios.VMIN] = 0
        cc[termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, [iflag, oflag, cflag, lflag, termios.B9600, termios.B9600, cc])
        speed = None
        for req in IOSSIOSPEED:
            try:
                fcntl.ioctl(self.fd, req, baud.to_bytes(4 if req == IOSSIOSPEED[0] else 8, sys.byteorder))
                speed = baud
                break
            except OSError as e:
                err = e
        self.how = 'termios' + (f', IOSSIOSPEED {speed:,}' if speed else f' (the speed not set: {err})')
        if not speed:
            log(f'riglog: {path} would not take {baud:,} baud ({err}); a pty has no speed, a real port must')
        termios.tcflush(self.fd, termios.TCIFLUSH)

    def read(self):
        if self.ser:
            n = self.ser.in_waiting
            return self.ser.read(n or 1)
        r, _, _ = select.select([self.fd], [], [], 0.2)
        if not r:
            return b''
        try:
            return os.read(self.fd, 4096)
        except BlockingIOError:
            return b''

    def write(self, b):
        if self.ser:
            self.ser.write(b)
            self.ser.flush()
        else:
            os.write(self.fd, b)

    def close(self):
        if self.ser:
            self.ser.close()
        elif self.fd is not None:
            os.close(self.fd)


def find_port():
    ports = sorted(glob.glob('/dev/cu.usbmodem*'))
    if len(ports) != 1:
        raise SystemExit(f'riglog: {"no" if not ports else len(ports)} /dev/cu.usbmodem* port(s) found'
                         f'{": " + ", ".join(ports) if ports else ""}; give one with --port')
    return ports[0]


def is_miss(line):
    """New misses since the line before: d= above 0 (b= and c= count from the start, so they stay above 0)."""
    f = dict(x.split('=', 1) for x in line.split()[2:] if '=' in x)
    return f.get('d', '0') not in ('0', '')


def run(a, log=print):
    path = a.port or find_port()
    p = Port(path, a.baud, log)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out = open(a.out, 'a', buffering=1)
    out.write(f'{utc()} # riglog: {path}, {a.baud:,} baud, {p.how}\n')
    log(f'riglog: logging {path} to {a.out} ({p.how})')
    end = time.time() + 60 * a.minutes if a.minutes else None
    buf = b''
    lines = 0
    asked = None
    try:
        while True:
            chunk = p.read()
            if chunk:
                buf += chunk
                while b'\n' in buf:
                    raw, buf = buf.split(b'\n', 1)
                    line = raw.rstrip(b'\r').decode('ascii', 'replace')
                    if not line:
                        continue
                    stamp = utc()
                    out.write(f'{stamp} {line}\n')
                    lines += 1
                    if not a.quiet:
                        print(f'{stamp} {line}')
                    if line.startswith('RR ') and is_miss(line):
                        print(f'MISS {stamp} {line}', flush=True)
                    if asked and (line.startswith('RL end') if asked == 'D' else line.startswith('RR ') and
                                  ' q=' in line):
                        return lines
            if end and time.time() > end and not asked:
                if a.final or a.dump:
                    asked = 'D' if a.dump else 'S'
                    p.write(asked.encode())
                    out.write(f'{utc()} # riglog: asked for {"a line and the dump" if a.dump else "a final line"}\n')
                    end = time.time() + 5
                else:
                    return lines
            elif end and asked and time.time() > end:
                out.write(f'{utc()} # riglog: no reply to the request in 5 s\n')
                return lines
    except KeyboardInterrupt:
        if a.final or a.dump:
            p.write(b'D' if a.dump else b'S')
            out.write(f'{utc()} # riglog: Ctrl-C; asked for a last line\n')
            t = time.time() + 5
            while time.time() < t:
                chunk = p.read()
                buf += chunk
                while b'\n' in buf:
                    raw, buf = buf.split(b'\n', 1)
                    line = raw.rstrip(b'\r').decode('ascii', 'replace')
                    out.write(f'{utc()} {line}\n')
        return lines
    finally:
        out.write(f'{utc()} # riglog: closed\n')
        out.close()
        p.close()


def selftest():
    """riglog against a pty, a fake rig on its other side: the banner, status lines (one with a miss), a request
    for a final line and one for the dump. Run it under each Python here: one with pyserial, one without."""
    import pty, tempfile, threading
    master, slave = pty.openpty()
    name = os.ttyname(slave)
    banner = 'RR normal start v1.0'
    lines = ['RR normal n=464 r=14966784 sb=00 sc=00 j9=FF l=0 t=0 q=T b=0 c=0 B=0 C=0 d=0 f=-',
             'RR normal n=928 r=29933568 sb=00 sc=20 j9=DF l=0 t=861 q=T b=0 c=1 B=0 C=0,0,0,0,0,1,0,0 d=1 '
             'f=C3,10,00,E3']
    final = 'RR normal n=929 r=29965824 sb=00 sc=20 j9=DF l=0 t=1104 q=D b=0 c=1 B=0 C=0,0,0,0,0,1,0,0 d=0 f=-'
    got_request = []

    def rig():
        time.sleep(0.3)
        os.write(master, (banner + '\r\n').encode())
        for ln in lines:
            time.sleep(0.2)
            os.write(master, ln[:20].encode())          # split across reads, as USB packets can be
            time.sleep(0.05)
            os.write(master, (ln[20:] + '\r\n').encode())
        while True:
            r, _, _ = select.select([master], [], [], 5)
            if not r:
                return
            b = os.read(master, 16)
            got_request.append(b)
            if b'D' in b:
                os.write(master, (final + '\r\nRL C3,10,00,E3\r\nRL end\r\n').encode())
                return

    th = threading.Thread(target=rig, daemon=True)
    th.start()
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'riglog.log')
        a = argparse.Namespace(port=name, baud=BAUD, out=out, minutes=1.5 / 60, final=False, dump=True, quiet=True)
        run(a, log=lambda *x: None)
        text = open(out).read()
    os.close(master)
    body = [x.split(' ', 1)[1] for x in text.splitlines() if not x.split(' ', 1)[1].startswith('#')]
    stamps = [x.split(' ', 1)[0] for x in text.splitlines()]
    ok = body == [banner] + lines + [final, 'RL C3,10,00,E3', 'RL end'] and got_request == [b'D'] and \
        all(len(st) == 24 and st.endswith('Z') for st in stamps)
    how = [x for x in text.splitlines() if '# riglog: /dev' in x]
    print(f'riglog self-test against a pty ({how[0].split(", ", 2)[2] if how else "?"}): '
          f'{"pass" if ok else "FAIL"}: {len(body)} lines logged, each after its UTC time, the request '
          f'{got_request} sent and its reply logged')
    if not ok:
        print(text)
    return ok


def main():
    if '--selftest' in sys.argv:
        sys.exit(0 if selftest() else 1)
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True)
    ap.add_argument('--port')
    ap.add_argument('--baud', type=int, default=BAUD)
    ap.add_argument('--minutes', type=float, default=0)
    ap.add_argument('--final', action='store_true')
    ap.add_argument('--dump', action='store_true')
    ap.add_argument('--quiet', action='store_true')
    run(ap.parse_args())


if __name__ == '__main__':
    main()
