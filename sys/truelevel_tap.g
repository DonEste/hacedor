; truelevel_tap.g - previous TAP levelling, kept as fallback and test reference
; truelevel.g
; called to level the gantry using the quad Z motors (probe K0 = TAP)
;
; TAP triggers below the bed zero (negative trigger height), and M558 H is counted from the trigger
; point. So the dive height is computed as: wanted clearance above the bed - trigger height.

M98 P"/sys/lib/led.g" S"homing"    ; Set LEDs to Cyan/Homing status

; Only home if axes are not already homed
if !move.axes[0].homed || !move.axes[1].homed || !move.axes[2].homed
    G28

G90
G1 Z10 F600                        ; start well above the bed

; Loop up to 3 times to level the gantry
while iterations < 3
    ; clearance above the bed: first pass 5 mm (the gantry may be out), second 2 mm, then 1 mm
    M558 K0 H{(iterations == 0 ? 5 : (iterations == 1 ? 2 : 1)) - sensors.probes[0].triggerHeight}

    G30 P0 X270 Y270 Z-99999  ; Probe Rear-Right (Motor 0)
    if result != 0
        abort "Gantry levelling stopped: probing failed at rear-right"
    G30 P1 X30 Y270 Z-99999   ; Probe Rear-Left (Motor 1)
    if result != 0
        abort "Gantry levelling stopped: probing failed at rear-left"
    G30 P2 X270 Y30 Z-99999   ; Probe Front-Right (Motor 2)
    if result != 0
        abort "Gantry levelling stopped: probing failed at front-right"
    G30 P3 X30 Y30 Z-99999 S4 ; Probe Front-Left (Motor 3) and calibrate Z motors
    if result != 0
        abort "Gantry levelling stopped: probing or motor adjustment failed"

    ; If the gantry was already level on this pass, stop early
    if move.calibration.initial.deviation < 0.02
        break

G1 Z10 F600
M558 K0 H{5 - sensors.probes[0].triggerHeight}      ; normal dive height: 5 mm above the bed
M98 P"/sys/lib/led.g" S"done"      ; Leveling completed - show green
M98 P"/sys/lib/led.g" S"standby"   ; Restore LEDs to Standby status
