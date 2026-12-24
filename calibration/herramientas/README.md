# Herramientas de calibración

Para qué es cada una. El método está en [../METODOLOGIA.md](../METODOLOGIA.md).

| Script | Qué hace | Necesita |
|---|---|---|
| `mic_cycle.py` | Mueve la impresora, graba, comprueba pasos y agrega a `../datos/measurements.csv` | La impresora, micrófono, `numpy`, `ffmpeg` |
| `watchdog.py` | Lo usa `mic_cycle.py`: vigila ruido, temperatura y el registro del firmware | SSH a la Raspberry |
| `report.py` | Genera `../Hacedor_calibracion.xlsx` | `openpyxl`, `matplotlib` |
| `graficas.py` | Genera las gráficas de ruido, límites y perfiles | `matplotlib` |
| `hf_analysis.py`, `hf_summary.py` | Análisis del pitido agudo | El audio grabado (no está en el repositorio) |
| `graficas_plan.py` | Gráficas del análisis de modos | El audio grabado |

Para rehacer la planilla y las gráficas desde los datos:

```powershell
python graficas.py
```

```powershell
python report.py
```

## Antes de usar `mic_cycle.py`

- **Mueve la impresora sola.** Cama vacía, sin impresión y sin calentadores encendidos, y alguien cerca. Ante una falla
  grave `watchdog.py` manda `M112` y reinicia la placa.
- Configurar por variables de entorno: `HACEDOR_URL` (por defecto `http://hacedor.local`), `HACEDOR_SSH`
  (`usuario@equipo`), `HACEDOR_SSH_KEY` y `HACEDOR_MIC` (nombre del micrófono para `ffmpeg`; está hecho para Windows).
- Al terminar restaura los valores escritos al principio de `mic_cycle.py` (`NORMAL`, `CURRENT`, 170 mm/s, 12000,
  1300 mA). Si la impresora usa otros, cámbialos antes.

```powershell
python mic_cycle.py check
```

```powershell
python mic_cycle.py try --mode silent --speeds 170 --accels 12000 --jerks 540 --current 1000
```

El audio (unos 800 MB) y los registros de las tandas no se publican.
