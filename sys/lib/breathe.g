; sys/lib/breathe.g - wait until the current tool's heater is near its target, with a safety timeout
; Usage: M98 P"/sys/lib/breathe.g" T<target>
; The breathing light is drawn by daemon.g while any heater is warming up.
; Safety: aborts when the heater reports a fault, or after 600 s without reaching the target
; (the firmware heater fault detection, M570, is the primary protection).

if !exists(param.T)
    abort "breathe.g: missing T parameter (target temperature)"

var heater = tools[max(0, state.currentTool)].heaters[0]
var start = state.upTime

while heat.heaters[var.heater].current < param.T - 2
    if heat.heaters[var.heater].state == "fault" || state.upTime - var.start > 600
        M104 S0
        M98 P"/sys/lib/led.g" S"error"
        abort "SAFETY: heater fault or heat-up timeout (600 s)."
    G4 P500
