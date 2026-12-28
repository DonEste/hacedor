; sys/lib/led_init.g - state of the status lights, run by config.g (the settings live there)

if !exists(global.ledShown)
    ; names of the looks; daemon.g has the colors of each one, in this order
    global ledLooks = {"white", "layer2", "printing", "heating", "ready", "done", "homing", "mesh", "calibration", "adjust", "filament", "attention", "error", "off", "red", "green", "blue"}
    global ledManual = vector(#global.ledStripOfTool, -1)  ; look chosen by hand, per tool (-1 = automatic)
    global ledStamp = 0          ; counts the calls to led.g, so daemon.g notices them
    global ledShown = vector(#global.ledStripOfTool, "")   ; look on each tool right now (to check from the console)
    global ledStep = ""          ; short action a macro is doing: "homing", "meshing"
    global ledTask = ""          ; longer one: "leveling", "calibrating", "filament", "adjust"
    global ledTaskUntil = 0      ; state.upTime at which ledTask is forgotten
    global ledSetAt = 0          ; state.upTime of the last step or task
    global ledError = false      ; latched: blinks red until a new print or "LEDs On"
    global ledDoneUntil = 0      ; green until this state.upTime
    global ledHoldUntil = 0      ; daemon.g does not paint until this state.upTime (color test)

; everything white from power-on, before daemon.g starts
while iterations < #global.ledStripOfTool
    var strip = global.ledStripOfTool[iterations]
    if var.strip >= 0 && var.strip < #ledStrips && ledStrips[var.strip] != null
        M150 E{var.strip} R255 U255 B255 W255 P{global.ledBrightness} S{global.ledNozzleCount} F1
        M150 E{var.strip} R255 U255 B255 W255 P{global.ledLogoWhite} S{global.ledCount - global.ledNozzleCount} F0
