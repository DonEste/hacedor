; sys/lib/cal_run.g - run one setting and report whether steps were lost (global.calFail)
; A = pattern, S = acceleration, V = speed (mm/s), J = jerk (mm/min), N = cycles
; Checks the endstops every 4 cycles and at the end, and homes again after a failure

set global.calFail = false
echo "Limit finder: pattern " ^ param.A ^ ", accel " ^ param.S ^ ", " ^ param.V ^ " mm/s, jerk " ^ param.J ^ ", " ^ param.N ^ " cycles"

M203 X{param.V * 60} Y{param.V * 60}
M566 X{param.J} Y{param.J}
M201 X{param.S} Y{param.S}

var done = 0
var check = false
while iterations < param.N
    set var.done = iterations + 1
    if global.calDry
        set global.calFail = param.S > 7350 || param.V > 237   ; dry run: pretend limits
    else
        M204 P{param.S} T{param.S}
        M98 P"/sys/lib/cal_moves.g" A{param.A} V{param.V}
    set var.check = mod(var.done, 4) == 0 || var.done == param.N
    if var.check
        M98 P"/sys/lib/cal_check.g"
        if abs(global.calDx) > 0.15 || abs(global.calDy) > 0.15
            set global.calFail = true
    if global.calFail
        break

echo >>"/sys/limitfinder.txt" param.A, param.S, param.V, param.J, var.done, global.calDx, global.calDy, global.calFail ? "LOST" : "ok"

if global.calFail
    echo "Limit finder: LOST STEPS (X " ^ global.calDx ^ " Y " ^ global.calDy ^ ")"
    if !global.calDry
        M204 P2000 T2000
        G28 X Y
        G90
        G1 Z50 F1200
        M98 P"/sys/lib/cal_check.g" R1
