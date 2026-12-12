; sys/lib/cal_init.g - home and take the lost step reference (used by the microphone calibration cycle)

if job.duration != null
    abort "Calibration: not during a print"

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
set global.calDry = false

if move.axes[2].homed
    G28 X Y
else
    G28
G90
G1 Z50 F1200
M98 P"/sys/lib/cal_check.g" R1
M98 P"/sys/lib/cal_check.g"
if abs(global.calDx) > 0.1 || abs(global.calDy) > 0.1
    abort "Calibration: the endstops do not repeat (X " ^ global.calDx ^ " Y " ^ global.calDy ^ "). Check belts and pulleys."
