; M1150 - status lights by hand, per toolhead like heaters and fans
;   M1150 S"white" | "red" | "green" | "blue" | "off" | "auto"  [T<tool>]
;   M1150                     says what each toolhead is showing
; Without T it applies to every toolhead. M150 also works, but daemon.g repaints on the next change.

if !exists(param.S) && !exists(param.L)
    if exists(global.ledShown)
        echo "Lights: " ^ global.ledShown
    else
        echo "No status lights configured"
elif exists(param.L)
    if exists(param.T)
        M98 P"/sys/lib/led.g" L{param.L} T{param.T}
    else
        M98 P"/sys/lib/led.g" L{param.L}
elif exists(param.T)
    M98 P"/sys/lib/led.g" S{param.S} T{param.T}
else
    M98 P"/sys/lib/led.g" S{param.S}
