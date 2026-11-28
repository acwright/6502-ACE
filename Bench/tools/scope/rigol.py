"""Minimal SCPI client for the Rigol DS1000Z over raw TCP (port 5555)."""
import socket, time

class Scope:
    def __init__(self, host="192.168.0.168", port=5555, timeout=5):
        self.s = socket.create_connection((host, port), timeout=timeout)
    def w(self, cmd):
        self.s.sendall((cmd + "\n").encode()); time.sleep(0.05)
    def q(self, cmd):
        self.w(cmd)
        data = b""
        while not data.endswith(b"\n"):
            data += self.s.recv(4096)
        return data.decode().strip()
    def qf(self, cmd):
        v = float(self.q(cmd))
        return None if abs(v) > 9e37 else v
    def wave(self, src):
        """Screen waveform of src as volts, plus the time step."""
        self.w(f":WAV:SOUR {src}"); self.w(":WAV:MODE NORM"); self.w(":WAV:FORM BYTE")
        pre = [float(x) for x in self.q(":WAV:PRE?").split(",")]
        xinc, yinc, yorig, yref = pre[4], pre[7], pre[8], pre[9]
        self.w(":WAV:DATA?")
        hdr = b""
        while len(hdr) < 11:
            hdr += self.s.recv(11 - len(hdr))
        n = int(hdr[2:11]); buf = b""
        while len(buf) < n + 1:
            buf += self.s.recv(65536)
        raw = buf[:n]
        return [(b - yorig - yref) * yinc for b in raw], xinc
