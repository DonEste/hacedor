; sys/lib/cal_find.g - finds the X/Y speed and acceleration limits for one pattern, in one motor mode
; A = pattern (0 X, 1 Y, 2 diagonals). C = motor mode (0 silent, 1 strong = spreadCycle all the time)
; D1 = dry run: checks the logic without moving
; 1. speed: up from a low value (silent 100 to 200, strong 150 to 450) at 3000, narrowed down to 10 mm/s
; 2. acceleration: from 3000 up in steps of 1000 at 85 % of that speed, then narrowed down to 100
; 3. long run at 85 % of that acceleration; goes down 500 while it fails
; 4. the same with higher jerk (the search uses a low jerk of 300 mm/min = 5 mm/s)

if job.duration != null
    abort "Limit finder: not during a print"

if !exists(global.calDry)
    global calDry = false
if !exists(global.calFail)
    global calFail = false
if !exists(global.calDx)
    global calDx = 0
if !exists(global.calDy)
    global calDy = 0
if !exists(global.calRefX)
    global calRefX = 300
if !exists(global.calRefY)
    global calRefY = 300
set global.calDry = exists(param.D)
set global.calDx = 0
set global.calDy = 0

; limits to put back at the end
var speed0 = move.axes[0].speed
var accel0 = move.axes[0].acceleration
var jerk0 = move.axes[0].jerk

var good = 0
var bad = 0
var x = 0
var vmax = 0
var v = 0
var amax = 0
var ok = 0
var cand = 0
var j540 = "not tested"
var j900 = "not tested"
var strong = param.C == 1
var first = var.strong ? 150 : 100
var step = var.strong ? 50 : 20
var last = var.strong ? 450 : 200

M98 P"/sys/lib/led.g" S"calibrating"

; one mode for the whole test: no switching during moves
M569 P0.5 D{var.strong ? 2 : 3} V0
M569 P0.6 D{var.strong ? 2 : 3} V0
echo >>"/sys/limitfinder.txt" "--- pattern", param.A, var.strong ? "strong mode" : "silent mode"

if !global.calDry
    G28
    G90
    G1 Z50 F1200
    M98 P"/sys/lib/cal_check.g" R1
    M98 P"/sys/lib/cal_check.g"
    if abs(global.calDx) > 0.1 || abs(global.calDy) > 0.1
        abort "Limit finder: the endstops do not repeat without moving (X " ^ global.calDx ^ " Y " ^ global.calDy ^ "). Check belts and pulleys."

; 1. speed
set var.x = var.first
while var.x <= var.last
    M98 P"/sys/lib/cal_run.g" A{param.A} S3000 V{var.x} J300 N2
    if global.calFail
        set var.bad = var.x
        break
    set var.good = var.x
    set var.x = var.x + var.step
if var.good > 0 && var.bad > 0
    while var.bad - var.good > 10
        set var.x = floor((var.good + var.bad) / 2)
        M98 P"/sys/lib/cal_run.g" A{param.A} S3000 V{var.x} J300 N2
        if global.calFail
            set var.bad = var.x
        else
            set var.good = var.x
set var.vmax = var.good
set var.v = floor(var.vmax * 0.85)

; 2. acceleration
set var.good = 0
set var.bad = 0
if var.v >= 50
    set var.x = 3000
    while var.x <= 15000
        M98 P"/sys/lib/cal_run.g" A{param.A} S{var.x} V{var.v} J300 N2
        if global.calFail
            set var.bad = var.x
            break
        set var.good = var.x
        set var.x = var.x + 1000
    if var.good > 0 && var.bad > 0
        while var.bad - var.good > 100
            set var.x = floor((var.good + var.bad) / 200) * 100
            M98 P"/sys/lib/cal_run.g" A{param.A} S{var.x} V{var.v} J300 N2
            if global.calFail
                set var.bad = var.x
            else
                set var.good = var.x
set var.amax = var.good

; 3. long validation with margin
set var.cand = floor(var.amax * 0.85 / 100) * 100
while var.ok == 0 && var.cand >= 1000
    M98 P"/sys/lib/cal_run.g" A{param.A} S{var.cand} V{var.v} J300 N15
    if global.calFail
        set var.cand = var.cand - 500
    else
        set var.ok = var.cand

; 4. jerk
if var.ok > 0
    M98 P"/sys/lib/cal_run.g" A{param.A} S{var.ok} V{var.v} J540 N8
    set var.j540 = global.calFail ? "lost steps" : "ok"
    M98 P"/sys/lib/cal_run.g" A{param.A} S{var.ok} V{var.v} J900 N8
    set var.j900 = global.calFail ? "lost steps" : "ok"

M400
M98 P"0:/macros/Motors/1 - Silent only (default)"   ; motor mode and speed limit of config.g
M201 X{var.accel0} Y{var.accel0}
M204 P5500 T8000                         ; print and travel values of config.g
M566 X{var.jerk0} Y{var.jerk0}
if !global.calDry
    G1 X150 Y150 F6000

M98 P"/sys/lib/led.g" S"done"
echo >>"/sys/limitfinder.txt" "RESULT pattern", param.A, "mode", param.C, "maxSpeed", var.vmax, "maxAccel", var.amax, "validated", var.v, var.ok, "jerk540", var.j540, "jerk900", var.j900
echo "Limit finder result, pattern " ^ param.A ^ (var.strong ? " strong" : " silent") ^ ": speed limit " ^ var.vmax ^ ", accel limit " ^ var.amax ^ " at " ^ var.v ^ " mm/s; validated " ^ var.ok ^ "; jerk 540 " ^ var.j540 ^ ", jerk 900 " ^ var.j900
set global.calDry = false
