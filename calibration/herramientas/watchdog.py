"""Watches the printer while calibration runs: microphone, board state and firmware log.

soft trip: no new tests are started (the move in progress finishes) and the limits are restored.
hard trip: emergency stop right away (M112), then restart the board so config.g applies.
A print job is never touched.
"""
import collections, json, math, os, re, subprocess, threading, time, urllib.request
import numpy as np

# set HACEDOR_URL, HACEDOR_SSH (user@host), HACEDOR_SSH_KEY and HACEDOR_MIC (ffmpeg dshow device name) for your setup
PRINTER = os.environ.get("HACEDOR_URL", "http://hacedor.local")
MIC = os.environ.get("HACEDOR_MIC", "Microphone (Logitech USB Headset)")
RATE = 48000
BLOCK = RATE // 10
KEY = os.environ.get("HACEDOR_SSH_KEY")
SSH = ["ssh"] + (["-i", os.path.expanduser(KEY)] if KEY else []) + [
    "-o", "BatchMode=yes", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3",
    os.environ.get("HACEDOR_SSH", "hacedor@hacedor.local")]
LOUD_DB = -26.0                  # about 10 dB above the loudest thing measured so far
LOUD_BLOCKS, LOUD_WINDOW = 15, 30   # 1.5 s of loud sound within 3 s: crash, grinding or stall
MCU_MAX = 65.0
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "watchdog.log")


def note(text):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + text
    print("WATCHDOG: " + text, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def model():
    with urllib.request.urlopen(PRINTER + "/machine/model", timeout=15) as r:
        return json.load(r)


def post(code, timeout=900):
    req = urllib.request.Request(PRINTER + "/machine/code", data=code.encode(), method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(errors="replace").strip()


def heating(h):
    """True when a heater is really being asked to heat. A selected tool reports "active" even at 0."""
    if h is None or h["state"] == "off":
        return False
    return {"active": h["active"] > 0, "standby": h["standby"] > 0}.get(h["state"], True)


def a_weight(f):
    f2 = np.maximum(f, 1.0) ** 2
    ra = (12194.0 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2))
                                     * (f2 + 12194.0 ** 2))
    return ra * 10 ** (2.0 / 20)


_F = np.fft.rfftfreq(BLOCK, 1.0 / RATE)
_W = a_weight(_F)
_W[_F < 50] = 0


def block_level(x):
    spec = np.fft.rfft(x - x.mean()) * _W
    return 20 * math.log10(max(math.sqrt(2 * float(np.sum(np.abs(spec) ** 2))) / len(x), 1e-9))


class Watchdog:
    def __init__(self):
        self.reason = None
        self.stopped_by_us = False
        self.running = False
        self.lock = threading.Lock()
        self.blocks = []             # 100 ms blocks of the microphone
        self.dropped = 0
        self.loud = collections.deque(maxlen=LOUD_WINDOW)
        self.loudest = -200.0
        self.open_flags = 0          # "motor phase may be disconnected" seen at speed
        self.heard = time.time()
        self.mic = self.log = None

    # ---- life cycle
    def start(self):
        self.running = True
        self.mic = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow", "-audio_buffer_size", "50",
             "-i", "audio=" + MIC, "-ac", "1", "-ar", str(RATE), "-flush_packets", "1", "-f", "s16le", "-"],
            stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        self.log = subprocess.Popen(SSH + ["sudo -n journalctl -f -n 0 -o cat -u duetcontrolserver"],
                                    stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        self.heard = time.time()
        for target in (self._listen, self._board, self._journal):
            threading.Thread(target=target, daemon=True).start()
        time.sleep(1.5)
        if not self.blocks:
            self.stop()
            raise RuntimeError("the microphone did not open")
        if self.log.poll() is not None:
            self.stop()
            raise RuntimeError("cannot follow the printer log")

    def stop(self):
        self.running = False
        for p in (self.mic, self.log):
            if p and p.poll() is None:
                p.kill()

    def trip(self, reason, hard=False):
        with self.lock:
            if self.reason:
                return
            self.reason = reason
        note(("EMERGENCY STOP: " if hard else "stopping: ") + reason)
        if hard:
            self.emergency_stop()

    def emergency_stop(self):
        restart = False
        try:
            m = model()
            if m["job"].get("duration") is not None:
                note("a print is running, not touching it")
                return
            restart = not any(heating(h) for h in m["heat"]["heaters"])
        except Exception as e:
            note("could not read the printer before stopping: %s" % e)
        self.stopped_by_us = True
        try:
            post("M112", timeout=15)
            note("M112 sent")
            if restart:
                time.sleep(2)
                post("M999", timeout=15)
                note("board restarted, config.g applies")
        except Exception as e:
            note("emergency stop request failed: %s" % e)

    # ---- microphone
    def mark(self):
        with self.lock:
            return self.dropped + len(self.blocks)

    def since(self, mark):
        with self.lock:
            part = self.blocks[max(0, mark - self.dropped):]
        return np.concatenate(part) if part else np.zeros(0)

    def hear(self, x):
        """One 100 ms block."""
        with self.lock:
            self.blocks.append(x)
            if len(self.blocks) > 9000:      # keep 15 minutes
                del self.blocks[:3000]
                self.dropped += 3000
        self.heard = time.time()
        level = block_level(x)
        self.loudest = max(self.loudest, level)
        self.loud.append(level > LOUD_DB)
        if sum(self.loud) >= LOUD_BLOCKS:
            self.trip("loud noise for more than 1.5 s (%.1f dB)" % level, hard=True)

    def _listen(self):
        while self.running:
            data = self.mic.stdout.read(BLOCK * 2)
            if len(data) < BLOCK * 2:
                break
            self.hear(np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768.0)

    # ---- board
    def look(self, m, state):
        """One reading of the object model. state keeps what was seen before."""
        status = m["state"]["status"]
        if status in ("halted", "off") and not self.stopped_by_us:
            return self.trip("emergency stop pressed on the printer")
        up = m["state"]["upTime"]
        if up < state.get("up", 0) and not self.stopped_by_us:
            return self.trip("the board restarted")
        state["up"] = up
        if m["job"].get("duration") is not None:
            return self.trip("a print is running")
        if any(heating(h) for h in m["heat"]["heaters"]):
            return self.trip("a heater was switched on")
        board = m["boards"][0]
        for i in (5, 6):                      # X/Y motor drivers
            bits = board["drivers"][i]["status"]
            # bits as in RRF3Common.h: 0 otpw, 1 ot, 2-3 short to ground, 4-5 short to supply, 6-7 open load
            if bits & 0x3E:                   # over temperature shutdown or short circuit
                return self.trip("driver %d fault (status %d)" % (i, bits), hard=True)
            if bits & 0x01:
                return self.trip("driver %d temperature warning" % i)
            # open load is unreliable at speed (the current cannot rise); moving slowly it means a loose wire
            slow = False
            if bits & 0xC0:
                self.open_flags += 1
                slow = 0 < (m.get("move", {}).get("currentMove", {}).get("topSpeed") or 0) < 80
            state["open%d" % i] = state.get("open%d" % i, 0) + 1 if slow else 0
            if state["open%d" % i] >= 4:
                return self.trip("driver %d reports a motor phase open while moving slowly" % i)
        if board["mcuTemp"]["current"] > MCU_MAX:
            return self.trip("board temperature %.0f C" % board["mcuTemp"]["current"])
        if not 22.0 < board["vIn"]["current"] < 26.5:
            return self.trip("supply voltage %.1f V" % board["vIn"]["current"])

    def _board(self):
        state, failures = {}, 0
        while self.running:
            try:
                self.look(model(), state)
                failures = 0
            except Exception as e:
                failures += 1
                if failures >= 20 and not self.stopped_by_us:
                    self.trip("no contact with the printer (%s)" % e)
            if time.time() - self.heard > 5:
                self.trip("the microphone stopped sending sound")
            time.sleep(0.5)

    # ---- firmware log
    def read_log_line(self, line):
        text = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
        if "may be disconnected" in text:      # judged from the driver status bits instead
            self.open_flags += 1
            note("printer log: " + text[:160])
            return
        if re.search(r"\[(warn|error|fatal)\]|^(Warning|Error):", text) and not self.stopped_by_us:
            self.trip("printer log: " + text[:220])

    def _journal(self):
        for raw in iter(self.log.stdout.readline, b""):
            self.read_log_line(raw.decode(errors="replace"))
        if self.running:
            self.trip("lost the connection that follows the printer log")
