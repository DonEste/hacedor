"""Summary of the high frequency noise by driver mode, chopper setting and speed (offline, from the saved audio).
Tones are found on the ratio between the moving recording and the printer holding still, so steady hum
that is also present when standing still is not counted. Writes hf_summary.json for the charts."""
import collections
import json
import os
import statistics

import numpy as np

import hf_analysis as h
import report

BAND_NAMES = ["0.5-2k", "2-4k", "4-8k", "8-12k", "12-16k", "16-20k", "20-23k"]


def tones(f, p, p0):
    ratio = 10 * np.log10((p + 1e-20) / (p0 + 1e-20))
    sel = (f >= 2000) & (f <= 23000)
    ff, rr = f[sel], ratio[sel]
    sm = np.convolve(rr, np.ones(5) / 5, mode="same")
    base = np.convolve(rr, np.ones(301) / 301, mode="same")
    prom = sm - base
    out = []
    for i in np.argsort(prom)[::-1]:
        if all(abs(ff[i] - q[0]) > 400 for q in out):
            out.append((int(ff[i]), round(float(prom[i]), 1)))
        if len(out) == 3:
            break
    return out


def main():
    rows = [r for r in report.load() if r["kind"] == "noise" and r["pattern"] in ("X", "Y")]
    cache = {}
    results = []
    for r in rows:
        folder, name = r["file"].split("/")
        wav = os.path.join(h.HERE, "audio", folder, name + ".wav")
        still = os.path.join(h.HERE, "audio", folder, "still.wav")
        if not (os.path.exists(wav) and os.path.exists(still)):
            continue
        if still not in cache:
            rate, s = h.read_wav(still)
            s = h.hp(s, rate)
            f, p0 = h.psd(s, rate)
            cache[still] = (rate, f, p0, float(np.sqrt(np.mean(s ** 2))))
        rate, f, p0, floor = cache[still]
        r2, x = h.read_wav(wav)
        x = h.hp(x, r2)
        part = h.moving_part(x, r2, floor)
        if part is None:
            continue
        f, p = h.psd(part, r2)
        gain = [a - b for a, b in zip(h.band_db(f, p), h.band_db(f, p0))]
        results.append({"mode": r["mode"], "tpwm": int(r["tpwm"] or 0), "chopper": r.get("chopper") or "3.0.5.0",
                        "speed": float(r["speed"]), "accel": float(r["accel"]), "level": float(r["level"]),
                        "vib": float(r["vib"]) if r["vib"] not in ("", None) else None,
                        "gain": gain, "tones": tones(f, p, p0)})
    json.dump(results, open(os.path.join(report.DATA, "hf_summary.json"), "w"))
    print("recordings:", len(results))

    groups = collections.defaultdict(list)
    for r in results:
        groups[(r["mode"], r["tpwm"], r["chopper"], r["speed"], r["accel"])].append(r)
    print("%-7s %-4s %-8s %4s %5s %2s | %6s %5s | %s | strongest tone (Hz, dB above the surroundings)" % (
        "mode", "tpwm", "chopper", "v", "acc", "n", "dB(A)", "vib", " ".join("%6s" % b for b in BAND_NAMES)))
    for k in sorted(groups):
        g = groups[k]
        gains = np.mean([x["gain"] for x in g], axis=0)
        vib = [x["vib"] for x in g if x["vib"] is not None]
        allt = sorted([t for x in g for t in x["tones"]], key=lambda t: -t[1])
        print("%-7s %-4d %-8s %4.0f %5.0f %2d | %6.1f %5s | %s | %s" % (
            k[0], k[1], k[2], k[3], k[4], len(g), statistics.mean(x["level"] for x in g),
            "%.0f" % statistics.mean(vib) if vib else "-", " ".join("%6.1f" % v for v in gains), allt[:2]))


if __name__ == "__main__":
    main()
