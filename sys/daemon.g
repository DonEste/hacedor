; daemon.g - background loop (RRF starts it by itself and it never ends)
;   1. status lights: works out what the printer is doing and paints the toolhead Neopixels
;   2. every 15 s: cools the Raspberry Pi with fan 3 (sys/lib/pi_fan.g)
; After editing this file, run in the console:  set global.daemonReload = true   (or restart the printer)
; Settings are in config.g (global.led...). Macros talk to the lights through sys/lib/led.g.
;
; In SBC mode every line executed here costs several milliseconds, so: an idle pass only asks "did anything change?",
; the colors are worked out only when it did, and an animation frame is just a few lines.
; All variables are declared before the loop (the firmware does not free them reliably between passes).

if !exists(global.daemonReload)
    global daemonReload = false
set global.daemonReload = false

; colors as {red, green, blue, white channel}
var W = {255, 255, 255, 255}
var X = {0, 0, 0, 0}
var R = {255, 0, 0, 0}
var G = {0, 255, 0, 0}
var B = {0, 0, 255, 0}
var C = {0, 255, 255, 0}
var M = {255, 0, 255, 0}
var O = {255, 90, 0, 0}
var A = {255, 170, 0, 0}

; THE LOOKS: one column each, in the order of global.ledLooks (sys/lib/led_init.g)
;             0      1      2      3      4      5      6      7      8      9      10     11     12     13     14     15     16
;             white  layer2 print  heat   ready  done   homing mesh   calib  adjust filam  attent error  off    red    green  blue
var nozzle = {var.W, var.W, var.R, var.O, var.G, var.G, var.C, var.B, var.M, var.W, var.W, var.W, var.R, var.X, var.R, var.G, var.B}
var logo   = {var.W, var.R, var.R, var.O, var.G, var.G, var.C, var.B, var.M, var.M, var.A, var.A, var.R, var.X, var.R, var.G, var.B}
var anim   = {0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 3, 2, 0, 0, 0, 0}        ; 1 breathe, 2 blink, 3 blink the logo

; BREATHING CURVE: 48 levels from off to full. The LEDs dim linearly but the eye does not: near off one step is a big
; jump, near full ten steps are hardly seen. So equal steps of perceived lightness (CIE 1931) become small steps at the
; bottom and big ones at the top; the two ends are slightly rounded. A new global.ledBrightness needs a daemon reload.
var curve = vector(48, 0)
var x = 0
var l = 0
var top = exists(global.ledBrightness) ? global.ledBrightness : 255
while iterations < #var.curve
    set var.x = iterations / (#var.curve - 1)
    set var.l = 100 * (0.6 * var.x + 0.4 * (1 - cos(pi * var.x)) / 2)                  ; lightness 0..100
    set var.curve[iterations] = floor(var.top * (var.l <= 8 ? var.l / 903.3 : (var.l + 16) * (var.l + 16) * (var.l + 16) / 1560896) + 0.5)

var nextFan = 0
var now = 0
var sig = ""
var lastSig = ""
var wake = 0                        ; state.upTime at which to look again even if nothing changed
var idleSince = state.upTime
var printing = false
var wasPrinting = false
var layer = 0
var paused = false
var waiting = false
var hn = 0
var hs = ""
var target = 0
var fault = false
var tuning = false
var warm = false                    ; some heater is at its target
var bedHot = false
var hot = false                     ; something is heating up
var wasHot = false
var readyUntil = 0
var heating = vector(8, false)      ; per tool: its hotend or the bed is heating up
var watch = -1                      ; the heater furthest from its target: when it gets there, look again
var goal = 0
var gap = 0
var code = vector(8, -1)            ; look of each tool's strip, -1 = leave it alone
var sent = vector(8, -1)            ; steady look last sent to each strip
var bs = vector(8, 0)               ; the strips that are breathing
var nb = 0                          ; how many
var strip = 0
var i = 0
var c = 0
var moving = false                  ; some strip is animated
var on = false
var level = 0

while !global.daemonReload
    if state.upTime >= var.nextFan
        M98 P"/sys/lib/pi_fan.g"
        set var.nextFan = state.upTime + 15

    if !exists(global.ledLooks)
        G4 S5                       ; no status lights configured
        continue

    ; did anything change? status, a notice from a macro, the first layers, a message box, the heaters
    set var.now = state.upTime
    set var.sig = state.status ^ global.ledStamp ^ " " ^ (job.layer == null ? 0 : min(job.layer, 9)) ^ (state.messageBox == null)
    while iterations < #heat.heaters
        set var.sig = var.sig ^ heat.heaters[iterations].state ^ heat.heaters[iterations].active

    if var.sig != var.lastSig || var.now >= var.wake || (var.moving && var.nb == 0)
        set var.lastSig = var.sig
        set var.printing = job.duration != null && state.status != "simulating"
        set var.layer = var.printing && job.layer != null ? job.layer : 0
        set var.paused = state.status == "paused" || state.status == "pausing"
        set var.waiting = state.messageBox != null && state.messageBox.mode >= 2

        if var.printing != var.wasPrinting          ; a print has just started or ended
            set var.wasPrinting = var.printing
            set global.ledStep = ""
            set global.ledTask = ""
            set global.ledError = !var.printing && job.lastFileAborted
            set global.ledDoneUntil = var.printing || job.lastFileCancelled || job.lastFileAborted ? 0 : var.now + global.ledDoneSeconds

        ; forget what a macro was doing once the printer is idle again (also covers aborted macros)
        if state.status != "idle"
            set var.idleSince = var.now
        if (global.ledStep != "" || global.ledTask != "") && var.now - max(var.idleSince, global.ledSetAt) >= 5
            set global.ledStep = ""
            set global.ledTask = global.ledTask == "adjust" && var.now < global.ledTaskUntil ? "adjust" : ""

        ; heaters: the bed, then the hotend of each tool
        set var.hn = heat.bedHeaterMapping[0][0]
        set var.hs = heat.heaters[var.hn].state
        set var.target = var.hs == "active" ? heat.heaters[var.hn].active : 0
        set var.fault = var.hs == "fault"
        set var.tuning = var.hs == "tuning"
        set var.warm = var.target > 30 && heat.heaters[var.hn].current > var.target - 4
        set var.bedHot = heat.heaters[var.hn].current < var.target - 3
        set var.hot = var.bedHot
        set var.watch = var.bedHot ? var.hn : -1
        set var.goal = var.target - 3
        set var.gap = var.bedHot ? var.target - heat.heaters[var.hn].current : 3
        while iterations < #tools
            set var.hn = tools[iterations].heaters[0]
            set var.hs = heat.heaters[var.hn].state
            set var.target = var.hs == "active" ? heat.heaters[var.hn].active : (var.hs == "standby" ? heat.heaters[var.hn].standby : 0)
            set var.fault = var.fault || var.hs == "fault"
            set var.tuning = var.tuning || var.hs == "tuning"
            set var.warm = var.warm || (var.target > 30 && heat.heaters[var.hn].current > var.target - 4)
            set var.heating[iterations] = var.bedHot || heat.heaters[var.hn].current < var.target - 3
            set var.hot = var.hot || var.heating[iterations]
            if var.target - heat.heaters[var.hn].current > var.gap
                set var.watch = var.hn
                set var.goal = var.target - 3
                set var.gap = var.target - heat.heaters[var.hn].current

        if var.wasHot && !var.hot && var.warm && !var.printing
            set var.readyUntil = var.now + 20       ; "ready": heating has just finished outside a print
        set var.wasHot = var.hot

        set var.moving = false
        set var.nb = 0
        while iterations < #tools && iterations < #global.ledStripOfTool
            set var.i = iterations
            ; WHAT TO SHOW: each line overrides the ones above it
            set var.c = var.now < global.ledDoneUntil ? 5 : 0
            set var.c = var.now < var.readyUntil ? 4 : var.c
            if var.printing
                set var.c = var.layer >= global.ledPrintLayer ? 2 : (var.layer >= global.ledLogoLayer ? 1 : 0)
            set var.c = global.ledTask == "filament" ? 10 : (global.ledTask == "leveling" ? 7 : (global.ledTask == "calibrating" ? 8 : var.c))
            if var.heating[var.i] && (var.layer == 0 || state.status == "resuming" || (var.paused && global.ledTask != ""))
                set var.c = 3
            set var.c = var.tuning ? 8 : (global.ledTask == "adjust" ? 9 : var.c)
            set var.c = global.ledStep == "homing" ? 6 : (global.ledStep == "meshing" ? 7 : var.c)
            set var.c = var.waiting || (var.paused && !(var.heating[var.i] && global.ledTask != "")) ? 11 : var.c
            set var.c = global.ledError ? 12 : var.c
            set var.c = global.ledManual[var.i] >= 0 ? global.ledManual[var.i] : var.c
            set var.c = var.fault ? 12 : var.c

            set var.strip = global.ledStripOfTool[var.i]
            set var.code[var.i] = -1
            if var.strip >= 0 && var.strip < #ledStrips && ledStrips[var.strip] != null
                if var.now < global.ledHoldUntil
                    set var.sent[var.i] = -1        ; the color test owns the LEDs
                else
                    set var.code[var.i] = var.c
                    set global.ledShown[var.i] = global.ledLooks[var.c]
                    if var.anim[var.c] > 0
                        set var.moving = true
                        set var.sent[var.i] = -1
                        if var.anim[var.c] == 1
                            set var.bs[var.nb] = var.strip
                            set var.nb = var.nb + 1
                    elif var.c != var.sent[var.i]
                        M150 E{var.strip} R{var.nozzle[var.c][0]} U{var.nozzle[var.c][1]} B{var.nozzle[var.c][2]} W{var.nozzle[var.c][3]} P{global.ledBrightness} S{global.ledNozzleCount} F1
                        ; a white logo (look 0) is dimmed: it shines straight into your eyes
                        M150 E{var.strip} R{var.logo[var.c][0]} U{var.logo[var.c][1]} B{var.logo[var.c][2]} W{var.logo[var.c][3]} P{var.c == 0 ? global.ledLogoWhite : global.ledBrightness} S{global.ledCount - global.ledNozzleCount} F0
                        set var.sent[var.i] = var.c

        if var.nb > 0                               ; while something breathes, a strip that would blink stays lit
            while iterations < #tools && iterations < #global.ledStripOfTool
                set var.c = var.code[iterations]
                if var.c >= 0 && var.anim[var.c] > 1
                    set var.strip = global.ledStripOfTool[iterations]
                    M150 E{var.strip} R{var.nozzle[var.c][0]} U{var.nozzle[var.c][1]} B{var.nozzle[var.c][2]} W{var.nozzle[var.c][3]} P{global.ledBrightness} S{global.ledNozzleCount} F1
                    M150 E{var.strip} R{var.logo[var.c][0]} U{var.logo[var.c][1]} B{var.logo[var.c][2]} W{var.logo[var.c][3]} P{global.ledBrightness} S{global.ledCount - global.ledNozzleCount} F0

        set var.wake = var.now + 3600
        if var.now < global.ledHoldUntil || (!var.moving && (global.ledStep != "" || global.ledTask != ""))
            set var.wake = var.now + 1
        if var.now < var.readyUntil
            set var.wake = min(var.wake, var.readyUntil)
        if var.now < global.ledDoneUntil
            set var.wake = min(var.wake, global.ledDoneUntil)

    if var.nb > 0
        ; BREATHING: one cycle off - full - off, about 3.4 s. Only "heating" breathes, so its orange is written here as
        ; numbers: every {expression} costs time, and the frame rate (about 28 per second) is what makes it smooth
        while iterations < 94
            set var.level = var.curve[47 - abs(iterations - 47)]
            while iterations < var.nb
                M150 E{var.bs[iterations]} R255 U90 B0 W0 P{var.level} S{global.ledCount} F0
        if var.watch >= 0 && heat.heaters[var.watch].current >= var.goal
            set var.wake = 0                        ; it got there: look again
    elif var.moving
        ; BLINKING: two blinks, then look around again
        while iterations < 4
            set var.on = mod(iterations, 2) == 0
            while iterations < #tools && iterations < #global.ledStripOfTool
                set var.c = var.code[iterations]
                if var.c >= 0 && var.anim[var.c] > 1
                    set var.strip = global.ledStripOfTool[iterations]
                    set var.level = var.on ? global.ledBrightness : 0
                    M150 E{var.strip} R{var.nozzle[var.c][0]} U{var.nozzle[var.c][1]} B{var.nozzle[var.c][2]} W{var.nozzle[var.c][3]} P{var.anim[var.c] == 3 ? global.ledBrightness : var.level} S{global.ledNozzleCount} F1
                    M150 E{var.strip} R{var.logo[var.c][0]} U{var.logo[var.c][1]} B{var.logo[var.c][2]} W{var.logo[var.c][3]} P{var.level} S{global.ledCount - global.ledNozzleCount} F0
            G4 P450                                 ; in daemon.g a dwell does not stop motion
    else
        G4 P{var.printing && var.layer > 0 ? 1000 : 400}
