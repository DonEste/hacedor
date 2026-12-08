; homez.g
; called to home the Z axis
;

; TAP touches the bed with the nozzle: refuse to do that with a hot (oozing) nozzle
if heat.heaters[1].current > 180
    abort "Z homing stopped: nozzle above 180 C. Let it cool (about 150 C) and home again."

M98 P"/sys/lib/led.g" S"homing"             ; Set LEDs to Cyan/Homing status

; increase Z
G91                                    ; relative positioning
G1 H2 Z10                              ; move Z relative to current position to avoid dragging nozzle over the bed
G90                                    ; absolute positioning

; home Z
var xCenter = move.compensation.probeGrid.mins[0] + (move.compensation.probeGrid.maxs[0] - move.compensation.probeGrid.mins[0]) / 2 - sensors.probes[0].offsets[0]
var yCenter = move.compensation.probeGrid.mins[1] + (move.compensation.probeGrid.maxs[1] - move.compensation.probeGrid.mins[1]) / 2 - sensors.probes[0].offsets[1]
G1 X{var.xCenter} Y{var.yCenter} F6000 ; go to bed centre
M558 K0 H{5 - sensors.probes[0].triggerHeight}   ; dive from 5 mm above the bed (TAP triggers below zero)
G30 K0                                  ; touch the bed with TAP (probe K0)

M98 P"/sys/lib/led.g" S"standby"            ; Restore LEDs to Standby status