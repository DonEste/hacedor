; sys/lib/filament_load.g - heat, feed and purge new filament (Sherpa Micro, direct drive)
; Usage: M98 P"/sys/lib/filament_load.g" T<temp> [R<speed of the first 40 mm, mm/min>]
; Normally called by filaments/<name>/load.g (DWC Load button / M701).
; Insert the filament until the gears can grab it, then run Load.

if !exists(param.T)
    abort "Error: Missing T parameter (temperature). Usage: M98 P""/sys/lib/filament_load.g"" T210"

var fast = exists(param.R) ? param.R : 600

M98 P"/sys/lib/led.g" S"heating"
M104 S{param.T}                    ; start heating (non-blocking)
M98 P"/sys/lib/breathe.g" T{param.T}
M109 S{param.T}                    ; final wait to ensure it is stable

M98 P"/sys/lib/led.g" S"action"
M83                                ; relative extruder moves
G1 E40 F{var.fast}                 ; feed down to the hotend
G1 E60 F150                        ; slow purge (about 6 mm3/s)
G1 E-1 F900                        ; small retract against oozing
M400
M98 P"/sys/lib/led.g" S"done"
G4 S3

if job.duration != null
    M568 P0 R170 A1                ; a print is paused: wait at 170 C, resume.g restores the temperature
else
    M104 S0                        ; heater off
M98 P"/sys/lib/led.g" S"standby"
