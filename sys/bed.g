; bed.g
; called to level the bed
;

; If the bed is cold (below 40°C), heat to a default temp and soak
if heat.heaters[0].current < 40
    echo "Bed is cold — heating to 60°C for accurate probing"
    M140 S60                       ; Set bed to 60°C
    M190 S60                       ; Wait for bed to reach 60°C
    G4 S60                         ; 60-second thermal soak for plate expansion

; Probing by hand with a cold nozzle: warm it to 140 C so a hard blob does not disturb TAP
var warmed = false
if job.duration == null && heat.heaters[1].current < 135
    M568 P0 S140 R140 A2
    M116 H1 S5
    set var.warmed = true

M98 P"truelevel.g"                 ; level the gantry with TAP (homes first if needed)

G29                                ; runs sys/mesh.g: re-home Z with TAP, calibrate the eddy probe, scan

if var.warmed
    M104 S0                        ; nozzle off again

M98 P"/sys/lib/led.g" S"standby"        ; Restore standby after mesh