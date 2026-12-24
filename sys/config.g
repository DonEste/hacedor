; Configuration file for RepRapFirmware on Duet 3 Mini 5+ Ethernet
; executed by the firmware on start-up
;
; DRAGONBURNER / STEALTHCHANGER, single tool. Full description: sys/ARQUITECTURA.md
;   Toolboard: Fly-SHT36 Max V3 on CAN address 124, RRF 3.7 firmware
;   Extruder: Sherpa Micro, hotend: TZ-E3 3.0
;   Probe K0 = TAP (optical, nozzle touches the bed): Z homing and gantry levelling
;   Probe K1 = onboard LDC1612 eddy current coil: fast bed mesh, calibrated against the TAP zero (sys/mesh.g)

; General
G90                                                                 ; absolute coordinates
M83                                                                 ; relative extruder moves
M550 P"Hacedor"                                                     ; set hostname

; Wait for the CAN toolboard (124) to start. The RP2040-based SHT36 can take longer than 2 s after
; power-on; without this its lines below fail with timeouts (no heater, fans, LEDs or probe).
G4 S2
while #boards < 2 && iterations < 16
    G4 P500                                                         ; wait up to 8 s more

; Accelerometers
M955 P0 C"124.spi.cs.acc+int.acc" I16                               ; SHT36 Max V3 accelerometer (orientation checked 2026-12-08)

; Smart Drivers
M569 P0.0 S0 D3 V0                                                  ; driver 0.0 goes backwards (Z axis)
M569 P0.1 S1 D3 V0                                                  ; driver 0.1 goes forwards (Z axis)
M569 P0.2 S1 D3 V0                                                  ; driver 0.2 goes forwards (Z axis)
M569 P0.3 S0 D3 V0                                                  ; driver 0.3 goes backwards (Z axis)
M569 P0.5 S1 D3 V0 F3 B0 Y5:0                                         ; X motor: stealthChop all the time, never switches (the Rapido process uses spreadCycle)
M569 P0.6 S0 D3 V0 F3 B0 Y5:0                                         ; Y motor: same
M569 P124.0 S1 D3 V0                                                ; extruder (Sherpa Micro) on toolboard 124

; Axes
M584 X0.5 Y0.6 Z0.0:0.1:0.2:0.3                                     ; set axis mapping
M350 X16 Y16 Z16 I1                                                 ; configure microstepping with interpolation
M906 X1300 Y1300 Z900                                               ; set axis driver currents
M92 X80 Y80 Z400                                                    ; configure steps per mm
M208 X0:300 Y0:300 Z0:250                                           ; set minimum and maximum axis limits
M566 X540 Y540 Z12                                                  ; set maximum instantaneous speed changes (mm/min)
M203 X10200 Y10200 Z1200                                            ; max speeds (mm/min): 170 mm/s per motor, the quiet limit of stealthChop; Rapido raises it to 400
M201 X12000 Y12000 Z1000                                            ; max accelerations: 15000 passed in a fixed mode, 12000 kept with margin
M204 P5500 T8000                                                    ; printing and travel acceleration
global motorMode = "silent"                                          ; X/Y motor mode, see macros/Motors

; Extruders
M584 E124.0                                                         ; extruder on toolboard 124
M350 E16 I1                                                         ; configure microstepping with interpolation
M906 E650                                                           ; extruder current
M92 E558                                                            ; extruder steps, calibrated 2026-12-07 (100 mm test)
M566 E900                                                           ; extruder jerk (mm/min); with pressure advance a low value caps the print acceleration
M203 E2400                                                          ; set maximum speeds (mm/min)
M201 E1000                                                          ; set accelerations (mm/s^2)

; Kinematics
M669 K1                                                             ; configure CoreXY kinematics
M671 X350:-50:350:-50 Y350:350:-50:-50 S10                          ; z stepper position

; Probes
; K0: TAP. Input reads 0 at rest and 1 when the nozzle lifts the toolhead (a loose cable reads as triggered).
M558 K0 P8 C"^124.io1.in" H7 F500:150 T8000  A2 S0.05               ; TAP: 2 touches, one fast and one slow
G31 K0 P500 X0 Y0 Z-0.94                                            ; measured with the "Probe Offset" macros; config-override.g (M500 P31) takes priority
; K1: eddy current coil on the SHT36. Its height curve is recalibrated against TAP before every mesh (sys/mesh.g).
M558 K1 P11 C"124.i2c.ldc1612" H5 F300:300:11400 T8000              ; scanning Z probe: scans at 190 mm/s, travels at 133 (silent)
G31 K1 X-25 Y10 Z4                                                  ; coil 25 mm to -X, 10 mm to +Y of the nozzle; scan height 4 mm (lower reads 999999)
M308 S10 Y"thermistor" P"124.temp1" A"SZP coil" T100000 B4092       ; thermistor on the scanning coil PCB
; Drive level of the coil: run the macro "Probe Offset/Eddy Drive Level" once, then paste its M558.2 line here
M558.2 K1 S14 R219547                                               ; coil drive level and offset (tested 2026-12-07: valid from 3 mm up)

; Endstops
M574 Y2 P"!io0.in" S1                                               ; configure Y axis endstop
M574 X2 P"!io1.in" S1                                               ; configure X axis endstop
M574 Z1 S2                                                          ; Z homes with probe K0 (TAP)

; Sensors
M308 S0 P"temp0" Y"thermistor" A"Heated Bed" T100000 B4725 C7.06e-8 ; configure sensor #0
M308 S1 P"124.temp0" Y"thermistor" A"Nozzle" T100000 B4725 C7.06e-8 ; TZ-E3 3.0 thermistor (ATC 104NT). PT1000 jumper must be OFF
M308 S2 Y"mcu-temp" A"MCU"                                          ; configure sensor #2 (internal MCU temp)
M308 S3 Y"drivers" A"Drivers"                                       ; configure sensor #3 (internal TMC driver temp)

; Heaters
M950 H0 C"out0" T0                                                  ; create heater #0
M143 H0 P0 T0 C0 S125 A0                                            ; configure heater monitor #0 for heater #0
M307 H0 R0.669 K0.424:0.000 D3.84 E1.35 S1.00 B0                    ; configure model of heater #0
M950 H1 C"124.out0" T1                                              ; TZ-E3 3.0 heater on the SHT36 10 A output
M143 H1 P0 T1 C0 S285 A0                                            ; configure heater monitor #0 for heater #1
M307 H1 R9.076 K1.767:0.153 D0.47 E1.35 S1.00 B0                    ; TZ-E3 3.0, tuned 2026-12-07 with M303 T0 S250

; Heated beds
M140 P0 H0                                                          ; configure heated bed #0

; Fans & LEDs
M950 F0 C"124.out2" Q250                                            ; part cooling fans (both Dragonburner blowers on out2)
M106 P0 C"Part Fans" S0 L0                                          ; configure fan #0 and name it

M950 F1 C"124.out1" Q250                                            ; heatbreak fan
M106 P1 C"Heatbreak Fan" S0 B0.1 H1 T50 X1                          ; thermostatic: on at full speed when the nozzle is above 50 C

M950 F2 C"out5" Q250                                                ; create 'fan' #2 for LED strip
M106 P2 C"LED Strip" S0                                             ; name it so it shows as a brightness slider in DWC (Default off)

M950 F3 C"out6" Q250                                                ; fan #3: board fan + Pi fan on the same output
M106 P3 C"Board & Pi Fan" H2:3 T35:55 X1                            ; thermostatic on MCU+drivers (35-55 C); daemon.g adds Raspberry Pi cooling

; Tools
M563 P0 D0 H1 F0                                                    ; create tool #0
M568 P0 R0 S0                                                       ; set initial tool #0 (Toolhead) active temp to 0C and standby temp to 0C
M570 H1 P4 T15

; Miscellaneous
M501                                                                ; load saved parameters from non-volatile memory
T0                                                                  ; select first tool
; Neopixels = status lights (painted by sys/daemon.g, controlled with sys/lib/led.g or M1150).
; One strip per toolhead: LEDs 1 and 2 light the nozzle, LED 3 is the logo. All RGBW.
M950 E0 C"124.rgbled" T2 U3                                         ; toolhead T0
;M950 E1 C"125.rgbled" T2 U3                                        ; second toolhead (T1), when fitted
;M950 E2 C"io3.out" T2 U25                                          ; free: 25-LED RGBW strip on IO_3
if !exists(global.ledCount)
    global ledCount = 3                                             ; LEDs on each toolhead strip
if !exists(global.ledStripOfTool)
    global ledStripOfTool = {0, -1}                                 ; strip (M950 E) of each tool, -1 = none
    global ledNozzleCount = 2                                       ; the first ones light the nozzle, the rest are logo
    global ledBrightness = 255                                      ; 0-255, applies to every color
    global ledLogoWhite = 50                                        ; 0-255, the logo while white (it faces your eyes)
    global ledLogoLayer = 2                                         ; print layer where the logo turns red
    global ledPrintLayer = 3                                        ; print layer where everything turns red
    global ledDoneSeconds = 600                                     ; how long it stays green after a print
M98 P"/sys/lib/led_init.g"                                          ; state variables, everything white

; Filament monitor: not installed on the new carriage. When fitted, set global.filamentSensor = true
; and update the pin in sys/lib/filament_sensor.g (e.g. "124.io2.in")
if !exists(global.filamentSensor)
    global filamentSensor = false
;M591 P7 C"124.io2.in" S1 L7 E20 D0                                 ; filament monitor (disabled)
M557 X25:275 Y25:275 S25                                            ; mesh grid, 11 x 11 points (fast with the scanning probe)
M207 S0.8                                                           ; retraction
M572 D0 S0.06                                                       ; default pressure advance (recalibrate)
M556 S100 X-0.25 Y-0.402 Z-0.15                                     ; skew compensation (frame squareness, same for every filament)
M929 P"log.log" S1                                                  ; log to log.log (S0=off,S1=WARN,S2=INFO,S3=DEBUG; keep low to spare the SD card)
M593 P"mzv" F40                                                     ; input shaping, measured 2026-12-08 at 12000 (Y rings at 39 Hz)
