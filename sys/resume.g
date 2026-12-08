; resume.g
; called when a paused print is resumed

; Back to the print temperature saved by pause.g (a filament load or unload may have changed it)
if exists(global.pausedToolTemp) && global.pausedToolTemp > 0
    M568 P0 S{global.pausedToolTemp}
M568 P0 A2                              ; tool to active temperature
M116 P0                                 ; wait for it

; Return to the position saved at pause (restore point 1)
G1 R1 X0 Y0 Z5 F8000                    ; XY back to the print position, staying 5 mm above it
G1 R1 X0 Y0 Z0 F1200                    ; lower to the saved Z
M83                                     ; relative extruder moves
G1 E2 F1500                             ; give back the 2 mm retracted at pause
M400

; Restore the part fan
if exists(global.pausedFanSpeed)
    M106 P0 S{global.pausedFanSpeed}

M98 P"/sys/lib/led.g" S"printing"       ; LED: printing
