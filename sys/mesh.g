; mesh.g - run by G29 (and by bed.g / G32)
; 1. TAP (probe K0) sets the Z zero at the bed centre
; 2. the eddy probe (K1) is calibrated against that zero, at the same spot (it drifts with temperature)
; 3. the eddy probe scans the mesh

G29 S2                                   ; mesh compensation off

if !move.axes[0].homed || !move.axes[1].homed
    G28                                  ; homes everything, Z with TAP
else
    G28 Z                                ; fresh Z zero with TAP

M98 P"/sys/lib/led.g" S"meshing"

; put the eddy coil over the point TAP just touched
var x = (move.compensation.probeGrid.mins[0] + move.compensation.probeGrid.maxs[0]) / 2 - sensors.probes[1].offsets[0]
var y = (move.compensation.probeGrid.mins[1] + move.compensation.probeGrid.maxs[1]) / 2 - sensors.probes[1].offsets[1]
G90
G1 Z6 F600                               ; start above the calibration range (avoids backlash)
G1 X{var.x} Y{var.y} F8000
M558.1 K1 S0.8                           ; calibrate height vs reading from 3.2 to 4.8 mm (coil reads 999999 below 3 mm)
G1 Z6 F600

M201 X5500 Y5500                         ; gentler acceleration while the coil scans
G29 S0 K1                                ; scan with the eddy probe and apply the mesh
M201 X12000 Y12000                        ; back to the config.g value
G1 Z10 F600
M98 P"/sys/lib/led.g" S"standby"
