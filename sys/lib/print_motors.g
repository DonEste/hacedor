; sys/lib/print_motors.g - X/Y motor mode of the print being started (called by Orca's start G-code)
; S1 = the Silencioso process: motors always silent. S0 = any other process: automatic, or the
; "Strong only" macro if it was chosen by hand. Silent-only loses steps at the speeds of the other processes.

if !exists(global.motorMode)
    global motorMode = "auto"

if param.S == 1
    M98 P"0:/macros/Motors/2 - Silent only"
elif global.motorMode == "silent"
    M98 P"0:/macros/Motors/1 - Automatic (default)"
