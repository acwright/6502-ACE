#!/usr/bin/env python3
"""watch.py: run one SCOPEROM leg unattended (SCOPEROM.md, *The watcher*).

    python3 watch.py LEG --freq 2 --parts "U7 Alliance 2303; U14 74HC00 54AG5VM G4; U1 W65C02S (first)"
            [--limit-min 60] [--refs-start 10] [--refs-end 10] [--ref-every-min 5] [--max-misses 20]
            [--host 192.168.0.168] [--sim] [--quiet] [--out DIR]

Start it before the owner powers on. It sets up the Rigol (every setting written and recorded), waits for the ROM's
heartbeat on PA0 (CH4), takes the first references, then watches for misses. The first miss or a lost heartbeat
starts the voice alert (alert.sh), which repeats until the leg is acknowledged: the agent creates the file ACK in the
leg's folder. The time limit ends every leg, with misses or without (owner, 2026-11-27), and so does the last of
--max-misses: each sounds the alert even if an earlier one was silenced, and the watcher stops capturing misses but
keeps checking the heartbeat until ACK. On ACK it stops the alert, takes the last references, writes summary.md and
exits.

Every capture saves the four raw traces (the scope's bytes and preamble, base64, exact), two screenshots (the whole
window, and the scope's zoom on the page-byte read) and an SVG plot drawn from the raw data.

The probes (one setup for every leg): CH1 PHI2 at U1 pin 37, CH2 D5 at U1 pin 28, CH3 D5 at U7 pin 17, CH4 PA0 at
J10 pin 4. --sim replaces the scope with a simulated one (synthetic traces) to test everything but the link; --quiet
prints alerts instead of speaking them.
"""
import argparse, base64, csv, json, math, os, random, signal, socket, subprocess, sys, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scope"))

# ---- The ROM's pulses, from PROOF.md (cycles; the same at both clocks) ------------------------------------------------
PULSE = {"ref": 15, "other": 51, "probe": 99, "nmi": 207}
BOUND = [(33, "ref"), (75, "other"), (153, "probe")]      # halfway between neighbours; longer = nmi
FALL_AFTER_READ = 12                                       # PA0's write, in cycles after the page byte's read
LOOP = 16                                                  # cycles from one page-byte read to the next, no miss
ROM_SHA = None

# ---- Scope settings ---------------------------------------------------------------------------------------------------
MDEP = 30000            # points per channel: 120 us at 250 MS/s, four channels
TSCALE = 10e-6          # 10 us/div, 12 divisions
TOFFS = -30e-6          # the window runs from 90 us before the trigger to 30 us after it
CHANNELS = {1: ("PHI2 at U1 pin 37", 1.0, -2.5), 2: ("D5 at U1 pin 28", 1.0, -2.5),
            3: ("D5 at U7 pin 17", 1.0, -2.5), 4: ("PA0 at J10 pin 4", 2.0, -2.5)}


def now():
    return datetime.now(timezone.utc)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%dT%H:%M:%SZ")


# ==== The scope: the real one over SCPI, and a simulated one ===========================================================
class Real:
    def __init__(self, host):
        from rigol import Scope
        self.s = Scope(host=host, timeout=10)

    def w(self, cmd):
        self.s.w(cmd)

    def q(self, cmd):
        return self.s.q(cmd)

    def raw_bytes(self, ch):
        """The channel's whole memory as the scope's own bytes, with its preamble."""
        s = self.s
        s.w(f":WAV:SOUR CHAN{ch}"); s.w(":WAV:MODE RAW"); s.w(":WAV:FORM BYTE")
        pre = [float(x) for x in s.q(":WAV:PRE?").split(",")]
        pts = int(pre[2])
        s.w(":WAV:STAR 1"); s.w(f":WAV:STOP {pts}")
        s.w(":WAV:DATA?")
        h = b""
        while len(h) < 11:
            h += s.s.recv(11 - len(h))
        n = int(h[2:11]); b = b""
        while len(b) < n + 1:
            b += s.s.recv(65536)
        return b[:n], pre

    def png(self, path):
        s = self.s
        s.w(":DISP:DATA? ON,OFF,PNG")
        h = b""
        while len(h) < 2:
            h += s.s.recv(2 - len(h))
        nd = int(h[1:2])
        while len(h) < 2 + nd:
            h += s.s.recv(2 + nd - len(h))
        n = int(h[2:2 + nd]); b = b""
        while len(b) < n:
            b += s.s.recv(65536)
        open(path, "wb").write(b[:n])


class Sim:
    """A stand-in for the Rigol: answers the commands watch.py sends with synthetic traces. A miss comes every
    `miss_every` seconds in miss mode (none if 0); the heartbeat stops after `die_after` seconds (never if 0)."""

    def __init__(self, freq, miss_every=20, die_after=0):
        self.freq, self.miss_every, self.die_after = freq, miss_every, die_after
        self.t0 = time.time(); self.state = "STOP"; self.armed_at = None; self.cfg = {}
        self.last = None; self.rng = random.Random(1)

    def w(self, cmd):
        head, _, val = cmd.partition(" ")
        if head in (":SING", ":SINGLE"):
            self.state = "WAIT"; self.armed_at = time.time()
        elif head == ":STOP":
            self.state = "STOP" if self.state != "WAIT" else "STOP"
        elif val:
            self.cfg[head.upper()] = val

    def mode(self):
        return "miss" if self.cfg.get(":TRIG:PULS:WHEN", "").upper().startswith("NG") else "ref"

    def q(self, cmd):
        if cmd == "*IDN?":
            return "SIMULATED,DS1104Z,SIM,0"
        if cmd == ":TRIG:STAT?":
            if self.state == "WAIT":
                alive = not self.die_after or time.time() - self.t0 < self.die_after
                waited = time.time() - self.armed_at
                if self.mode() == "ref" and alive and waited > 0.15:
                    self.fire("ref")
                elif self.mode() == "miss" and self.miss_every and waited > self.miss_every:
                    self.fire(self.rng.choice(["probe", "probe", "other"]))
            return self.state
        if cmd.endswith("?"):
            return self.cfg.get(cmd[:-1].upper(), "0")
        return ""

    def fire(self, kind):
        self.state = "STOP"; self.last = kind

    def raw_bytes(self, ch):
        """Synthetic: PHI2 square wave; PA0's pulse of this event's length ending at the trigger; D5 low with a bump
        after the page-byte read's PHI2 fall on a probed-bit miss."""
        n = MDEP; dt = 12 * TSCALE / n; t0 = TOFFS - 6 * TSCALE
        period = 1e-6 / self.freq
        width = PULSE[self.last] * period
        fall = -width                                     # the pulse ends at the trigger
        pre = [0, 0, n, 1, dt, t0, 0, 0.04, 0, 128]      # yinc 40 mV, yref 128
        tr = fall - 100e-9 - FALL_AFTER_READ * period     # the page byte's PHI2 fall; PA0 lags its write's by 100 ns
        out = bytearray()
        for i in range(n):
            t = t0 + i * dt
            ph = ((t - tr) / period) % 1.0
            if ch == 1:
                v = 0.05 if ph < 0.5 else 5.1               # PHI2 falls at tr + k*period
            elif ch == 4:
                v = 0.3 if fall <= t < 0 else 5.0
            else:
                v = 0.2
                if self.last == "probe" and 0 <= t - tr < 60e-9:
                    v = 0.2 + 3.5 * math.sin(math.pi * (t - tr) / 60e-9)
            out.append(max(0, min(255, int(round(v / 0.04 + 128)))))
        return bytes(out), pre

    def png(self, path):
        # A 1x1 PNG: the real scope sends its screen.
        open(path, "wb").write(base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="))


# ==== The watcher =======================================================================================================
class Watcher:
    def __init__(self, a):
        self.a = a
        self.freq = a.freq
        self.period = 1e-6 / a.freq
        day = now().strftime("%Y-%m-%d")
        self.dir = a.out or os.path.join(HERE, "..", "..", "logs", f"{day}-scoperom", a.leg)
        self.dir = os.path.abspath(self.dir)
        self.caps = os.path.join(self.dir, "captures")
        os.makedirs(self.caps, exist_ok=True)
        self.ack = os.path.join(self.dir, "ACK")
        if os.path.exists(self.ack):
            os.remove(self.ack)
        self.logf = open(os.path.join(self.dir, "watch.log"), "a")
        self.events = open(os.path.join(self.dir, "events.csv"), "a", newline="")
        self.ev = csv.writer(self.events)
        if self.events.tell() == 0:
            self.ev.writerow(["n", "utc", "mode", "class", "pulse_us", "pulse_cycles", "read_t_us", "phi2_high_v",
                              "d5_cpu_before_v", "d5_cpu_peak_v", "d5_ram_before_v", "d5_ram_peak_v", "file"])
        self.n = 0; self.alert = None; self.alerts = []; self.misses = []; self.refs = []
        self.scope = Sim(a.freq, a.sim_miss_every, a.sim_die_after) if a.sim else Real(a.host)
        self.settings = {}

    # ---- logging and alerts ----
    def log(self, msg):
        line = f"{stamp()}  {msg}"
        print(line, flush=True)
        self.logf.write(line + "\n"); self.logf.flush()

    def raise_alert(self, why, msg, force=False):
        """Start the voice alert. A miss alert starts it only once per leg, so a silenced alert stays silent while the
        watcher keeps capturing; force (the leg's end: the time limit or the last miss) starts it again if it isn't
        sounding."""
        self.alerts.append({"utc": stamp(), "why": why, "message": msg})
        self.log(f"ALERT ({why}): {msg}")
        if self.alert is None or (force and self.alert.poll() is not None):
            cmd = ["/bin/zsh", os.path.join(HERE, "alert.sh"), msg, self.ack] + (["quiet"] if self.a.quiet else [])
            try:
                self.alert = subprocess.Popen(cmd)
            except Exception as e:                       # never let the alert's own failure end the watch
                self.log(f"alert.sh failed to start ({e}); speaking once instead")
                if not self.a.quiet:
                    subprocess.Popen(["say", msg])

    def stop_alert(self):
        if self.alert is not None:
            try:
                self.alert.terminate()
            except Exception:
                pass
            subprocess.run(["pkill", "-x", "say"], capture_output=True)

    # ---- the scope ----
    def setup(self):
        s = self.scope
        idn = s.q("*IDN?")
        s.w(":STOP")
        for ch, (_, scale, offs) in CHANNELS.items():
            s.w(f":CHAN{ch}:DISP ON"); s.w(f":CHAN{ch}:PROB 10"); s.w(f":CHAN{ch}:COUP DC"); s.w(f":CHAN{ch}:BWL OFF")
            s.w(f":CHAN{ch}:SCAL {scale}"); s.w(f":CHAN{ch}:OFFS {offs}")
        s.w(":ACQ:TYPE NORM")
        s.w(":TIM:MODE MAIN"); s.w(":TIM:DEL:ENAB OFF")
        s.w(f":TIM:MAIN:SCAL {TSCALE}"); s.w(f":TIM:MAIN:OFFS {TOFFS}")
        s.w(":TRIG:MODE PULS"); s.w(":TRIG:PULS:SOUR CHAN4"); s.w(":TRIG:PULS:LEV 2.5")
        s.w(":TRIG:COUP DC")
        # Memory depth takes only while the scope runs, and a stopped scope reads back the last run's: set and read it
        # running, then stop.
        s.w(":TRIG:SWE AUTO"); s.w(":RUN"); time.sleep(0.5); s.w(f":ACQ:MDEP {MDEP}"); time.sleep(0.5)
        running = {q: s.q(q) for q in (":ACQ:MDEP?", ":ACQ:SRAT?")}
        s.w(":TRIG:SWE SING")
        self.mode("ref")
        qs = [":TIM:MAIN:SCAL?", ":TIM:MAIN:OFFS?", ":TRIG:MODE?", ":TRIG:PULS:SOUR?",
              ":TRIG:PULS:LEV?", ":TRIG:PULS:WHEN?", ":TRIG:PULS:WIDT?"]
        qs += [f":CHAN{c}:{k}?" for c in CHANNELS for k in ("SCAL", "OFFS", "PROB", "COUP", "BWL")]
        self.settings = {"idn": idn, "read_back": {**{q: s.q(q) for q in qs}, **running},
                         "probes": {f"CH{c}": v[0] for c, v in CHANNELS.items()},
                         "grounds": "CH1, CH2 at U1 pin 21; CH3 at U7 pin 14; CH4 at J10 pin 2"}
        json.dump(self.settings, open(os.path.join(self.dir, "settings.json"), "w"), indent=1)
        self.log(f"scope: {idn}; sample rate {self.settings['read_back'][':ACQ:SRAT?']}")

    def mode(self, m):
        """Miss mode: low pulses longer than the reference's; reference mode: shorter. Both on CH4."""
        s = self.scope
        s.w(":STOP")
        width = BOUND[0][0] * self.period                  # 33 cycles: 16.5 us at 2 MHz
        s.w(f":TRIG:PULS:WHEN {'NGR' if m == 'miss' else 'NLES'}")
        s.w(f":TRIG:PULS:WIDT {width:.9g}")
        self.cur = m

    def arm(self):
        """Arm one single capture. Right after :SING the scope can still report the last STOP (found on L1's first
        start, 2026-11-27), so give it time to take the command before anything reads the status."""
        self.scope.w(":STOP"); self.scope.w(":SING")
        time.sleep(0.0 if isinstance(self.scope, Sim) else 0.4)

    def wait(self, seconds):
        """Poll until the armed single capture triggers (True) or `seconds` pass (False)."""
        t0 = time.time()
        while time.time() - t0 < seconds:
            if self.scope.q(":TRIG:STAT?") == "STOP":
                return True
            time.sleep(0.1)
        return False

    # ---- one capture ----
    def capture(self, kind):
        """Read the stopped capture: save raw, screenshots and plot; return its record."""
        s = self.scope
        self.n += 1
        chans = {}
        for ch in CHANNELS:
            b, pre = s.raw_bytes(ch)
            chans[ch] = (b, pre)
        if any(len(b) < 1000 for b, _ in chans.values()):
            self.log(f"capture {self.n}: empty ({[len(b) for b, _ in chans.values()]} points): skipped")
            return None
        tv = {ch: volts(b, pre) for ch, (b, pre) in chans.items()}
        rec = analyse(tv, self.period)
        cls = rec["class"]
        base = os.path.join(self.caps, f"{self.n:03d}-{kind}-{cls}")
        s.png(base + ".png")                                            # the whole window
        if rec["read_t"] is not None:                                   # the scope's zoom on the page-byte read
            zoom(s, rec["read_t"])
            s.png(base + "-zoom.png")
            s.w(":TIM:DEL:ENAB OFF")
        rec.update({"n": self.n, "utc": stamp(), "mode": kind, "leg": self.a.leg, "freq_mhz": self.freq})
        json.dump({**rec, "channels": {f"CH{ch}": {"preamble": pre, "bytes_b64": base64.b64encode(b).decode()}
                                       for ch, (b, pre) in chans.items()}},
                  open(base + ".json", "w"))
        open(base + ".svg", "w").write(svg(tv, rec, self.period, f"{self.a.leg} #{self.n} {kind} {cls} {rec['utc']}"))
        f = lambda x, k=1e6: "" if x is None else f"{x * k:.3f}"
        g = lambda x: "" if x is None else f"{x:.3f}"
        self.ev.writerow([self.n, rec["utc"], kind, cls, f(rec["pulse"]), g(rec["pulse_cycles"]), f(rec["read_t"]),
                          g(rec["phi2_high"]), g(rec["cpu"]["before"]), g(rec["cpu"]["peak"]),
                          g(rec["ram"]["before"]), g(rec["ram"]["peak"]), os.path.basename(base)])
        self.events.flush()
        self.log(f"capture {self.n}: {kind} mode, class {cls}, pulse {f(rec['pulse'])} us "
                 f"({g(rec['pulse_cycles'])} cycles), PHI2 high {g(rec['phi2_high'])} V")
        return rec

    def take_refs(self, count, why):
        self.mode("ref")
        got = 0
        for _ in range(count * 3):
            self.arm()
            if self.wait(5):
                r = self.capture("ref")
                if r is None:
                    continue
                self.refs.append(r)
                got += 1
                if got >= count:
                    break
        self.log(f"{why}: {got} reference captures")
        return got

    # ---- the leg ----
    def dry(self):
        """Check the link with nothing to trigger on: set up, force one capture, save it, zoom at 10 us before the
        trigger, and leave the scope running."""
        self.log(f"dry run: {self.a.parts}")
        self.setup()
        self.arm(); time.sleep(0.5); self.scope.w(":TFOR")
        if not self.wait(5):
            self.log("dry run: the forced trigger didn't stop the scope")
            return 1
        rec = self.capture("dry")
        base = os.path.join(self.caps, f"{self.n:03d}-dry-zoomtest")
        s = self.scope
        zoom(s, -10e-6)
        s.png(base + "-zoom.png"); s.w(":TIM:DEL:ENAB OFF")
        size = os.path.getsize(os.path.join(self.caps, "%03d-dry-%s.json" % (self.n, rec["class"])))
        self.log(f"dry run: {len(self.settings['read_back'])} settings read back; the capture's JSON is {size} bytes")
        s.w(":TRIG:SWE AUTO"); s.w(":RUN")
        return 0

    def run(self):
        self.log(f"leg {self.a.leg}: {self.freq} MHz; parts: {self.a.parts}; ROM {ROM_SHA}")
        self.setup()
        # 1. The heartbeat.
        self.mode("ref")
        t0 = time.time(); beat = False
        self.log("waiting for the heartbeat (power on now)")
        while time.time() - t0 < self.a.heartbeat_min * 60 and not os.path.exists(self.ack):
            self.arm()
            if self.wait(5):
                r = self.capture("ref")
                if r is not None and r["class"] == "ref":
                    beat = True
                    break
                self.log("a trigger, but not a reference pulse: still waiting")
        if not beat:
            self.raise_alert("heartbeat", f"No heartbeat on leg {self.a.leg}.")
            return self.finish()
        self.log("heartbeat seen")
        # 2. The first references (the one that showed the heartbeat is the first).
        self.refs.append(r)
        self.take_refs(self.a.refs_start - 1, "start")
        # 3-5. Watch.
        self.mode("miss"); self.arm()
        armed_at = time.time(); next_beat = armed_at + self.a.ref_every_min * 60
        self.log(f"watching for misses: limit {self.a.limit_min} min, a heartbeat check every {self.a.ref_every_min} min")
        timed_out = False                                   # the leg's time is up: no more miss captures
        while not os.path.exists(self.ack):
            if time.time() >= next_beat:
                next_beat += self.a.ref_every_min * 60
                self.mode("ref"); self.arm()
                r = self.capture("ref") if self.wait(5) else None
                if r is not None and r["class"] == "ref":
                    self.refs.append(r)
                else:
                    self.raise_alert("stopped", f"The ROM stopped on leg {self.a.leg}.")
                self.mode("miss"); self.arm()
            if len(self.misses) < self.a.max_misses and not timed_out:
                if self.wait(1):
                    r = self.capture("miss")
                    if r is None:
                        self.arm()
                        continue
                    self.misses.append(r)
                    if r["class"] in ("probe", "other"):
                        self.raise_alert("miss", f"A miss on leg {self.a.leg}.")
                    elif r["class"] == "nmi":
                        self.raise_alert("nmi", f"An N M I on leg {self.a.leg}.")
                    if len(self.misses) < self.a.max_misses:
                        self.arm()
                    else:
                        self.log(f"{self.a.max_misses} misses captured: no more until acknowledged")
                        self.raise_alert("max", f"{self.a.max_misses} misses on leg {self.a.leg}. The leg can end.",
                                         force=True)
            else:
                time.sleep(1)
            if not timed_out and time.time() - armed_at >= self.a.limit_min * 60:
                timed_out = True
                n = len([m for m in self.misses if m["class"] in ("probe", "other", "nmi")])
                lim = f"{self.a.limit_min:g} minutes"
                msg = (f"No miss on leg {self.a.leg} in {lim}." if n == 0 else
                       f"Leg {self.a.leg} has run {lim}, with {n} miss{'es' if n != 1 else ''}. The leg can end.")
                if len(self.misses) < self.a.max_misses:
                    self.log("the time limit: no more miss captures until acknowledged")
                    self.raise_alert("limit", msg, force=True)
        self.log("acknowledged")
        return self.finish()

    def finish(self):
        self.stop_alert()
        if os.path.exists(self.ack) or not self.alerts or self.alerts[0]["why"] != "heartbeat":
            try:
                self.take_refs(self.a.refs_end, "end")
            except Exception as e:
                self.log(f"end references failed: {e}")
        self.scope.w(":STOP")
        write_summary(self)
        self.log("summary written; done")
        return 0


def zoom(s, centre):
    """The scope's zoom (delayed timebase) at 20 ns/div on `centre` seconds from the trigger. It takes a moment to
    come up: a scale sent at once is ignored (found on the dry run, 2026-11-27)."""
    s.w(":TIM:DEL:ENAB ON"); time.sleep(1.0)
    s.w(":TIM:DEL:SCAL 2e-08"); time.sleep(0.5)
    s.w(f":TIM:DEL:OFFS {centre:.9g}"); time.sleep(2.0)     # and lets the scope's "Can Operate Now!" note clear


# ==== Analysis ==========================================================================================================
def volts(b, pre):
    """(t, v) from the scope's bytes and preamble: t in seconds from the trigger."""
    n, xinc, xorg, xref, yinc, yorg, yref = int(pre[2]), pre[4], pre[5], pre[6], pre[7], pre[8], pre[9]
    t = [(i - xref) * xinc + xorg for i in range(len(b))]
    v = [(x - yorg - yref) * yinc for x in b]
    return t, v


def crossings(t, v, level, rising):
    out = []
    for i in range(1, len(v)):
        a, b = v[i - 1], v[i]
        if (rising and a < level <= b) or (not rising and a > level >= b):
            out.append(t[i - 1] + (level - a) / (b - a) * (t[i] - t[i - 1]))
    return out


def classify(cycles):
    if cycles is None:
        return "long"
    for bound, name in BOUND:
        if cycles < bound:
            return name
    return "nmi"


def window(t, v, a, b):
    return [x for tt, x in zip(t, v) if a <= tt <= b]


def bit_at(tv_t, tv_v, tr, period):
    """D5 around a page-byte read whose PHI2 fall is tr: the driven level 30-10 ns before it, the highest level in
    the 40 ns after it, and when it crosses 1.4 V and 2.5 V rising in that time (seconds after tr)."""
    before = window(tv_t, tv_v, tr - 30e-9, tr - 10e-9)
    after = window(tv_t, tv_v, tr, tr + 40e-9)
    seg_t = [x for x in tv_t if tr - 10e-9 <= x <= tr + 40e-9]
    seg_v = window(tv_t, tv_v, tr - 10e-9, tr + 40e-9)
    c14 = [x - tr for x in crossings(seg_t, seg_v, 1.4, True)]
    c25 = [x - tr for x in crossings(seg_t, seg_v, 2.5, True)]
    return {"before": sum(before) / len(before) if before else None, "peak": max(after) if after else None,
            "cross_1v4": c14[0] if c14 else None, "cross_2v5": c25[0] if c25 else None}


def analyse(tv, period):
    t4, v4 = tv[4]
    falls, rises = crossings(t4, v4, 2.5, False), crossings(t4, v4, 2.5, True)
    # The pulse that triggered: the one whose interval holds the trigger point, or ends nearest it.
    pulses = []
    for f in falls:
        r = next((x for x in rises if x > f), None)
        pulses.append((f, r))
    if v4[0] < 2.5:                                     # low from the window's start: its fall is out of view
        pulses.insert(0, (None, rises[0] if rises else None))
    def dist(p):
        f, r = p
        lo = f if f is not None else t4[0]
        hi = r if r is not None else t4[-1]
        return 0 if lo <= 0 <= hi else min(abs(lo), abs(hi))
    pulse = min(pulses, key=dist) if pulses else (None, None)
    f, r = pulse
    width = (r - f) if (f is not None and r is not None) else None
    cycles = width / period if width is not None else None
    cls = classify(cycles) if pulses else "none"
    t1, v1 = tv[1]
    p2falls = crossings(t1, v1, 2.5, False)
    highs = [x for x in v1 if x > 3.0]
    rec = {"class": cls, "pulse": width, "pulse_cycles": cycles, "pa0_fall": f, "pa0_rise": r,
           "phi2_high": sum(highs) / len(highs) if highs else None, "read_t": None, "read_index": None,
           "cpu": {"before": None, "peak": None}, "ram": {"before": None, "peak": None}, "earlier": []}
    if f is not None and p2falls:
        # The write cycle's PHI2 fall is the last one before PA0 falls; the page-byte read's is 12 before that.
        k = max((i for i, x in enumerate(p2falls) if x < f), default=None)
        if k is not None and k - FALL_AFTER_READ >= 0:
            j = k - FALL_AFTER_READ
            tr = p2falls[j]
            rec.update({"read_t": tr, "read_index": j, "write_phi2_fall": p2falls[k], "pa0_delay": f - p2falls[k]})
            rec["cpu"] = bit_at(*tv[2], tr, period)
            rec["ram"] = bit_at(*tv[3], tr, period)
            # The same instruction's earlier reads of the same page byte in this window: 16 cycles apart.
            for m in range(1, 6):
                jj = j - m * LOOP
                if jj < 0:
                    break
                te = p2falls[jj]
                rec["earlier"].append({"back": m, "t": te, "cpu": bit_at(*tv[2], te, period), "ram": bit_at(*tv[3], te, period)})
    return rec


# ==== The plot (SVG, drawn from the raw data) ===========================================================================
COL = {1: "#7a7a7a", 2: "#1f6feb", 3: "#d97706", 4: "#16a34a"}


def svg(tv, rec, period, title):
    W, H = 1000, 640
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="20" y="22" font-size="14" font-weight="600">{title}</text>']
    # Panel 1: the whole window, the four channels stacked.
    t0, t1 = tv[1][0][0], tv[1][0][-1]
    x = lambda t: 70 + (t - t0) / (t1 - t0) * (W - 90)
    lanes = {1: 60, 2: 130, 3: 200, 4: 270}
    names = {c: CHANNELS[c][0] for c in CHANNELS}
    for c, top in lanes.items():
        t, v = tv[c]
        pts = minmax(t, v, x, lambda vv, top=top: top + 55 - max(-1, min(6, vv)) / 6 * 50, W)
        parts.append(f'<polyline fill="none" stroke="{COL[c]}" stroke-width="1" points="{pts}"/>')
        parts.append(f'<text x="70" y="{top - 2}" fill="{COL[c]}">{names[c]}</text>')
    if rec["read_t"] is not None:
        xr = x(rec["read_t"])
        parts.append(f'<line x1="{xr:.1f}" x2="{xr:.1f}" y1="50" y2="330" stroke="#dc2626" stroke-dasharray="3 3"/>')
        parts.append(f'<text x="{xr + 4:.1f}" y="345" fill="#dc2626">the page-byte read</text>')
    parts.append(f'<text x="70" y="345" fill="#555">{(t0 * 1e6):.1f} us</text><text x="{W - 20}" y="345" text-anchor="end" fill="#555">{(t1 * 1e6):.1f} us from the trigger</text>')
    # Panel 2: 60 ns before to 100 ns after the page-byte read's PHI2 fall, the earlier reads in pale lines.
    if rec["read_t"] is not None:
        tr = rec["read_t"]; a, b = -60e-9, 100e-9
        X = lambda dt: 70 + (dt - a) / (b - a) * (W - 90)
        Y = lambda vv: 610 - (max(-1, min(6.5, vv)) + 1) / 7.5 * 230
        for lv, lab in ((1.4, "1.4 V"), (2.5, "2.5 V")):
            parts.append(f'<line x1="70" x2="{W - 20}" y1="{Y(lv):.1f}" y2="{Y(lv):.1f}" stroke="#bbb" stroke-dasharray="4 4"/>'
                         f'<text x="{W - 20}" y="{Y(lv) - 3:.1f}" text-anchor="end" fill="#999">{lab}</text>')
        parts.append(f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="380" y2="610" stroke="#dc2626" stroke-dasharray="3 3"/>')
        for e in rec["earlier"]:
            for c in (2, 3):
                parts.append(seg(tv[c], e["t"], a, b, X, Y, COL[c], 0.25))
        for c in (1, 2, 3):
            parts.append(seg(tv[c], tr, a, b, X, Y, COL[c], 1.0))
        parts.append('<text x="70" y="372">Around the page-byte read: PHI2 (grey), D5 at U1 (blue), D5 at U7 (orange); '
                     'earlier reads of the same byte, pale</text>')
        parts.append(f'<text x="70" y="630" fill="#555">-60 ns</text><text x="{X(0):.1f}" y="630" text-anchor="middle" '
                     f'fill="#dc2626">PHI2 falls</text><text x="{W - 20}" y="630" text-anchor="end" fill="#555">+100 ns</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def minmax(t, v, x, y, width):
    cols = {}
    for tt, vv in zip(t, v):
        c = int(x(tt))
        lo, hi = cols.get(c, (vv, vv))
        cols[c] = (min(lo, vv), max(hi, vv))
    pts = []
    for c in sorted(cols):
        lo, hi = cols[c]
        pts.append(f"{c},{y(lo):.1f}"); pts.append(f"{c},{y(hi):.1f}")
    return " ".join(pts)


def seg(tv, tr, a, b, X, Y, col, op):
    t, v = tv
    pts = " ".join(f"{X(tt - tr):.1f},{Y(vv):.1f}" for tt, vv in zip(t, v) if a <= tt - tr <= b)
    return f'<polyline fill="none" stroke="{col}" stroke-opacity="{op}" stroke-width="1.5" points="{pts}"/>'


# ==== The summary =======================================================================================================
def write_summary(w):
    def stat(xs):
        xs = [x for x in xs if x is not None]
        if not xs:
            return "—"
        m = sum(xs) / len(xs); sd = (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5
        return f"{m:.3f} V (SD {sd:.3f}, n {len(xs)})"
    cls = {}
    for r in w.misses:
        cls[r["class"]] = cls.get(r["class"], 0) + 1
    lines = [f"# SCOPEROM leg {w.a.leg}: summary", "",
             f"Written by `watch.py` at {stamp()}. {w.freq} MHz. ROM `scoperom.bin` SHA-256 `{ROM_SHA}`.", "",
             "## The bench", "",
             f"- **Parts:** {w.a.parts}",
             "- **VCC at TP1–TP2:** after power-on ___ V; at the evaluation ___ V (the owner's meter)",
             "- **J9 at the evaluation (DMM, high or low):** PB0 ___ PB1 ___ PB2 ___ PB3 ___ PB4 ___ PB5 ___ PB6 ___ PB7 ___",
             f"- **Scope:** {w.settings.get('idn', '?')}; settings in `settings.json`", "",
             "## What the watcher saw", "",
             f"- **Misses captured:** {len(w.misses)} ({', '.join(f'{k} {v}' for k, v in sorted(cls.items())) or 'none'})",
             f"- **Reference captures:** {len(w.refs)}",
             f"- **Alerts:** {'; '.join(a['utc'] + ' ' + a['message'] for a in w.alerts) or 'none'}", "",
             "## D5 around the page-byte read's PHI2 fall", "",
             "| Captures | at U1: driven level | at U1: highest in the 40 ns after | at U7: driven level | at U7: highest |",
             "|---|---|---|---|---|"]
    probe = [r for r in w.misses if r["class"] == "probe"]
    earlier = [e for r in probe for e in r["earlier"]]
    for name, rs in (("Reference reads ($C0)", w.refs), ("Probed-bit misses (D5)", probe)):
        lines.append(f"| {name} | {stat([r['cpu']['before'] for r in rs])} | {stat([r['cpu']['peak'] for r in rs])} | "
                     f"{stat([r['ram']['before'] for r in rs])} | {stat([r['ram']['peak'] for r in rs])} |")
    lines.append(f"| Earlier good reads in the misses' windows | {stat([e['cpu']['before'] for e in earlier])} | "
                 f"{stat([e['cpu']['peak'] for e in earlier])} | {stat([e['ram']['before'] for e in earlier])} | "
                 f"{stat([e['ram']['peak'] for e in earlier])} |")
    lines += ["", "Every capture's files are in `captures/`, and `events.csv` lists them. The readings (SCOPEROM.md, "
              "*The readings*) are made at the evaluation, from the captures, not here.", ""]
    open(os.path.join(w.dir, "summary.md"), "w").write("\n".join(lines))


def main():
    global ROM_SHA
    p = argparse.ArgumentParser()
    p.add_argument("leg"); p.add_argument("--freq", type=int, choices=(1, 2), required=True)
    p.add_argument("--parts", required=True)
    p.add_argument("--limit-min", type=float, default=60); p.add_argument("--refs-start", type=int, default=10)
    p.add_argument("--refs-end", type=int, default=10); p.add_argument("--ref-every-min", type=float, default=5)
    p.add_argument("--max-misses", type=int, default=20); p.add_argument("--heartbeat-min", type=float, default=5)
    p.add_argument("--host", default="192.168.0.168"); p.add_argument("--out")
    p.add_argument("--sim", action="store_true"); p.add_argument("--sim-miss-every", type=float, default=20)
    p.add_argument("--sim-die-after", type=float, default=0)
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--dry", action="store_true", help="check the scope link only: one forced capture, then exit")
    a = p.parse_args()
    import hashlib
    ROM_SHA = hashlib.sha256(open(os.path.join(HERE, "scoperom.bin"), "rb").read()).hexdigest()
    w = Watcher(a)
    def bye(*_):
        w.log("interrupted"); w.stop_alert(); sys.exit(1)
    signal.signal(signal.SIGTERM, bye)
    try:
        return w.dry() if a.dry else w.run()
    except Exception as e:                               # never stop silently: say so, and wait for the owner
        import traceback
        w.log(f"the watcher failed: {e!r}\n{traceback.format_exc()}")
        what = "lost the scope" if isinstance(e, (OSError, socket.error)) else "failed"
        w.raise_alert("watcher", f"The watcher {what} on leg {a.leg}.")
        while not os.path.exists(w.ack):
            time.sleep(2)
        w.stop_alert()
        try:
            write_summary(w)
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
