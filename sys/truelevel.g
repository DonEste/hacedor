; truelevel.g
; levels the gantry with the quad Z motors, using the eddy probe (K1): no contact at the corners.
; TAP (K0) only touches the bed centre (G28) to set the Z zero.
;
; The eddy probe reads each corner slightly differently from TAP. The H values below remove that
; (H = eddy reading - TAP reading, measured 2026-12-08 with the bed at 60 C).
; To measure them again: macro "Probe Offset/Eddy Levelling Test". Fallback: truelevel_tap.g

M98 P"/sys/lib/led.g" S"leveling"
G29 S2                                   ; mesh compensation off
G28                                      ; fresh home, Z zero with TAP at the centre

; calibrate the eddy probe on that zero (it drifts with temperature)
G90
G1 Z6 F600
G1 X{150 - sensors.probes[1].offsets[0]} Y{150 - sensors.probes[1].offsets[1]} F8000
M558.1 K1 S0.8
if result != 0
    abort "Gantry levelling stopped: eddy probe calibration failed"

while iterations < 3
    ; start 5 mm above the 4 mm trigger on the first pass (the gantry may be out), then 1.5 mm
    M558 K1 H{iterations == 0 ? 5 : 1.5} F300:300:11400
    G1 Z{iterations == 0 ? 9 : 5.5} F600

    G30 K1 P0 X270 Y270 Z-99999 H-0.107
    if result != 0
        abort "Gantry levelling stopped: probing failed at rear-right"
    G30 K1 P1 X30 Y270 Z-99999 H-0.035
    if result != 0
        abort "Gantry levelling stopped: probing failed at rear-left"
    G30 K1 P2 X270 Y30 Z-99999 H-0.122
    if result != 0
        abort "Gantry levelling stopped: probing failed at front-right"
    G30 K1 P3 X30 Y30 Z-99999 H-0.026 S4
    if result != 0
        abort "Gantry levelling stopped: probing failed at front-left"

    ; stop early if the gantry was already level on this pass
    if move.calibration.initial.deviation < 0.02
        break

M558 K1 H5 F300:300:11400
G1 Z10 F600
M98 P"/sys/lib/led.g" S"done"
M98 P"/sys/lib/led.g" S"standby"
