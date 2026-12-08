; sys/lib/print_start.g
; Requires B (Bed Temperature) and H (Hotend Temperature) parameters
; Optional F = filament name (e.g. F"PETG"): applies /filaments/<name>/config.g (pressure advance)
; Optional S = bed soak in seconds (default: 300 for beds of 90 C or more, otherwise 0)
; Example: M98 P"/sys/lib/print_start.g" B60 H210 F"PETG"   (slicer start G-code)

; ── Phase 1: Heating ──────────────────────────────────────────────
M98 P"/sys/lib/led.g" S"heating"       ; LEDs: Orange (heating)
M83                               ; Relative extruder moves

; Apply the filament profile named by the slicer (pressure advance) so it never depends on what was last loaded
if exists(param.F)
    var fpath = "/filaments/" ^ param.F ^ "/config.g"
    if fileexists(var.fpath)
        M98 P{var.fpath}
    else
        echo "print_start: no folder for filament " ^ param.F ^ ", keeping the current pressure advance"

; Heat bed (blocks until target)
M140 S{param.B}
M190 S{param.B}

; Let a hot bed and frame settle before probing
var soak = exists(param.S) ? param.S : (param.B >= 90 ? 300 : 0)
if var.soak > 0
    echo "print_start: soaking the bed for " ^ var.soak ^ " s"
    G4 S{var.soak}

; Pre-heat nozzle to 140°C for leveling (prevents oozing on bed probes)
M104 S140
M116 H1 S5                        ; Wait for it: TAP probes with a warm, not oozing, nozzle

; ── Phase 2: Homing & Leveling ────────────────────────────────────
G28                               ; always start from a fresh home
G32                               ; quad gantry level + mesh bed compensation
M400                              ; Ensure all probing moves complete

; ── Phase 3: Final Heat ───────────────────────────────────────────
M98 P"/sys/lib/led.g" S"heating"       ; LEDs: Orange (heating)
var targetTemp = {param.H}
M104 S{var.targetTemp}             ; Start heating (non-blocking)
G1 X0 Y0 Z2 F2000                ; Park at front-left corner

; Pulse the LEDs while heating (rise step 5, fall step 5, 10 ms between steps)
M98 P"/sys/lib/breathe.g" T{var.targetTemp} U5 D5 W10

M109 S{var.targetTemp}             ; Final block wait
M400                              ; Ensure temp is stable

; ── Phase 4: Purge & Prime ────────────────────────────────────────
; Enable filament sensor before printing
M98 P"/sys/lib/filament_sensor.g" S1

G1 X10 Y0 Z0.3 F1000             ; move to the purge start position
M83                               ; the E values below are relative amounts
G1 Z0.2 E8 F300                   ; purge blob
G1 Y60 E4 F1000                   ; intro line 1
G1 Y100 E3 F1000                  ; intro line 2
G92 E0                            ; reset extruder position

; ── Phase 5: Start Printing ───────────────────────────────────────
M98 P"/sys/lib/led.g" S"printing"      ; LEDs: Red logo + White nozzle