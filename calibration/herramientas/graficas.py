"""The three charts that explain the configured values (../graficas/ruido_vibracion.png, limites.png, perfiles.png),
from ../datos/measurements.csv and the OrcaSlicer profiles in ../../orca/process.

  python graficas.py        needs matplotlib"""
import collections
import json
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import report

COL = {"silent": "#2a6fdb", "strong": "#e07b00"}
NAME = {"silent": "stealthChop (Silencioso y Normal)", "strong": "spreadCycle (Rapido)"}
BAD = "#d62728"
CAP = {"silent": 170, "strong": 400}          # M203 per motor
ACCEL = 12000                                 # M201
os.makedirs(report.OUT, exist_ok=True)
rows = report.load()
ref = report.quiet_level(rows)
smap = report.speed_map(rows, ref)
strong_still = report.quiet_level(rows, "strong") - ref


def curve(mode, key):
    by = collections.defaultdict(list)
    for (md, s, p), v in smap.items():
        if md == mode and p in ("X", "Y") and v[key] is not None:
            by[s].append(v[key])
    return sorted((s, statistics.mean(v)) for s, v in by.items())


def save(fig, name):
    fig.savefig(os.path.join(report.OUT, name), dpi=110)
    plt.close(fig)


# ------------------------------------------------------------------ 1. noise and vibration
fig, axes = plt.subplots(2, 1, figsize=(11, 9), sharex=True)
for ax, key, label in ((axes[0], "db", "Ruido sobre la impresora quieta, en stealthChop (dB)"),
                       (axes[1], "g", "Vibración del cabezal (g)")):
    ax.axvspan(50, 65, color=BAD, alpha=0.12, lw=0)
    ax.axvspan(180, 225, color=BAD, alpha=0.12, lw=0)
    for mode in ("silent", "strong"):
        pts = curve(mode, key)
        ax.plot(*zip(*pts), marker="o", ms=4, color=COL[mode], lw=1.5, label=NAME[mode])
        ax.axvline(CAP[mode], color=COL[mode], ls="--", lw=1.3)
    ax.set_ylabel(label)
    ax.grid(alpha=0.3)
axes[0].axhline(strong_still, color=COL["strong"], ls=":", lw=1.2)
axes[0].text(470, strong_still + 0.5, "spreadCycle quieto (+%d dB)" % round(strong_still), color=COL["strong"], ha="right", fontsize=9)
axes[0].text(57.5, 29.5, "resonancia\n50–65", ha="center", va="top", fontsize=9, color=BAD)
axes[0].text(202, 29.5, "stealthChop\nchilla", ha="center", va="top", fontsize=9, color=BAD)
axes[0].text(168, 24, "tope 170 ", ha="right", fontsize=9, color=COL["silent"])
axes[0].text(398, 24, "tope 400 ", ha="right", fontsize=9, color=COL["strong"])
axes[0].set_ylim(-3, 31)
for y, t in ((0.4, "vibración moderada"), (0.7, "vibración mala")):
    axes[1].axhline(y, color="#888", ls=":", lw=1)
    axes[1].text(470, y + 0.03, t, ha="right", fontsize=9, color="#666")
axes[1].set_ylim(0, 3.0)
axes[1].set_xlabel("Velocidad del motor (mm/s). En X o Y es la del cabezal; en una diagonal de 45° el cabezal va a 0,71 de ella")
axes[1].legend(loc="upper center", bbox_to_anchor=(0.62, 0.93), fontsize=9)
axes[0].set_title("Ruido y vibración según la velocidad (promedio de X e Y, aceleración 3000)")
fig.tight_layout()
save(fig, "ruido_vibracion.png")

# ------------------------------------------------------------------ 2. what passed and what lost steps
CFG = [("strong", lambda r: r["mode"] == "strong" and not r["tpwm"], "spreadCycle fijo (en uso: Rapido)"),
       ("silent", lambda r: r["mode"] == "silent" and not r["tpwm"], "stealthChop fijo (en uso: Silencioso y Normal)"),
       ("auto94", lambda r: r["tpwm"] == 94, "Automático, cambia a ~96 mm/s (descartado)"),
       ("auto55", lambda r: r["tpwm"] == 55, "Automático, cambia a ~170 mm/s (descartado)")]
fig, axes = plt.subplots(2, 2, figsize=(11, 8.5), sharex=True, sharey=True)
for ax, (key, test, title) in zip(axes.flat, CFG):
    agg = {}
    for r in rows:
        status = r["result"].split(" ")[0]
        if status not in ("ok", "LOST") or r["accel"] is None or r["kind"] == "still" or not test(r):
            continue
        k = (int(r["speed"]), int(r["accel"]))
        old = agg.get(k, {"lost": False, "long": False})
        agg[k] = {"lost": old["lost"] or status == "LOST", "long": old["long"] or r["kind"] == "long"}
    ax.axvline(450, color="#888", ls="--", lw=1)
    ax.axhline(15000, color="#888", ls="--", lw=1)
    if key == "silent":
        ax.axvspan(205, 225, color=BAD, alpha=0.18, lw=0)
        ax.axvspan(225, 480, color="#999", alpha=0.10, lw=0)
        ax.text(352, 1200, "no se probó más allá de 220", ha="center", fontsize=8.5, color="#555")
        ax.text(215, 9500, "chilla\ndesde 210", ha="center", fontsize=8.5, color=BAD)
    ok = [k for k, v in agg.items() if not v["lost"]]
    lost = [k for k, v in agg.items() if v["lost"]]
    ring = [k for k, v in agg.items() if v["long"] and not v["lost"]]
    ax.scatter(*zip(*ok), s=34, color="#1a9850", zorder=3)
    if lost:
        ax.scatter(*zip(*lost), s=110, marker="X", color=BAD, zorder=4)
    if ring:
        ax.scatter(*zip(*ring), s=170, facecolors="none", edgecolors="#0b4f2a", linewidths=1.8, zorder=3)
    if key in CAP:
        ax.scatter([CAP[key]], [ACCEL], s=260, marker="*", color="#f2c200", edgecolors="black", zorder=5)
    for (s, a), v in agg.items():
        if v["lost"]:
            ax.annotate("perdió pasos\n(%s mm)" % ("0,8" if key == "auto94" else "0,4"), (s, a),
                        xytext=(s - 150 if key == "auto94" else s + 25, a - 3000 if key == "auto94" else a + 3500),
                        fontsize=9, color=BAD, arrowprops=dict(arrowstyle="->", color=BAD))
    if key == "strong":
        ax.text(20, 15350, "tope de la prueba: 15000", fontsize=8.5, color="#666")
        ax.text(452, 800, "tope\n450", fontsize=8.5, color="#666")
    ax.set_title(title, fontsize=10.5)
    ax.grid(alpha=0.3)
    ax.set_xlim(0, 480)
    ax.set_ylim(0, 16800)
for ax in axes[1]:
    ax.set_xlabel("Velocidad del motor (mm/s)")
for ax in axes[:, 0]:
    ax.set_ylabel("Aceleración (mm/s²)")
fig.legend(handles=[Line2D([], [], marker="o", ls="", color="#1a9850", label="pasó, sin perder pasos"),
                    Line2D([], [], marker="o", ls="", mfc="none", mec="#0b4f2a", ms=11, mew=1.8, label="además pasó la prueba larga"),
                    Line2D([], [], marker="X", ls="", color=BAD, ms=10, label="perdió pasos"),
                    Line2D([], [], marker="*", ls="", color="#f2c200", mec="black", ms=14, label="tope configurado")],
           loc="lower center", ncol=4, fontsize=9)
fig.suptitle("Pasos perdidos: qué combinaciones de velocidad y aceleración se probaron (1300 mA)", y=0.995)
fig.tight_layout(rect=(0, 0.04, 1, 0.98))
save(fig, "limites.png")

# ------------------------------------------------------------------ 3. the three OrcaSlicer profiles
ROLES = [("outer_wall_speed", "outer_wall_acceleration", "Pared exterior"),
         ("inner_wall_speed", "inner_wall_acceleration", "Pared interior"),
         ("internal_solid_infill_speed", "default_acceleration", "Relleno sólido"),
         ("sparse_infill_speed", "default_acceleration", "Relleno"),
         ("travel_speed", "travel_acceleration", "Viaje")]
PROFILES = [("Silencioso", "silent", "Silencioso: stealthChop fijo, tope 170 mm/s por motor"),
            ("Normal.4", "silent", "Normal: stealthChop fijo, tope 170 mm/s por motor"),
            ("Rapido", "strong", "Rapido: spreadCycle fijo, tope 400 mm/s por motor")]
fig, axes = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
for ax, (file, mode, title) in zip(axes, PROFILES):
    with open(os.path.join(report.ORCA, file + ".json"), encoding="utf-8") as f:
        p = json.load(f)
    lim = CAP[mode]
    ax.axvspan(0, lim, color=COL[mode], alpha=0.10, lw=0)
    ax.axvspan(lim, 530, color="#999", alpha=0.10, lw=0)
    if mode == "silent":
        ax.axvspan(50, 65, color=BAD, alpha=0.18, lw=0)
    ax.axvline(lim, color="#444", ls="--", lw=1.2)
    clipped = []
    for i, (sk, ak, name) in enumerate(reversed(ROLES)):
        v, a = float(p[sk]), int(float(p[ak]))
        diag = min(v * 1.414, lim)
        ax.plot([v], [i], "o", color="#222", ms=8, zorder=3)
        ax.plot([diag], [i], "D", mfc="white", mec="#222", ms=7, zorder=3)
        ax.plot([v, diag], [i, i], color="#999", lw=1, zorder=2)
        ax.text(v - 6, i + 0.28, "%d" % v, ha="right", fontsize=9, color="#222")
        ax.text(max(diag, v) + 8, i, "acel. %d" % a, va="center", fontsize=8.5, color="#555",
                bbox=dict(fc="white", ec="none", alpha=0.75, pad=1.5), zorder=4)
        if v * 1.414 > lim + 1:
            clipped.append(name.lower())
    ax.set_yticks(range(len(ROLES)))
    ax.set_yticklabels([r[2] for r in reversed(ROLES)])
    ax.set_ylim(-0.7, len(ROLES) - 0.3)
    ax.set_xlim(0, 540)
    ax.set_title(title, fontsize=10.5, loc="left")
    ax.grid(axis="x", alpha=0.3)
    if clipped:
        ax.text(535, len(ROLES) - 0.45, "en diagonal, el tope recorta: %s" % ", ".join(reversed(clipped)),
                fontsize=8.5, color="#444", ha="right", va="top")
axes[-1].set_xlabel("Velocidad (mm/s)")
fig.legend(handles=[Line2D([], [], marker="o", ls="", color="#222", label="velocidad del cabezal en X o Y (= la del motor)"),
                    Line2D([], [], marker="D", ls="", mfc="white", mec="#222", label="motor más rápido en una diagonal de 45° (×1,41, con el tope)"),
                    Patch(color=COL["silent"], alpha=0.25, label="rango de stealthChop"),
                    Patch(color=COL["strong"], alpha=0.25, label="rango de spreadCycle"),
                    Patch(color=BAD, alpha=0.3, label="resonancia de stealthChop (50–65)"),
                    Patch(color="#999", alpha=0.25, label="por encima del tope del modo")],
           loc="lower center", ncol=3, fontsize=8.5)
fig.suptitle("Cómo usa cada perfil las velocidades (aceleración en mm/s² junto a cada punto)", y=0.995)
fig.tight_layout(rect=(0, 0.07, 1, 0.98))
save(fig, "perfiles.png")
print("charts written in", report.OUT)
