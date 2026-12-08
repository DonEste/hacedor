; sys/lib/led.g - single place for all LED states
; Usage: M98 P"/sys/lib/led.g" S"heating"
; States: standby homing heating action done meshing printing error off
;         red green blue white super_white
; LED strip 0 is configured in config.g; global.ledCount = 0 means no strip is connected.
;   The whole strip shows one colour per state.

if !exists(param.S)
    abort "led.g: missing S parameter (state name)"

if param.S == "printing"
    M106 P2 S0                                  ; LED bar off while printing

var n = exists(global.ledCount) ? global.ledCount : 0
if var.n == 0
    M99                                         ; no Neopixel strip connected

if param.S == "standby"
    M150 E0 R0 U0 B0 W255 P120 S{var.n} F0      ; Soft white (white channel)
elif param.S == "homing"
    M150 E0 R0 U255 B255 W0 P255 S{var.n} F0    ; Cyan
elif param.S == "heating"
    M150 E0 R255 U120 B0 W0 P255 S{var.n} F0    ; Orange
elif param.S == "action"
    M150 E0 R255 U0 B255 W0 P255 S{var.n} F0    ; Magenta
elif param.S == "done"
    M150 E0 R0 U255 B0 W0 P255 S{var.n} F0      ; Green
elif param.S == "meshing"
    M150 E0 R0 U0 B255 W0 P255 S{var.n} F0      ; Blue
elif param.S == "printing"
    M150 E0 R0 U0 B0 W255 P255 S{var.n} F0      ; Bright white (white channel) to light the print
elif param.S == "error"
    ; Flash the strip red 20 times, then leave it solid dim red
    while iterations < 20
        M150 E0 R255 U0 B0 W0 P255 S{var.n} F0
        G4 P400
        M150 E0 R0 U0 B0 W0 P0 S{var.n} F0
        G4 P400
    M150 E0 R255 U0 B0 W0 P120 S{var.n} F0      ; Solid dim red = "come look at me"
elif param.S == "off"
    M150 E0 R0 U0 B0 W0 P0 S{var.n} F0
elif param.S == "red"
    M150 E0 R255 U0 B0 W0 P255 S{var.n} F0
elif param.S == "green"
    M150 E0 R0 U255 B0 W0 P255 S{var.n} F0
elif param.S == "blue"
    M150 E0 R0 U0 B255 W0 P255 S{var.n} F0
elif param.S == "white"
    M150 E0 R0 U0 B0 W255 P255 S{var.n} F0      ; White channel only
elif param.S == "super_white"
    M150 E0 R255 U255 B255 W255 P255 S{var.n} F0   ; White channel + RGB white
else
    echo "led.g: unknown LED state " ^ param.S
