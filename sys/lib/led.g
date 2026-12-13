; sys/lib/led.g - tell the status lights what is going on. It only records it: daemon.g paints.
; Usage: M98 P"/sys/lib/led.g" S"<event or color>" [T<tool>] [D<seconds>]
;        From the console or a slicer: M1150 S"..." [T<tool>]   (sys/M1150.g)
;
; Events from macros (all toolheads). Printing, heating, pause, faults and messages are detected by daemon.g.
;   "homing" "meshing"     short actions, end with "standby"
;   "leveling" "calibrating" "filament" "adjust"   longer ones, end with "done" [D<seconds of green>]
;   "error"                blink red until "auto" or a new print
;   "auto" / "printing"    back to automatic ("printing" also switches the LED bar off)
;   "test"                 daemon.g leaves the LEDs alone for D seconds
; By hand, one toolhead (T) or all: "white" "red" "green" "blue" "off" stay until "auto".
;   L"<look>" shows any look of daemon.g ("heating", "attention", "layer2"...), for the demo macro.

if !exists(global.ledShown)
    M99                                              ; no status lights configured
if !exists(param.S) && !exists(param.L)
    abort "led.g: missing S (event or color) or L (look)"
if exists(param.T)
    if param.T < 0 || param.T >= #global.ledManual
        abort "led.g: there are no lights for tool " ^ param.T

var s = exists(param.S) ? param.S : ""
var look = ""
var code = -1
if exists(param.L)
    set var.look = param.L
elif var.s == "white" || var.s == "super_white"
    set var.look = "white"
elif var.s == "off" || var.s == "red" || var.s == "green" || var.s == "blue"
    set var.look = var.s

if var.look != ""
    while iterations < #global.ledLooks
        if global.ledLooks[iterations] == var.look
            set var.code = iterations
    if var.code < 0
        abort "led.g: unknown look " ^ var.look
    while iterations < #global.ledManual
        if !exists(param.T) || param.T == iterations
            set global.ledManual[iterations] = var.code
elif var.s == "homing" || var.s == "meshing"
    set global.ledStep = var.s
    set global.ledSetAt = state.upTime
elif var.s == "standby"
    set global.ledStep = ""
elif var.s == "leveling" || var.s == "calibrating" || var.s == "filament" || var.s == "adjust"
    set global.ledTask = var.s
    set global.ledSetAt = state.upTime
    set global.ledTaskUntil = state.upTime + (exists(param.D) ? param.D : 7200)
elif var.s == "done"
    set global.ledStep = ""
    set global.ledTask = ""
    set global.ledDoneUntil = state.upTime + (exists(param.D) ? param.D : 10)
elif var.s == "error"
    set global.ledError = true
elif var.s == "test"
    set global.ledHoldUntil = state.upTime + (exists(param.D) ? param.D : 120)
elif var.s == "auto" || var.s == "printing"
    while iterations < #global.ledManual
        if !exists(param.T) || param.T == iterations
            set global.ledManual[iterations] = -1
    set global.ledStep = ""
    set global.ledTask = ""
    set global.ledError = false
    set global.ledDoneUntil = 0
    set global.ledHoldUntil = 0
    if var.s == "printing"
        M106 P2 S0                                   ; LED bar off while printing
else
    echo "led.g: unknown state " ^ var.s

set global.ledStamp = global.ledStamp + 1            ; last, so daemon.g sees the new values
