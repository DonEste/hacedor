"""High frequency analysis of the recorded audio (offline, reads the saved WAV files only).
For every recorded move: noise above the printer holding still, in frequency bands, and the strongest narrow tones."""
import csv
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BANDS = [(500, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (12000, 16000), (16000, 20000), (20000, 23500)]


def read_wav(path):
    with wave.open(path) as w:
        raw = w.readframes(w.getnframes())
        rate = w.getframerate()
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
        if w.getnchannels() > 1:
            data = data.reshape(-1, w.getnchannels()).mean(axis=1)
    return rate, data


def psd(x, rate, nfft=8192):
    """Averaged power spectrum (Hann window, 50 % overlap)."""
    step = nfft // 2
    win = np.hanning(nfft)
    acc = np.zeros(nfft // 2 + 1)
    n = 0
    for i in range(0, len(x) - nfft + 1, step):
        seg = x[i:i + nfft]
        acc += np.abs(np.fft.rfft((seg - seg.mean()) * win)) ** 2
        n += 1
    return np.fft.rfftfreq(nfft, 1.0 / rate), acc / max(n, 1) / (win ** 2).sum()


def moving_part(x, rate, floor_rms):
    """The blocks of 100 ms clearly louder than the still recording (the move itself)."""
    block = rate // 10
    k = np.array([np.sqrt(np.mean(x[i:i + block] ** 2)) for i in range(0, len(x) - block + 1, block)])
    loud = np.nonzero(k > floor_rms * 1.25)[0]
    if len(loud) < 5:
        return None
    return x[loud[0] * block:(loud[-1] + 1) * block]


def hp(x, rate, fc=200.0):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / rate)
    spec[f < fc] = 0
    return np.fft.irfft(spec, len(x))


def band_db(f, p):
    return [10 * np.log10(max(p[(f >= a) & (f < b)].sum(), 1e-20)) for a, b in BANDS]


def analyse(row, still_cache):
    folder = row["file"].split("/")[0]
    path = os.path.join(HERE, "audio", row["file"].split("/")[0], row["file"].split("/")[1] + ".wav")
    still = os.path.join(HERE, "audio", folder, "still.wav")
    if not os.path.exists(path) or not os.path.exists(still):
        return None
    if still not in still_cache:
        rate, s = read_wav(still)
        s = hp(s, rate)
        f, p = psd(s, rate)
        still_cache[still] = (rate, f, p, float(np.sqrt(np.mean(s ** 2))))
    rate, f, p0, floor_rms = still_cache[still]
    r2, x = read_wav(path)
    x = hp(x, r2)
    part = moving_part(x, r2, floor_rms)
    if part is None:
        return None
    f, p = psd(part, r2)
    over = band_db(f, p)
    base = band_db(f, p0)
    gain = [round(a - b, 1) for a, b in zip(over, base)]
    # narrow tones above 2 kHz: ratio to the local median of the spectrum (prominence) and over the still spectrum
    sel = (f >= 2000) & (f <= 23000)
    ff, pp = f[sel], p[sel]
    pm = np.convolve(pp, np.ones(41) / 41, mode="same")
    prom = 10 * np.log10(np.maximum(pp, 1e-20) / np.maximum(pm, 1e-20))
    order = np.argsort(prom)[::-1]
    peaks = []
    for i in order:
        if all(abs(ff[i] - q[0]) > 400 for q in peaks):
            peaks.append((int(ff[i]), round(float(prom[i]), 1)))
        if len(peaks) == 3:
            break
    return {"gain": gain, "peaks": peaks, "seconds": round(len(part) / r2, 1)}


def main():
    import report
    rows = report.load()
    cache = {}
    out = []
    for r in rows:
        if r["kind"] != "noise" or r["pattern"] not in ("X", "Y"):
            continue
        a = analyse(r, cache)
        if a:
            out.append((r, a))
    print("analysed", len(out), "recordings")
    print("%-8s %-6s %-10s %5s %6s %5s | %s | tones >2 kHz (Hz, prominence dB)" % (
        "mode", "tpwm", "chopper", "v", "accel", "dB(A)", " ".join("%5s" % (b[0] // 1000 if b[0] >= 1000 else 0.5) for b in BANDS)))
    for r, a in sorted(out, key=lambda t: (t[0]["mode"], t[0]["tpwm"], t[0]["chopper"], float(t[0]["speed"]), float(t[0]["accel"]))):
        print("%-8s %-6s %-10s %5.0f %6.0f %5s | %s | %s" % (
            r["mode"], r["tpwm"], r["chopper"] or "-", float(r["speed"]), float(r["accel"]), r["level"],
            " ".join("%5.1f" % g for g in a["gain"]), a["peaks"]))


if __name__ == "__main__":
    main()
