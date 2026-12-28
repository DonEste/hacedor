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
│   ├── daemon.g             # Background loop: status lights, and Raspberry Pi cooling every 15 s
│   ├── M1150.g              # Custom M1150 command: status lights by hand, per toolhead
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
│       ├── led.g            # Macros tell the status lights what they are doing
│       ├── led_init.g       # State variables of the status lights (run by config.g)
│       ├── pi_fan.g         # Raspberry Pi cooling with the board fan
│       ├── breathe.g        # Heat-wait with a safety timeout
│       ├── filament_load.g / filament_unload.g
│       └── filament_sensor.g
├── filaments/               # Per-filament files used by DWC's Load/Unload and print_start
│   └── ABS/ PETG/ PLA/ TPU/ # config.g (pressure advance), load.g, unload.g
├── macros/                  # Macros shown in DWC (LEDs on/off/demo/test, filament sensor, probe offset...)
│   ├── Motors/              # X/Y motor mode: silent only (default), strong only, automatic (experiments only)
│   └── Calibration/         # Resonance and speed/acceleration tests (they move the head)
├── calibration/             # Why the speeds, accelerations and motor modes are what they are: report, data, tools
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

## 💡 Status lights

Each toolhead has 3 RGBW Neopixels: **LEDs 1 and 2 light the nozzle, LED 3 is the logo**. They are white from
power-on and then show what the printer is doing. The logo is **dimmed while white** (it faces your eyes) and full
brightness with any color.

| Situation | Nozzle | Logo |
|---|---|---|
| Idle, print start and layer 1 | full white | dim white |
| Layer 2 | full white | red |
| Layer 3 onwards | red | red |
| Heating (outside the print layers) | breathing orange, off to full and back | breathing orange |
| Temperature reached (20 s), print finished (10 min) | green | green |
| Homing | cyan | cyan |
| Gantry levelling and bed mesh | blue | blue |
| Calibration (PID, resonance, limits, eddy coil) | magenta | magenta |
| Paper test | white | magenta |
| Filament load / unload | white | amber |
| Needs you: paused or a message box | white | blinking amber |
| Fault: heater, aborted print, error | blinking red | blinking red |

* **By hand, per toolhead like heaters and fans:** `M1150 S"off" T1`, `M1150 S"red"`, `M1150 S"auto"`, `M1150` (report).
  Macros: **LEDs On / Off / Demo / Color Test**.
* **How it works:** `sys/daemon.g` watches the object model and is the only painter; macros just announce what they are
  doing through `sys/lib/led.g`. The layer comes from the `;LAYER_CHANGE` comments of the sliced file.
* **Settings:** brightness, the dimmed logo white (`ledLogoWhite`), layer numbers and the green time are globals in `sys/config.g`; colors are the `nozzle` and
  `logo` tables in `daemon.g`.
* **Breathing:** about 3.5 s per cycle, on a perceptual (CIE 1931) curve, because the LEDs dim linearly and eyes do not.
* **Cost (SBC mode, Pi 3B+):** about 3 % of one core when idle, 32 to 40 % while breathing.
  A change shows within 1.5 s, or within one breath while heating. Motion is not paused.
* **Second toolhead:** uncomment the `M950 E1` line in `config.g`, set `ledStripOfTool = {0, 1}` and wait for the third
  CAN board at startup. Details (in Spanish) in [sys/ARQUITECTURA.md](sys/ARQUITECTURA.md), section 8.

---

## 🎯 Calibration

Why the printer is set the way it is, with the method, the measurements and a spreadsheet:
**[calibration/](calibration/README.md)** (in Spanish).

| X/Y motors | Silencioso and Normal | Rapido |
|---|---|---|
| Driver mode (never switches while moving) | stealthChop | spreadCycle |
| Max speed per motor | 170 mm/s | 400 mm/s |
| Max acceleration | 12000 mm/s² | 12000 mm/s² |

Measured with 1300 mA on X/Y; a different motor current has to be tested again.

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
* The calibration audio and run logs (about 800 MB); the measurements taken from them are in `calibration/datos/`.

---

## 📄 License
This repository is open-source and licensed under the [MIT License](https://choosealicense.com/licenses/mit/).
