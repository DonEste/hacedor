; pause.g
; called when a print is paused

; Lights: daemon.g shows "attention" while paused (nozzle white, logo blinking)

; Remember the print temperature and the part fan for resume.g
if !exists(global.pausedToolTemp)
    global pausedToolTemp = tools[0].active[0]
else
    set global.pausedToolTemp = tools[0].active[0]

if !exists(global.pausedFanSpeed)
    global pausedFanSpeed = fans[0].requestedValue
else
    set global.pausedFanSpeed = fans[0].requestedValue

M83                                     ; relative extruder moves
G1 E-2 F1800                            ; retract (direct drive); resume.g gives the same 2 mm back
G91                                     ; relative positioning
G1 Z{min(10, move.axes[2].max - move.axes[2].userPosition)} F1200 ; lift 10 mm, without passing the Z limit
G90                                     ; absolute positioning
G1 X150 Y10 F8000                       ; park front-centre for filament access (silent speed)
M568 P0 R170 A1                         ; nozzle waits at 170 C (less oozing)
M106 P0 S0                              ; part fan off while parked
