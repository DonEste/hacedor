; homey.g
; called to home the Y axis
; Same moves as the Y part of homeall.g: relative coarse move, back off, relative slow move

M98 P"/sys/lib/led.g" S"homing"                              ; Set LEDs to Cyan/Homing status

; increase Z
G91                                                     ; relative positioning
G1 H2 Z10 F6000                                         ; move Z relative to current position to avoid dragging nozzle over the bed

; home Y (towards the high end)
var travel = move.axes[1].max - move.axes[1].min + 5   ; full travel plus 5 mm

G1 H1 Y{var.travel} F6000                               ; coarse home
G1 Y-5 F3000                                            ; move back 5mm
G1 H1 Y{var.travel} F300                                ; fine home
G90                                                     ; absolute positioning

M98 P"/sys/lib/led.g" S"standby"                             ; Restore LEDs to Standby status
