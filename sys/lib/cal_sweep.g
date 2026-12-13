; sys/lib/cal_sweep.g - long passes at one constant speed, to measure noise
; A0 = along X, A1 = along Y, A2 = diagonals. V = speed in mm/s. Stays between 60 and 240.
; The number of passes grows with the speed so every measurement lasts at least 5 s.

var f = param.V * 60
var n = max(1, ceil(param.V * 5 / 360))
G90

if param.A == 0
    G1 X60 Y150 F6000
    while iterations < var.n
        G1 X240 F{var.f}
        G1 X60
elif param.A == 1
    G1 X150 Y60 F6000
    while iterations < var.n
        G1 Y240 F{var.f}
        G1 Y60
else
    G1 X60 Y60 F6000
    while iterations < var.n
        G1 X240 Y240 F{var.f}
        G1 X60 Y60
