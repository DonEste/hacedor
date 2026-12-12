; sys/lib/cal_check.g - lost step check on the X and Y endstops (used by the Limit Finder macros)
; R1 = store a new reference. Otherwise sets global.calDx / global.calDy (mm away from the reference)

if global.calDry
    set global.calDx = 0
    set global.calDy = 0
else
    M400
    M204 P2000 T2000                     ; gentle moves while checking
    G90
    G1 X270 Y270 F6000
    M400
    G91
    G1 H3 X50 F300
    G90
    var x = move.axes[0].max
    M208 X0:300
    G1 X270 F3000
    G91
    G1 H3 Y50 F300
    G90
    var y = move.axes[1].max
    M208 Y0:300
    G1 Y270 F3000
    M400
    if exists(param.R)
        set global.calRefX = var.x
        set global.calRefY = var.y
    set global.calDx = var.x - global.calRefX
    set global.calDy = var.y - global.calRefY
