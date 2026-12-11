; sys/lib/print_motors.g - X/Y motor mode of the print being started (called by Orca's start G-code)
; S2 = the Rapido process: spreadCycle all the time (fast, loud). Any other value: stealthChop all the time
; (the Silencioso and Normal processes, up to 170 mm/s per motor).
; The mode is fixed for the whole print: switching between them while moving makes strange noises and marks.

if !exists(global.motorMode)
    global motorMode = "silent"

var strong = false
if exists(param.S)
    set var.strong = param.S == 2

if var.strong
    M98 P"0:/macros/Motors/2 - Strong only"
else
    M98 P"0:/macros/Motors/1 - Silent only (default)"
