; OrcaSlicer - Machine start G-code
; Printer profile: Hacedor (OrcaSlicer 2.4). Placeholders like [layer_z] are filled in by Orca when slicing.

; The following lines trick Orca Slicer into NOT injecting automatic heating commands
; M190 S[first_layer_bed_temperature]
; M109 S[first_layer_temperature]

; Call our custom print_start macro, passing the Bed (B) and Hotend (H) temperatures
M98 P"/sys/lib/print_start.g" B[first_layer_bed_temperature] H[first_layer_temperature] F"[filament_type]"

; Motor mode, fixed for the whole print (no stealthChop <-> spreadCycle switching while moving):
; the Rapido process prints in spreadCycle (S2); every other process in stealthChop, up to 170 mm/s per motor (S1)
M98 P"0:/sys/lib/print_motors.g" S{if print_preset=~/.*Rapido.*/}2{else}1{endif}
