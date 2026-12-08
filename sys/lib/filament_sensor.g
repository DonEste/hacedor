; sys/lib/filament_sensor.g - enable/disable the filament monitor
; Usage: M98 P"/sys/lib/filament_sensor.g" S1   (on)
;        M98 P"/sys/lib/filament_sensor.g" S0   (off)
; Does nothing while global.filamentSensor is false (set in config.g), e.g. when no sensor is fitted.

if !exists(param.S)
    abort "filament_sensor.g: missing S parameter (0 or 1)"

if !exists(global.filamentSensor) || !global.filamentSensor
    M99                                       ; no filament sensor fitted: nothing to do

M591 P7 C"124.io2.in" S{param.S} L7 E20 D0   ; filament monitor on the SHT36 io2 input
