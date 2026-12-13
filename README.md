# Hacedor

`hacedor` is a version-control repository designed to track configuration files, G-code scripts, and custom macros for a 3D printer running **RepRapFirmware (RRF)**. It provides a history of firmware settings, motor configurations, homing scripts, and custom print routines.

Hardware: Duet 3 Mini 5+ (RRF 3.7, SBC mode), CoreXY with four Z motors, Dragonburner on StealthChanger with a Fly-SHT36 Max V3 toolboard, TAP and eddy current probe. Full description (in Spanish): [sys/ARQUITECTURA.md](sys/ARQUITECTURA.md).

---

## 📂 Repository Structure

The configuration files are organized in directories matching the structure required by RepRapFirmware:

```text
hacedor/
├── sys/                     # RepRapFirmware system files
│   ├── config.g             # Main printer configuration
│   ├── config-override.g    # Values saved with M500 P31 (probe offsets, heater models)
│   ├── daemon.g             # Background loop: Raspberry Pi temperature control of the board/Pi fan
│   ├── bed.g                # G32: heat, quad gantry leveling, mesh
│   ├── truelevel.g          # Quad Z motor leveling (eddy probe, with per-corner corrections)
│   ├── truelevel_tap.g      # Same leveling with TAP (reference and fallback)
│   ├── mesh.g               # G29: calibrate the eddy probe against TAP and scan the bed
│   ├── homeall.g / homex.g / homey.g / homez.g
│   ├── stop.g               # Job end: park, heaters off, LEDs, motors back to the silent default
│   ├── pause.g / resume.g   # Park and return to the paused position
│   ├── tpost0.g
│   ├── filaments.csv        # Filament loaded in each extruder
│   └── lib/                 # Helper macros called by the files above (not shown in DWC)
│       ├── print_start.g    # Slicer start: apply filament profile, heat, home, level, purge
│       ├── print_motors.g   # Slicer start: X/Y motor mode of this print (strong only for Rapido, silent only otherwise)
│       ├── cal_*.g          # Speed, acceleration, jerk and noise tests with lost step checks
│       ├── led.g            # All LED states (heating, printing, done, error...)
│       ├── breathe.g        # Heat-wait with pulsing LEDs and safety timeout
│       ├── filament_load.g / filament_unload.g
│       └── filament_sensor.g
├── filaments/               # Per-filament files used by DWC's Load/Unload and print_start
│   └── ABS/ PETG/ PLA/ TPU/ # config.g (pressure advance), load.g, unload.g
├── macros/                  # Macros shown in DWC (LEDs, filament sensor, probe offset...)
│   ├── Motors/              # X/Y motor mode: silent only (default), strong only, automatic (experiments only)
│   └── Calibration/         # Resonance and speed/acceleration tests (they move the head)
└── orca/                    # OrcaSlicer custom G-code: start, end, layer change, pause (see orca/README.md)
```

---

## ⚙️ Core Configuration Files Details

### 1. `sys/config.g`
The main configuration script executed when the printer starts up. It defines:
* Board settings and networking protocols.
* Kinematics and axis limits.
* Stepper motor parameters (direction, steps-per-mm, current, speeds).
* Endstop sensors, TAP and eddy probe setup, skew and bed mesh parameters.
* Heater, thermistor, and cooling fan profiles.
* Tool definitions (extruder mapping).

### 2. `sys/bed.g`
Triggered via the `G32` command. It levels the gantry with the four Z motors and then scans the bed mesh.

### 3. Homing Scripts (`homex.g`, `homey.g`, `homez.g`, `homeall.g`)
Define the movements, endstop triggers, and Z-probe behaviors to safely reference each axis coordinate system.

### 4. Pause & Resume (`pause.g`, `resume.g`)
* **`pause.g`**: Retracts filament, lifts the print head, and parks the nozzle in a safe position to prevent melting the model.
* **`resume.g`**: Restores the print temperature, moves back to the last coordinate and primes the extruder.

---

## 🚀 How to Apply Configs

To deploy these configurations to your printer:
1. Access your Duet Web Control (DWC) interface via your browser.
2. Navigate to **Files** > **System** tab.
3. Upload the files from `sys/` (including `sys/lib/`), `filaments/` and `macros/` to the matching folders.
4. Restart the firmware (`M999`) to apply the changes.

Alternatively, for offline setup, copy the files directly onto the printer's SD card under the `/sys` directory.

---

## 🔒 Not tracked

* `sys/SBCC_Config.json`: contains the SBC's API key.
* `sys/dwc-cache.json`, `sys/log.log`, `sys/heightmap.csv`, `sys/accelerometer/`: machine-generated data.

---

## 📄 License
This repository is open-source and licensed under the [MIT License](https://choosealicense.com/licenses/mit/).
