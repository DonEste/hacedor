; sys/lib/filament_unload.g - heat, form the tip and pull the filament out (Sherpa Micro, direct drive)
; Usage: M98 P"/sys/lib/filament_unload.g" T<print temp>
; Normally called by filaments/<name>/unload.g (DWC Unload button / M702).

if !exists(param.T)
    abort "Error: Missing T parameter (temperature). Usage: M98 P""/sys/lib/filament_unload.g"" T210"

M98 P"/sys/lib/led.g" S"heating"
M104 S{param.T}                    ; start heating (non-blocking)
M98 P"/sys/lib/breathe.g" T{param.T}
M109 S{param.T}

M98 P"/sys/lib/led.g" S"action"
M83                                ; relative extruder moves
G1 E10 F150                        ; push a little so the tip is molten and even
G1 E-25 F1800                      ; quick pull: forms the tip
G1 E-90 F900                       ; bring it out of the gears
M400
M98 P"/sys/lib/led.g" S"done"
G4 S3

if job.duration != null
    M568 P0 R170 A1                ; a print is paused: wait at 170 C, resume.g restores the temperature
else
    M104 S0                        ; heater off
M98 P"/sys/lib/led.g" S"standby"
