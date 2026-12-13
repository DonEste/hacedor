# OrcaSlicer custom G-code

The custom G-code blocks of the OrcaSlicer printer profile **Hacedor** (OrcaSlicer 2.4), one file per field.

| File | Orca field (Printer settings → Machine G-code) | What it does |
|---|---|---|
| `machine_start.gcode` | Machine start G-code | Calls `/sys/lib/print_start.g` with the bed temperature (`B`), nozzle temperature (`H`) and filament type (`F`). The macro heats, homes, levels, applies the filament profile and purges. Then calls `/sys/lib/print_motors.g` with `S2` when the process name contains `Rapido` (X/Y motors in spreadCycle for the whole print) and `S1` otherwise (stealthChop for the whole print, up to 170 mm/s per motor). The motor mode never changes while moving. |
| `machine_end.gcode` | Machine end G-code | `M0`, which runs `sys/stop.g` on the printer. |
| `before_layer_change.gcode` | Before layer change G-code | Resets the extruder position; on the first layer switches the LED bar off (`led.g` `"printing"`). The toolhead light colors by layer are decided by the printer itself. |
| `layer_change.gcode` | Layer change G-code | Marker comment only (inherited from Orca's MyRRF preset). |
| `pause.gcode` | Pause G-code | `M226`, which runs `sys/pause.g`. |
| `filament_start.gcode` / `filament_end.gcode` | Filament settings → Advanced | Orca's default comments, the same for every filament. |

Fields that are empty in this profile, so not saved here: change filament, time-lapse, printing by object, template custom G-code, extrusion-role change, wrapping detection, file start.

The first two comment lines of each file are a header added for this backup. When restoring, paste the text below them into the matching Orca field (keeping the header is harmless; it is only comments).

`[...]` and `{...}` are Orca placeholders and conditions, filled in when slicing. `F"[filament_type]"` must match a folder name under `/filaments` on the printer (ABS, PETG, PLA, TPU).

## Printer profile limits

Machine limits of the **Hacedor** printer profile (they are written into every sliced file and override `config.g`): X/Y speed 400 mm/s, acceleration 12000 mm/s², jerk 9 mm/s. Files sliced with older limits have to be sliced again.

## Speed profiles (`process/`)

The three process presets of the printer: **Silencioso** and **Normal.4** (the X/Y motors stay in stealthChop for the whole print, with the speeds kept under 170 mm/s per motor) and **Rapido** (spreadCycle for the whole print, up to 400 mm/s). The motor mode follows the process name, see `machine_start.gcode`. Their values are described in [sys/ARQUITECTURA.md](../sys/ARQUITECTURA.md). They inherit `0.20mm Standard @MyRRF`.

Files sliced before 2026-12-11 call `print_motors.g` with `S0` or `S1`, which now means silent mode capped at 170 mm/s: slice them again.

To restore them, close OrcaSlicer and copy the `.json` files to `%APPDATA%\OrcaSlicer\user\default\process`.
