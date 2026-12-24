"""Charts for the mode switching / high pitch analysis (../graficas/cambios_de_modo.png, ruido_agudo.png, tiempos_por_perfil.png).
Toggle counts and profile times come from the planner model (mode_switches.py, profile_eval.py), band levels from the saved audio."""
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import hf_analysis as h
import report

OUT = report.OUT
BLUE, ORANGE, GREEN, RED, GREY = "#2a6fdb", "#e07b00", "#1a9850", "#d62728", "#888888"
BANDS = ["0,5–2", "2–4", "4–8", "8–12", "12–16", "16–20", "20–23"]

# ---------------------------------------------------------------- 1. how often the driver would switch mode
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.1, 1]})
names = ["Rápido real\n(10 h 42, automático)", "Silencioso, si hubiera\nsido automático", "Silencioso real\n(silencioso fijo)", "Con el plan\n(modo fijo)"]
vals = [2196, 1049, 0, 0]
bars = a1.bar(names, vals, color=[RED, ORANGE, GREEN, GREEN])
for b, v in zip(bars, vals):
    a1.text(b.get_x() + b.get_width() / 2, v + 40, "%d" % v if v else "0", ha="center", fontsize=10)
a1.set_ylabel("Cambios de modo por minuto de movimiento (estimado)")
a1.set_title("Cuántas veces cambiaría de modo el driver", fontsize=11)
a1.set_ylim(0, 2500)
a1.grid(axis="y", alpha=0.3)
a1.tick_params(axis="x", labelsize=8.5)

labels = ["Rápido real\n(automático)", "Silencioso\n(si fuera automático)"]
below, hyst, above = [26, 68], [2, 4], [72, 29]
y = np.arange(2)
a2.barh(y, below, color=BLUE, label="motor por debajo de 96 mm/s: silencioso")
a2.barh(y, hyst, left=below, color="#9a9a9a", label="96–102: zona de histéresis")
a2.barh(y, above, left=np.array(below) + np.array(hyst), color=ORANGE, label="sobre 102: fuerte")
for i in range(2):
    a2.text(below[i] / 2, i, "%d %%" % below[i], ha="center", va="center", color="white", fontsize=10)
    a2.text(below[i] + hyst[i] + above[i] / 2, i, "%d %%" % above[i], ha="center", va="center", color="white", fontsize=10)
a2.set_yticks(y)
a2.set_yticklabels(labels)
a2.set_xlim(0, 100)
a2.set_xlabel("% del tiempo en movimiento (motor más rápido)")
a2.set_title("Con el umbral en 96 mm/s el driver vive en el cambio", fontsize=11)
a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), fontsize=8.5, ncol=1)
fig.suptitle("Modo automático (umbral V94): cambios estimados con el planificador de movimiento, sobre los gcode reales", y=1.0, fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "cambios_de_modo.png"), dpi=110)
plt.close(fig)

# ---------------------------------------------------------------- 2. high frequency noise (absolute band levels)
rows = report.load()
cache = {}


def still_levels(r):
    folder = r["file"].split("/")[0]
    wav = os.path.join(h.HERE, "audio", folder, "still.wav")
    if wav not in cache:
        rate, s = h.read_wav(wav)
        s = h.hp(s, rate)
        f, p = h.psd(s, rate)
        cache[wav] = (h.band_db(f, p), float(np.sqrt(np.mean(s ** 2))), p)
    return cache[wav]


def moving_levels(r):
    folder, name = r["file"].split("/")
    wav = os.path.join(h.HERE, "audio", folder, name + ".wav")
    still = os.path.join(h.HERE, "audio", folder, "still.wav")
    if not (os.path.exists(wav) and os.path.exists(still)):
        return None
    _, floor, _ = still_levels(r)
    rate, x = h.read_wav(wav)
    x = h.hp(x, rate)
    part = h.moving_part(x, rate, floor)
    if part is None:
        return None
    f, p = h.psd(part, rate)
    return h.band_db(f, p)


def chopper(r):
    return r.get("chopper") or "3.0.5.0"


still_groups = {"silent": [], "strong 3.0.5.0": [], "strong 2.2.5.0": []}
move_groups = {"silent": [], "strong 3.0.5.0": [], "strong 2.2.5.0": [], "strong 2.2.0.0": []}
for r in rows:
    if r["kind"] == "still" and os.path.exists(os.path.join(h.HERE, "audio", r["file"].split("/")[0], "still.wav")):
        key = "silent" if (r["mode"] == "silent" and not int(r["tpwm"] or 0) and chopper(r) == "3.0.5.0") else (
            "strong " + chopper(r) if r["mode"] == "strong" else None)
        if key in still_groups:
            still_groups[key].append(still_levels(r)[0])
    if r["kind"] == "noise" and r["pattern"] in ("X", "Y") and float(r["speed"]) == 100 and float(r["accel"]) == 3000:
        key = "silent" if (r["mode"] == "silent" and not int(r["tpwm"] or 0)) else ("strong " + chopper(r) if r["mode"] == "strong" else None)
        if key in move_groups:
            m = moving_levels(r)
            if m:
                move_groups[key].append(m)

fig, (b1, b2) = plt.subplots(1, 2, figsize=(12.5, 5), sharey=True)
style = {"silent": (BLUE, "Silencioso (stealthChop)"), "strong 3.0.5.0": (RED, "Fuerte, ajuste por defecto (3:0:5:0)"),
         "strong 2.2.5.0": (ORANGE, "Fuerte, ajuste actual (2:2:5:0)"), "strong 2.2.0.0": (GREEN, "Fuerte, histéresis mínima (2:2:0:0)")}
for ax, groups, title in ((b1, still_groups, "Motores parados (sosteniendo)"), (b2, move_groups, "Moviéndose a 100 mm/s, aceleración 3000")):
    for k, v in groups.items():
        if not v:
            continue
        ax.plot(range(7), np.mean(v, axis=0), marker="o", color=style[k][0], label="%s  (n=%d)" % (style[k][1], len(v)),
                lw=2.2 if k == "silent" else 1.8)
    ax.set_xticks(range(7))
    ax.set_xticklabels(BANDS)
    ax.set_xlabel("Banda de frecuencia (kHz)")
    ax.set_title(title, fontsize=11)
    ax.grid(alpha=0.3)
    ax.axvspan(2.5, 5.5, color=RED, alpha=0.07, lw=0)
    ax.legend(fontsize=8.5, loc="lower left")
b1.set_ylabel("Potencia de la banda (dB respecto al máximo del micrófono)")
b1.text(4.0, -3, "zona del pitido\n8–20 kHz", ha="center", fontsize=9, color=RED, va="top")
fig.suptitle("Ruido agudo: el modo fuerte suena en 8–20 kHz incluso parado, el silencioso no", y=1.0, fontsize=11.5)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "ruido_agudo.png"), dpi=110)
plt.close(fig)

# ---------------------------------------------------------------- 3. profiles on the same geometry
names = ["Silencioso actual (silencioso fijo, tope 200)\n17 % del tiempo con un motor estable en la resonancia", "Silencioso nuevo\n(tope 170, pared 70)", "Normal silencioso\n(tope 170)",
         "Normal automático\n(el de hoy)", "Rápido\n(fuerte fijo)"]
minutes = [30.4, 28.9, 25.9, 23.6, 21.2]
cruise = [17, 0, 0, 0, 0]
cols = [BLUE, GREEN, GREEN, GREY, ORANGE]
fig, ax = plt.subplots(figsize=(11, 4.6))
y = np.arange(len(names))[::-1]
ax.barh(y, minutes, color=cols)
for yi, m, c in zip(y, minutes, cruise):
    ax.text(m + 0.3, yi, "%.1f min" % m, va="center", fontsize=9.5)
ax.set_yticks(y)
ax.set_yticklabels(names, fontsize=9)
ax.set_xlim(0, 50)
ax.set_xlabel("Tiempo estimado de movimiento de la misma pieza (85 capas)")
ax.set_title("Qué ganas y qué pierdes con cada perfil en una pieza real (estimación con el planificador)", fontsize=11)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "tiempos_por_perfil.png"), dpi=110)
plt.close(fig)
print("charts written")
print({k: len(v) for k, v in still_groups.items()}, {k: len(v) for k, v in move_groups.items()})
