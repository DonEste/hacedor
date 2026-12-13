; sys/lib/cal_moves.g - one cycle of print-like moves (about 10 s), used by the Limit Finder macros
; A0 = along X, A1 = along Y, A2 = diagonals and mixed (one motor does the work on each diagonal)
; V = top speed in mm/s; the cycle also uses 75 % of it and up to 120 mm/s.
; Everything stays between 60 and 240, away from the frame.

var top = param.V * 60
var mid = floor(var.top * 0.75)
var low = min(7200, var.top)
G90

if param.A == 0
    G1 X60 Y150 F{var.top}
    G1 X240                              ; long moves
    G1 X60
    G1 X240 F{var.mid}
    G1 X60
    G1 X150 F{var.low}
    while iterations < 6                 ; 40 mm
        G1 X130 F{var.top}
        G1 X170
    while iterations < 20                ; 8 mm
        G1 X146
        G1 X154
    while iterations < 30                ; 2 mm, like gap fill
        G1 X149 F{var.low}
        G1 X151
    while iterations < 6                 ; short print moves, long travel back
        G1 X{160 + iterations * 12} F{var.low}
        G1 X70 F{var.top}
elif param.A == 1
    G1 X150 Y60 F{var.top}
    G1 Y240
    G1 Y60
    G1 Y240 F{var.mid}
    G1 Y60
    G1 Y150 F{var.low}
    while iterations < 6
        G1 Y130 F{var.top}
        G1 Y170
    while iterations < 20
        G1 Y146
        G1 Y154
    while iterations < 30
        G1 Y149 F{var.low}
        G1 Y151
    while iterations < 6
        G1 Y{160 + iterations * 12} F{var.low}
        G1 Y70 F{var.top}
else
    G1 X60 Y60 F{var.top}
    G1 X240 Y240                         ; one motor
    G1 X60 Y60
    G1 X240 Y60 F{var.mid}
    G1 X60 Y240                          ; the other motor
    G1 X240 Y60
    G1 X150 Y150 F{var.top}
    while iterations < 6
        G1 X130 Y130
        G1 X170 Y170
        G1 X130 Y170
        G1 X170 Y130
    while iterations < 15
        G1 X146 Y146 F{var.mid}
        G1 X154 Y146
        G1 X154 Y154
        G1 X146 Y154
    while iterations < 8                 ; small perimeters, long travels
        G1 X{70 + iterations * 20} Y90 F{var.top}
        G1 X{80 + iterations * 20} Y90 F{var.low}
        G1 X{80 + iterations * 20} Y100
        G1 X{70 + iterations * 20} Y100
        G1 X{230 - iterations * 20} Y210 F{var.top}
