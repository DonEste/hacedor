"""Builds ../Hacedor_calibracion.xlsx from the measurements in ../datos, the OrcaSlicer profiles in
../../orca/process and the charts in ../graficas (run graficas.py first).

  python report.py        needs openpyxl

The other scripts in this folder import load() and speed_map() from here."""
import collections
import csv
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                   # calibration/
DATA = os.path.join(ROOT, "datos")
OUT = os.path.join(ROOT, "graficas")
BOOK = os.path.join(ROOT, "Hacedor_calibracion.xlsx")
ORCA = os.path.join(ROOT, "..", "orca", "process")
MODE = {"silent": "Silencioso", "strong": "Fuerte", "auto": "Automático (descartado)"}
CHOSEN = "2.2.5.0"                 # spreadCycle chopper that was adopted
NOISY = ("20261208-234539-noise",)   # recorded with ambient noise (everything 6-8 dB up, same vibration); redone later
PATTERN = {"X": "X", "Y": "Y", "diag": "Diagonal"}

# (what, value, how we know, why). Keep in step with sys/config.g, macros/Motors and orca/process.
VALUES = [
    ("Modo de los motores X/Y: Silencioso y Normal", "stealthChop fijo", "Probado",
     "Silencioso y sin cambios de modo en movimiento."),
    ("Modo de los motores X/Y: Rapido", "spreadCycle fijo", "Probado", "Permite pasar de 170 mm/s; suena fuerte."),
    ("Velocidad máxima por motor: silencioso", "170 mm/s", "Medido",
     "A 180 +9 dB, a 190 +14 dB y 1,2 g, a 210 +27 dB y 2,4 g."),
    ("Velocidad máxima por motor: fuerte", "400 mm/s", "Probado hasta 450", "Margen de un 11 % bajo lo probado."),
    ("Aceleración máxima (M201)", "12000 mm/s²", "Probado hasta 15000",
     "15000 fue el tope de la prueba, no el límite de los motores; se deja 80 %."),
    ("Aceleración por defecto: impresión / viaje (M204)", "5500 / 8000 mm/s²", "Elegido",
     "Cada perfil de Orca pide la suya (2000 a 8000). Sobre unos 5000 se estima que las esquinas se redondean."),
    ("Jerk X/Y (M566)", "9 mm/s", "Probado hasta 30", "Más alto hace ruido en las esquinas; bajar a 5 o 6 está pendiente."),
    ("Corriente X/Y (M906)", "1300 mA", "Probado", "A 700 mA se perdieron pasos y el ruido no bajó. Ver hoja Corriente."),
    ("Chopper en spreadCycle (toff:tblank:hstart:hend)", "2:2:5:0", "Medido", "Alrededor de 1 dB más callado que el de fábrica."),
    ("Input shaping (M593)", "mzv 40 Hz", "Medido", "Y resuena a 39 Hz. Falta repetirlo con los modos fijos."),
    ("Extrusor: pasos por mm (M92)", "558", "Medido", "Prueba de 100 mm, 2026-12-07."),
    ("Extrusor: corriente / jerk", "650 mA / 15 mm/s", "Elegido",
     "Con 2,5 mm/s de jerk y pressure advance la aceleración al imprimir quedaba en unos 1200 mm/s²."),
    ("Compensación de escuadra (M556)", "X -0,25  Y -0,402  Z -0,15", "Medido", "Igual para todos los filamentos."),
    ("PETG: temperatura / flujo / pressure advance", "245-240 °C / 0,97 / 0,05", "Medido 2026-12-08", "Retracción 0,3 mm."),
    ("ABS: temperatura / cama / flujo", "250 °C / 115 °C / 0,96", "Perfil de Orca", "Pressure advance pendiente."),
]


def verdict(text):
    base, _, phase = text.partition(" ")
    out = {"ok": "pasa", "LOST": "PIERDE PASOS", "-": ""}[base]
    return out + (" (aviso de fase del driver)" if phase else "")


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load():
    with open(os.path.join(DATA, "measurements.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("speed", "accel", "jerk", "level", "peak", "tone", "vib", "vibx", "viby", "vibz", "vibtone",
                  "top", "topacc", "dx", "dy", "current", "tpwm"):
            r[k] = num(r.get(k))
        r["chopper"] = r["run"].split("-ch")[1] if "-ch" in r["run"] else ""
    return rows


def quiet_level(rows, mode="silent"):
    return statistics.median(r["level"] for r in rows if r["kind"] == "still" and r["mode"] == mode)


def speed_map(rows, ref):
    """(mode, speed, pattern) -> noise over the quiet printer (dB) and vibration (g).
    silent: factory chopper. strong: the adopted chopper where measured, the factory one elsewhere.
    auto: the discarded automatic mode (silent below the switch, strong above)."""
    g = collections.defaultdict(list)
    for r in rows:
        if r["kind"] != "noise" or r["current"] not in (1300, None) or r["run"].startswith(NOISY):
            continue
        if r["tpwm"] == 94 and r["chopper"] == CHOSEN:
            key, rank = "auto", 1
        elif r["tpwm"] in (0, None) and r["mode"] == "strong" and r["chopper"] in ("", CHOSEN):
            key, rank = "strong", 1 if r["chopper"] == CHOSEN else 0
        elif r["tpwm"] in (0, None) and r["mode"] == "silent" and not r["chopper"]:
            key, rank = "silent", 1
        else:
            continue
        g[(key, int(r["speed"]), r["pattern"])].append((rank, r))
    out = {}
    for k, found in g.items():
        best = max(rank for rank, _ in found)
        v = [r for rank, r in found if rank == best]
        vib = [x["vib"] for x in v if x["vib"] is not None]
        out[k] = {"db": round(statistics.mean(x["level"] for x in v) - ref, 1),
                  "g": round(statistics.mean(vib) / 1000, 2) if vib else None,
                  "tone": int(v[-1]["tone"]), "vtone": v[-1]["vibtone"], "n": len(v)}
    return out


def profile_rows():
    keys = [("outer_wall_speed", "Pared exterior (mm/s)"), ("inner_wall_speed", "Pared interior"),
            ("internal_solid_infill_speed", "Relleno sólido"), ("sparse_infill_speed", "Relleno"),
            ("top_surface_speed", "Superficie superior"), ("support_speed", "Soportes"),
            ("gap_infill_speed", "Huecos"), ("travel_speed", "Viaje"), ("initial_layer_speed", "Primera capa"),
            ("initial_layer_infill_speed", "Primera capa, relleno"),
            ("outer_wall_acceleration", "Aceleración pared exterior (mm/s²)"),
            ("inner_wall_acceleration", "Aceleración pared interior"),
            ("top_surface_acceleration", "Aceleración superficie superior"),
            ("default_acceleration", "Aceleración general"), ("travel_acceleration", "Aceleración de viaje"),
            ("initial_layer_acceleration", "Aceleración primera capa")]
    profiles = []
    for name in ("Silencioso", "Normal.4", "Rapido"):
        with open(os.path.join(ORCA, name + ".json"), encoding="utf-8") as f:
            profiles.append(json.load(f))
    out = []
    for key, label in keys:
        row = [label]
        for p in profiles:
            v = p.get(key)
            v = v[0] if isinstance(v, list) else v
            row.append(num(v) if num(v) is not None else v)
        out.append(row)
    return out


def main():
    import openpyxl
    from openpyxl.drawing.image import Image
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    def sheet(title, header, data, widths=None, note=None, wrap=False):
        ws = wb.create_sheet(title)
        start = 1
        if note:
            ws.cell(1, 1, note).font = Font(italic=True)
            start = 3
        for c, h in enumerate(header, 1):
            cell = ws.cell(start, c, h)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="305496")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[get_column_letter(c)].width = (widths or {}).get(c, 14)
        for i, row in enumerate(data, start + 1):
            for c, v in enumerate(row, 1):
                cell = ws.cell(i, c, v)
                if wrap:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = ws.cell(start + 1, 2)
        if data:
            ws.auto_filter.ref = "A%d:%s%d" % (start, get_column_letter(len(header)), start + len(data))
        return ws

    rows = load()
    ref = quiet_level(rows)
    m = speed_map(rows, ref)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    sheet("Valores actuales", ["Qué", "Valor", "Cómo se sabe", "Por qué"], VALUES, {1: 50, 2: 28, 3: 20, 4: 90},
          note="Configuración del repositorio. Medido con 1300 mA en X/Y; con otra corriente hay que volver a probar.", wrap=True)
    sheet("Perfiles de Orca", ["Ajuste", "Silencioso", "Normal", "Rapido"], profile_rows(), {1: 38},
          note="Velocidades de cabezal. En una diagonal de 45° un motor va a 1,41 veces esa velocidad.")

    speeds = sorted({s for (_, s, _) in m})
    header, columns = ["Velocidad de motor (mm/s)"], [(md, p) for md in ("silent", "strong", "auto") for p in ("X", "Y")]
    for mode, p in columns:
        header += ["%s %s ruido (dB)" % (MODE[mode], PATTERN[p]), "%s %s vibración (g)" % (MODE[mode], PATTERN[p])]
    table = []
    for s in speeds:
        row = [s]
        for mode, p in columns:
            v = m.get((mode, s, p))
            row += [v["db"], v["g"]] if v else [None, None]
        table.append(row)
    ws = sheet("Ruido por velocidad", header, table,
               note="dB sobre la impresora quieta en silencioso (+10 dB es más o menos el doble de fuerte). Amarillo: regular. Rojo: malo.")
    for r in ws.iter_rows(min_row=4):
        for cell in r[1:]:
            if cell.value is None:
                continue
            bad, mid = (18, 11) if "ruido" in ws.cell(3, cell.column).value else (0.7, 0.4)
            if cell.value >= bad:
                cell.fill = PatternFill("solid", fgColor="F4B6B6")
            elif cell.value >= mid:
                cell.fill = PatternFill("solid", fgColor="FFE699")

    resonances = [[MODE[mode], s, PATTERN[p], v["db"], v["g"], v["tone"], v["vtone"]]
                  for (mode, s, p), v in sorted(m.items()) if v["db"] >= 15 or (v["g"] or 0) >= 0.6]
    sheet("Resonancias", ["Modo", "Velocidad (mm/s)", "Dirección", "Ruido (dB)", "Vibración (g)",
                          "Tono principal (Hz)", "Vibración principal (Hz)"], resonances, {1: 24},
          note="Puntos con ruido de +15 dB o más, o vibración de 0,6 g o más. El acelerómetro mide hasta 400 Hz.")

    limits = []
    for r in rows:
        if r["kind"] not in ("try", "long"):
            continue
        mode = "Automático, umbral V%d" % r["tpwm"] if r["tpwm"] else MODE[r["mode"]]
        limits.append([r["run"][9:15], mode, {"try": "búsqueda", "long": "prueba larga"}[r["kind"]], PATTERN[r["pattern"]],
                       r["speed"], r["accel"], r["jerk"] / 60.0, r["current"], r["chopper"] or "3.0.5.0", r["top"], r["topacc"],
                       round(r["level"] - ref, 1), r["dx"], r["dy"], verdict(r["result"])])
    sheet("Límites", ["Hora", "Modo", "Tipo", "Dirección", "Velocidad (mm/s)", "Aceleración (mm/s²)", "Jerk (mm/s)",
                      "Corriente (mA)", "Chopper", "Velocidad real", "Aceleración real", "Ruido (dB)", "Desvío X (mm)",
                      "Desvío Y (mm)", "Resultado"], limits, {2: 24, 15: 30},
          note="Pasos perdidos el 2026-12-08: se pierde un paso si un final de carrera se desvía más de 0,15 mm.")

    tuning = [[r["chopper"] or "3.0.5.0", int(r["speed"]), PATTERN.get(r["pattern"], "quieta"), round(r["level"] - ref, 1),
               round(r["vib"] / 1000, 2) if r["vib"] is not None else None, r["tone"]]
              for r in rows if r["mode"] == "strong" and r["kind"] in ("noise", "still") and (r["chopper"] or r["run"] in {
                  x["run"] for x in rows if x["kind"] == "noise" and x["pattern"] == "Y"})]
    sheet("Ajuste modo fuerte", ["Chopper (toff.tblank.hstart.hend)", "Velocidad (mm/s)", "Dirección", "Ruido (dB)",
                                 "Vibración (g)", "Tono (Hz)"], tuning, {1: 34})

    with open(os.path.join(DATA, "hf_summary.json"), encoding="utf-8") as f:
        hf = json.load(f)
    groups = collections.defaultdict(list)
    for r in hf:
        mode = "Automático, umbral V%d" % r["tpwm"] if r["tpwm"] else MODE[r["mode"]]
        groups[(mode, r["chopper"], int(r["speed"]))].append(r["gain"])
    sheet("Ruido agudo", ["Modo", "Chopper", "Velocidad (mm/s)", "Grabaciones", "0,5-2 kHz", "2-4 kHz", "4-8 kHz",
                          "8-12 kHz", "12-16 kHz", "16-20 kHz", "20-23 kHz"],
          [list(k) + [len(v)] + [round(statistics.mean(c), 1) for c in zip(*v)] for k, v in sorted(groups.items())], {1: 24},
          note="dB por banda sobre la propia impresora quieta en esa tanda (en spreadCycle quieta ya pita).")

    with open(os.path.join(DATA, "corriente_reducida.csv"), encoding="utf-8") as f:
        current = list(csv.reader(f))
    sheet("Corriente", ["Ajuste", "Corriente X/Y (mA)", "Aceleración (mm/s²)", "Jerk (mm/s)", "Ruido quieta (dBA)",
                        "Ruido 30 mm/s", "Ruido 90 mm/s", "Ruido 190 mm/s", "Vibración al frenar X (g)",
                        "Vibración al frenar Y (g)", "Desvío X (mm)", "Desvío Y (mm)"],
          [[r[0]] + [num(v) for v in r[1:]] for r in current[1:]], {1: 36},
          note="Prueba del 2026-12-08 en stealthChop. Ruido relativo: más negativo es más callado; el micrófono repite con unos 3 dB de diferencia.")

    sheet("Todas las mediciones", list(rows[0].keys()), [list(r.values()) for r in rows], {1: 28})
    ws = wb.create_sheet("Gráficas")
    pos = 1
    for name in ("ruido_vibracion", "limites", "perfiles", "cambios_de_modo", "ruido_agudo", "tiempos_por_perfil"):
        ws.add_image(Image(os.path.join(OUT, name + ".png")), "A%d" % pos)
        pos += 48
    wb.save(BOOK)
    print("written:", BOOK, "-", len(rows), "measurements,", len(m), "speed points")


if __name__ == "__main__":
    main()
