"""Printer calibration cycle for Hacedor.

Runs motion tests through the Duet API while watchdog.py listens and watches the board, records the
toolhead accelerometer, checks lost steps on the endstops and appends everything to measurements.csv.

  python mic_cycle.py check                                    no motion
  python mic_cycle.py noise --mode silent --speeds 55,65       constant speed passes (--repeat 3)
  python mic_cycle.py try --mode strong --speeds 200,250       lost step test, stops at the first failure
  python mic_cycle.py try --mode strong --speeds 200 --accels 4000,6000 --jerks 300,900
  python mic_cycle.py long --mode strong --speeds 250 --accels 7000 --jerks 540 --minutes 10
  options: --current 1400 (X/Y motor current)  --tpwm 80 (silent mode that switches to strong)
           --chopper 3:2:5:0 (spreadCycle toff:tblank:hstart:hend, 3:0:5:0 is the normal one)
  add --dry: no motion, no microphone, no printer

Speeds are motor speeds (mm/s): on a diagonal the head moves at 0.71 of them. Jerk is in mm/min.
To stop it: create a file called STOP next to this script, or press Emergency Stop.
"""
import argparse, csv, math, os, random, re, sys, threading, time, urllib.error, urllib.parse, urllib.request, wave
import numpy as np
import watchdog
from watchdog import HERE, PRINTER, RATE, model, post, a_weight

NORMAL = {"speed": 170, "accel": 12000, "jerk": 540}     # what config.g sets; restored after a run
PRINT_ACCEL, TRAVEL_ACCEL, TPWM = 5500, 8000, 0     # M204 P and T of config.g; TPWM 0 = the mode never switches
CURRENT = 1300                   # X/Y motor current in config.g
CHOPPER = (2, 2, 5, 0)           # toff, tblank, hstart, hend the drivers start with
MODES = {"silent": 3, "strong": 2}
TRAVEL = (140, 3000, 300)        # speed, accel, jerk for positioning and endstop checks (not the tested ones)
CHECK_ABOVE = {"silent": 140, "strong": 120}   # noise tests faster than this are followed by an endstop check
NAMES = ["X", "Y", "diag"]
START = ["X60 Y150", "X150 Y60", "X60 Y60"]   # first point of cal_sweep.g and cal_moves.g, per pattern
ACC_RATE = 800                   # the SHT36 accelerometer does not go higher
COLUMNS = ("run kind mode pattern speed accel jerk level peak tone clip vib vibx viby vibz vibtone "
           "top topacc dx dy result file current tpwm").split()


class Stop(Exception):
    pass


# ---------------------------------------------------------------- printer
class Printer:
    def __init__(self, dry, dog):
        self.dry = dry
        self.dog = dog
        self.up = 0
        self.fails = 0
        self.started = False
        self.chopper_changed = False

    def guard(self):
        """Stop on anything unexpected: a STOP file, a watchdog trip, a reset, a print."""
        if os.path.exists(os.path.join(HERE, "STOP")):
            raise Stop("found the STOP file")
        if self.dry:
            return
        if self.dog.reason:
            raise Stop("watchdog: " + self.dog.reason)
        m = model()
        up = m["state"]["upTime"]
        if up < self.up:
            raise Stop("the board restarted (Emergency Stop?)")
        self.up = up
        if self.started and "calRefX" not in m["global"]:    # globals vanish on a reset
            raise Stop("the board restarted (Emergency Stop?)")
        if m["state"]["status"] not in ("idle", "busy"):
            raise Stop("printer status is " + m["state"]["status"])
        if m["job"].get("duration") is not None:
            raise Stop("a print is running")

    def send(self, code):
        if self.dry:
            return ""
        if self.dog.reason:
            raise Stop("watchdog: " + self.dog.reason)
        reply = post(code)
        if "Error:" in reply:
            raise Stop("printer replied to %s: %s" % (code, reply))
        return reply

    def mode(self, name, tpwm=0):
        self.send("M400")
        for p in ("0.5", "0.6"):
            self.send("M569 P%s D%d V%d" % (p, MODES[name], tpwm))

    def chopper(self, values, send=None):
        """Set the spreadCycle chopper and confirm it in the driver register."""
        toff, tbl, hstart, hend = values
        for p in ("0.5", "0.6"):
            (send or self.send)("M569 P%s F%d B%d Y%d:%d" % (p, toff, tbl, hstart, hend))
            if self.dry:
                continue
            reply = (send or self.send)("M569 P%s" % p)
            ccr = int(re.search(r"ccr 0x([0-9a-fA-F]+)", reply).group(1), 16)
            got = (ccr & 15, (ccr >> 15) & 3, (ccr >> 4) & 7, (ccr >> 7) & 15)
            if got != tuple(values):
                raise Stop("driver %s has chopper %s, wanted %s" % (p, got, tuple(values)))

    def limits(self, speed, accel, jerk):
        self.send("M203 X%d Y%d" % (speed * 60, speed * 60))
        self.send("M566 X%d Y%d" % (jerk, jerk))
        self.send("M201 X%d Y%d" % (accel, accel))
        self.send("M204 P%d T%d" % (accel, accel))

    def travel(self):
        self.limits(*TRAVEL)

    def start(self):
        self.guard()
        self.send('M98 P"0:/sys/lib/cal_init.g"')
        self.send("M400")
        self.started = True
        self.guard()

    def lost(self, speed, accel):
        """Endstop check. Returns (dx, dy, failed)."""
        if self.dry:
            failed = speed > 237 or accel > 7350
            return (3.0 if failed else 0.0), 0.0, failed
        self.send('M98 P"0:/sys/lib/cal_check.g"')
        self.send("M400")
        # ask the firmware itself: the object model read over HTTP is still the previous value at this point
        dx, dy = (float(v) for v in self.send("echo global.calDx, global.calDy").split()[:2])
        return dx, dy, abs(dx) > 0.15 or abs(dy) > 0.15

    def recover(self, dx, dy):
        if max(abs(dx), abs(dy)) > 25:
            raise Stop("lost %.1f / %.1f mm, too much to carry on" % (dx, dy))
        self.guard()
        self.fails += 1
        if self.fails > 6:
            raise Stop("too many failures in one run")
        self.send("M204 P2000 T2000")
        self.send("G28 X Y")
        self.send("G90")
        self.send('M98 P"0:/sys/lib/cal_check.g" R1')
        self.send("M400")

    def restore(self):
        if self.dry or not self.started:
            return
        for _ in range(60):                      # the object model lags a moment behind the last move
            m = model()
            if m["state"]["status"] == "idle":
                break
            time.sleep(0.5)
        if m["state"]["upTime"] < self.up or "calRefX" not in m["global"] or m["state"]["status"] != "idle":
            print("Not restoring: the board restarted (config.g applies) or it is not idle.")
            return
        for p in ("0.5", "0.6"):
            post("M569 P%s D3 V%d" % (p, TPWM))
        if self.chopper_changed:
            try:
                self.chopper(CHOPPER, post)
            except Exception as e:
                print("CHOPPER NOT RESTORED (%s): restart the board with M999 before going on." % e)
        post("M906 X%d Y%d" % (CURRENT, CURRENT))
        post("M203 X%d Y%d" % (NORMAL["speed"] * 60, NORMAL["speed"] * 60))
        post("M566 X%d Y%d" % (NORMAL["jerk"], NORMAL["jerk"]))
        post("M201 X%d Y%d" % (NORMAL["accel"], NORMAL["accel"]))
        post("M204 P%d T%d" % (PRINT_ACCEL, TRAVEL_ACCEL))
        print("Restored config.g values: %(speed)d mm/s, %(accel)d mm/s2, stealthChop." % NORMAL)


# ---------------------------------------------------------------- sound
def analyze(x, floor=None):
    """A weighted level (dB relative to full scale): median and loud end of 100 ms blocks, and main tone.
    With floor (the level of the printer holding still), only the part from the first to the last
    block clearly above it is measured."""
    def weigh(v):
        spec = np.fft.rfft(v - v.mean())
        f = np.fft.rfftfreq(len(v), 1.0 / RATE)
        w = a_weight(f)
        w[f < 50] = 0
        return f, spec * w
    db = lambda v: 20 * math.log10(max(float(v), 1e-9))
    block = RATE // 10
    y = np.fft.irfft(weigh(x)[1], len(x))
    rms = np.array([np.sqrt(np.mean(y[i:i + block] ** 2)) for i in range(0, len(x) - block + 1, block)])
    first, last = 0, len(rms)
    if floor is not None:
        loud = np.nonzero(rms > 10 ** ((floor + 4) / 20.0))[0]
        if len(loud) >= 10:
            first, last = int(loud[0]), int(loud[-1]) + 1
    part = x[first * block:last * block]
    f, spec = weigh(part)
    return {"level": round(db(np.median(rms[first:last])), 1),
            "peak": round(db(np.percentile(rms[first:last], 95)), 1),
            "tone": int(round(float(f[int(np.argmax(np.abs(spec)))]))),
            "clip": round(float(np.mean(np.abs(part) > 0.98)) * 100, 3)}


def record(dog, path, action, dry, floor=None, tail=0.3):
    """Run action() and analyze what the microphone heard meanwhile."""
    if dry:
        action()
        return analyze(np.array([random.gauss(0, 0.01) for _ in range(RATE)]))
    mark = dog.mark()
    action()
    time.sleep(tail)
    x = dog.since(mark)
    x = x[:len(x) - int(RATE * tail)]
    if len(x) < RATE:
        raise Stop("the recording is too short")
    if np.max(np.abs(x)) < 1e-4:
        raise Stop("the recording is silent, is the microphone muted?")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return analyze(x, floor)


# ---------------------------------------------------------------- accelerometer
NO_VIB = {"vib": "", "vibx": "", "viby": "", "vibz": "", "vibtone": ""}


def vibration(text):
    """Median vibration (mg RMS) and main frequency, leaving out the windows where the head is accelerating."""
    rows = text.strip().split("\n")
    rate = float(rows[-1].split(",")[0].split()[1])
    d = np.array([[float(v) for v in r.split(",")[1:4]] for r in rows[1:-1]])
    base = np.median(d, axis=0)

    def windows(size):
        parts = [d[i:i + size] for i in range(0, len(d) - size + 1, size // 2)]
        steady = [p for p in parts if np.all(np.abs(p.mean(axis=0) - base)[:2] < 0.08)]
        return steady or parts

    rms = np.array([np.sqrt(((p - p.mean(axis=0)) ** 2).mean(axis=0)) for p in windows(200)])
    total = np.sqrt((rms ** 2).sum(axis=1))
    size = min(512, len(d))
    power = sum((np.abs(np.fft.rfft((p - p.mean(axis=0)) * np.hanning(size)[:, None], axis=0)) ** 2).sum(axis=1)
                for p in windows(size))
    f = np.fft.rfftfreq(size, 1.0 / rate)
    power[f < 15] = 0
    out = {"vib": round(float(np.median(total)) * 1000, 1), "vibtone": int(round(float(f[int(np.argmax(power))])))}
    for i, name in enumerate(("vibx", "viby", "vibz")):
        out[name] = round(float(np.median(rms[:, i])) * 1000, 1)
    return out


def acc_url(name):
    return PRINTER + "/machine/file/" + urllib.parse.quote("0:/sys/accelerometer/" + name, safe="")


def fetch_vibration(name, keep):
    """Download a capture, keep a copy next to the audio, delete it from the printer."""
    for _ in range(20):
        try:
            with urllib.request.urlopen(acc_url(name), timeout=15) as r:
                text = r.read().decode(errors="replace")
        except urllib.error.HTTPError:
            text = ""
        if text.strip().split("\n")[-1].startswith("Rate"):
            open(keep, "w", newline="").write(text)
            urllib.request.urlopen(urllib.request.Request(acc_url(name), method="DELETE"), timeout=15).close()
            return vibration(text)
        time.sleep(0.5)
    raise Stop("no accelerometer data in " + name)


class SpeedWatch:
    """Reads the speed the firmware is really using while a test moves."""
    def __init__(self, dry):
        self.dry, self.top, self.acc, self.done = dry, 0.0, 0.0, threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)

    def watch(self):
        while not self.done.is_set():
            try:
                cm = model()["move"]["currentMove"]
                self.top = max(self.top, cm["topSpeed"] or 0)
                self.acc = max(self.acc, cm["acceleration"] or 0)
            except Exception:
                pass
            self.done.wait(0.15)

    def __enter__(self):
        if not self.dry:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        if not self.dry:
            self.thread.join(timeout=20)


# ---------------------------------------------------------------- tests
class Run:
    def __init__(self, args):
        self.args, self.dry = args, args.dry
        self.dog = watchdog.Watchdog()
        self.printer = Printer(args.dry, self.dog)
        self.name = time.strftime("%Y%m%d-%H%M%S") + ("-dry" if args.dry else "") + "-" + args.cmd
        if args.chopper != (3, 0, 5, 0):                 # tag every run not made with the factory chopper
            self.name += "-ch%d.%d.%d.%d" % args.chopper
        self.audio = os.path.join(HERE, "audio", time.strftime("%H%M%S") + ("d" if args.dry else ""))   # short: Windows path limit
        if len(self.audio) > 230:
            raise Stop("the folder path is too long for the recordings")
        os.makedirs(self.audio, exist_ok=True)
        self.csv = os.path.join(HERE, "measurements-dry.csv") if args.dry else os.path.join(HERE, "..", "datos", "measurements.csv")
        self.count = 0
        self.floor = None

    def row(self, kind, mode, pattern, speed, accel, jerk, sound, dx, dy, ok, vib=NO_VIB, top="", topacc="", file=""):
        values = dict(zip(COLUMNS, [self.name, kind, mode, NAMES[pattern] if pattern >= 0 else "-", speed, accel, jerk,
                                    sound["level"], sound["peak"], sound["tone"], sound["clip"],
                                    vib["vib"], vib["vibx"], vib["viby"], vib["vibz"], vib["vibtone"], top, topacc,
                                    round(dx, 2), round(dy, 2),
                                    ("-" if ok is None else "ok" if ok else "LOST") + (" phase" if self.dog.open_flags else ""),
                                    os.path.basename(self.audio) + "/" + (file or "%03d" % self.count),
                                    self.args.current, self.args.tpwm]))
        new = not os.path.exists(self.csv)
        with open(self.csv, "a", newline="") as f:
            w = csv.DictWriter(f, COLUMNS)
            if new:
                w.writeheader()
            w.writerow(values)
        print("%-6s %-6s %-4s %3d mm/s %5d acc J%-4d %6.1f dB %5d Hz | vib %6s mg %4s Hz | top %5s  %s" % (
            kind, mode, values["pattern"], speed, accel, jerk, sound["level"], sound["tone"], vib["vib"],
            vib["vibtone"], top, ("-" if ok is None else "ok" if ok else "LOST %.2f / %.2f" % (dx, dy))
            + ("  (phase warning x%d)" % self.dog.open_flags if self.dog.open_flags else "")), flush=True)

    def quiet(self, label, mode):
        """Room noise with the motors holding still: the reference for everything else."""
        pr, name = self.printer, "mc-%s.csv" % label

        def wait():
            pr.send('M956 P0 S%d A0 F"%s"' % (ACC_RATE * 2, name))
            time.sleep(0 if self.dry else 4)

        s = record(self.dog, os.path.join(self.audio, label + ".wav"), wait, self.dry)
        vib = NO_VIB if self.dry else fetch_vibration(name, os.path.join(self.audio, label + ".csv"))
        self.floor = s["level"]
        self.row("still", mode, -1, 0, 0, 0, s, 0, 0, True, vib, file=label)

    def test(self, kind, mode, pattern, speed, accel, jerk, macro, cycles=1, check=True):
        """One setting: move while recording, then check the endstops. True when no steps were lost."""
        pr = self.printer
        pr.guard()
        pr.travel()
        pr.send("G1 %s F6000" % START[pattern])      # go to the start point before recording
        pr.send("M400")
        pr.limits(speed, accel, jerk)
        self.count += 1
        wav = os.path.join(self.audio, "%03d.wav" % self.count)    # measurements.csv says what each number was
        # accelerometer only on constant speed passes; the capture ends before the motion does
        name = "mc-%03d.csv" % self.count if macro == "cal_sweep.g" else None
        passes = max(1, math.ceil(speed * 5 / 360.0))
        samples = int(ACC_RATE * min(4.0, 0.9 * passes * 360.0 / speed))
        watch = SpeedWatch(self.dry)

        def move():
            if name:
                pr.send('M956 P0 S%d A1 F"%s"' % (samples, name))
            with watch:
                for _ in range(cycles):
                    pr.guard()
                    pr.send('M98 P"0:/sys/lib/%s" A%d V%d' % (macro, pattern, speed))
                pr.send("M400")

        self.dog.open_flags = 0
        sound = record(self.dog, wav, move, self.dry, self.floor)
        pr.guard()
        vib = NO_VIB
        if name and not self.dry:
            vib = fetch_vibration(name, wav[:-4] + ".csv")
        top = speed if self.dry else round(watch.top, 1)
        topacc = accel if self.dry else round(watch.acc)
        pr.travel()
        if not check:
            self.row(kind, mode, pattern, speed, accel, jerk, sound, 0, 0, None, vib, top, topacc)
            return True
        dx, dy, failed = pr.lost(speed, accel)
        self.row(kind, mode, pattern, speed, accel, jerk, sound, dx, dy, not failed, vib, top, topacc)
        if failed:
            pr.recover(dx, dy)
        return not failed


def begin(run, args):
    pr = run.printer
    pr.start()
    if args.current != CURRENT:
        pr.send("M906 X%d Y%d" % (args.current, args.current))
    pr.mode(args.mode, args.tpwm)
    if args.chopper != CHOPPER:
        pr.chopper_changed = True
        pr.chopper(args.chopper)
    run.quiet("still", args.mode)


def noise(run, args):
    pr, mode = run.printer, args.mode
    begin(run, args)
    for speed in args.speeds:
        for _ in range(args.repeat):
            for pattern in args.patterns:
                if not run.test("noise", mode, pattern, speed, args.accels[0], args.jerks[0], "cal_sweep.g",
                                check=speed > CHECK_ABOVE[mode]):
                    print("RESULT: lost steps at %d mm/s, batch stopped" % speed)
                    return
    pr.travel()
    dx, dy, failed = pr.lost(0, 0)
    print("RESULT: endstops at the end X %.2f Y %.2f: %s" % (dx, dy, "LOST STEPS" if failed else "ok"))


def attempt(run, args):
    """Each speed with each acceleration and jerk, in order, until one loses steps."""
    begin(run, args)
    good = None
    for speed in args.speeds:
        for accel in args.accels:
            for jerk in args.jerks:
                label = "%d mm/s %d mm/s2 J%d" % (speed, accel, jerk)
                for pattern in args.patterns:
                    if not run.test("try", args.mode, pattern, speed, accel, jerk, "cal_moves.g"):
                        print("RESULT: %s FAILS at %s (%s); last good: %s" % (args.mode, label, NAMES[pattern], good))
                        return
                good = label
                print("PASSED: " + label, flush=True)
    print("RESULT: %s passed everything, up to %s" % (args.mode, good))


def long_test(run, args):
    begin(run, args)
    speed, accel, jerk = args.speeds[0], args.accels[0], args.jerks[0]
    began, ok, rounds = time.time(), True, 0
    while ok and (rounds == 0 or (not run.dry and time.time() - began < args.minutes * 60)):
        rounds += 1
        for pattern in args.patterns:
            ok = run.test("long", args.mode, pattern, speed, accel, jerk, "cal_moves.g", 2)
            if not ok:
                break
    print("RESULT: long test %s %d mm/s %d mm/s2 J%d: %s after %.1f min" % (
        args.mode, speed, accel, jerk, "PASSED" if ok else "FAILED", (time.time() - began) / 60))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "noise", "try", "long"])
    ints = lambda text: [int(v) for v in text.split(",")]
    ap.add_argument("--speeds", type=ints, default=[])
    ap.add_argument("--accels", type=ints, default=[3000])
    ap.add_argument("--jerks", type=ints, default=[300])
    ap.add_argument("--patterns", default=None, type=lambda text: [NAMES.index(v) for v in text.split(",")])
    ap.add_argument("--mode", choices=list(MODES), default="silent")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--current", type=int, default=CURRENT)
    ap.add_argument("--tpwm", type=int, default=0)
    ap.add_argument("--chopper", type=lambda text: tuple(int(v) for v in text.split(":")), default=CHOPPER)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    if args.cmd == "check":
        m = model()
        print("printer:", m["state"]["status"], "| print running:", m["job"].get("duration") is not None,
              "| heaters:", [h["state"] for h in m["heat"]["heaters"] if h])
        return
    if not args.speeds:
        ap.error("--speeds is needed")
    toff, tbl, hstart, hend = args.chopper
    if not (2 <= toff <= 8 and 0 <= tbl <= 3 and 0 <= hstart <= 7 and 0 <= hend <= 12 and hstart + hend <= 16):
        ap.error("--chopper out of range")
    if not 900 <= args.current <= 1500:
        ap.error("--current stays between 900 and 1500 mA")
    if args.patterns is None:
        args.patterns = [1, 0] if args.cmd == "noise" else [1, 0, 2]
    run = Run(args)
    began = time.time()
    code = 0
    try:
        if not args.dry:
            run.dog.start()
        {"noise": noise, "try": attempt, "long": long_test}[args.cmd](run, args)
    except (Stop, urllib.error.URLError, OSError, RuntimeError) as e:
        time.sleep(0 if args.dry else 1.5)      # let the watchdog say why, if it saw something
        print("STOPPED:", run.dog.reason or e)
        code = 2
    finally:
        try:
            run.printer.restore()
        except Exception as e:
            print("Could not restore (%s). Restarting the board applies config.g." % e)
        run.dog.stop()
        print("%d tests in %.0f min, results in %s" % (run.count, (time.time() - began) / 60, os.path.basename(run.csv)))
    sys.exit(code)


if __name__ == "__main__":
    main()
