# Hacedor: arquitectura de la impresora

Estado al 2026-12-13. Un solo cabezal (Dragonburner sobre StealthChanger).
Si cambias el cableado o `config.g`, actualiza este documento.

## 1. Sistema

| Parte | Qué es |
|---|---|
| Placa principal | Duet 3 Mini 5+, RepRapFirmware 3.7.0, en modo SBC |
| Computador | Raspberry Pi 3 B+, con DSF y DWC 3.7.0, conectado a la Duet por cable plano (SPI) |
| Placa del cabezal | Fly-SHT36 Max V3, dirección CAN **124**, firmware 3.7.0 |
| Cinemática | CoreXY, gantry móvil con 4 motores Z (nivelado cuádruple) |
| Plugins | SbcPowerButton (apagar o reiniciar desde DWC), DuetPiManagementPlugin |

```
 DWC (navegador) ── red ── Raspberry Pi ── SPI ── Duet 3 Mini 5+ ── CAN ── SHT36 (cabezal)
```

## 2. Coordenadas y orientación (mirando la impresora de frente)

- **0,0** está adelante a la izquierda (cerca de la puerta).
- **+X** mueve el cabezal a la **derecha**.
- **+Y** mueve el cabezal hacia **atrás**.
- **+Z** **aleja** la boquilla de la cama.
- Topes: X en el máximo (derecha), Y en el máximo (atrás). Z no tiene tope: usa el TAP.
- Recorrido configurado: X 0–300, Y 0–300, Z 0–250.
- Medido: en 0,0 la boquilla queda unos 2 mm a la izquierda de la cama y 2 mm hacia dentro del
  borde delantero. Se decidió no corregirlo.

```
                         ATRÁS  (+Y)
      Z 0.1 (-50,350)                    Z 0.0 (350,350)
            ●                                  ●
               ┌────────────────────────────┐  ← tope Y (atrás)
               │ (0,300)          (300,300) │
               │                            │
   IZQUIERDA   │          (150,150)         │   DERECHA (+X)
               │                            │   tope X (derecha)
               │ (0,0)              (300,0) │
               └────────────────────────────┘
            ●                                  ●
      Z 0.3 (-50,-50)                    Z 0.2 (350,-50)
                         FRENTE  (tú)
```

## 3. Motores

| Driver | Eje | Posición | Sentido (`M569 S`) | Corriente | Pasos/mm |
|---|---|---|---|---|---|
| 0.0 | Z | atrás derecha | S0 | 900 mA | 400 |
| 0.1 | Z | atrás izquierda | S1 | 900 mA | 400 |
| 0.2 | Z | adelante derecha | S1 | 900 mA | 400 |
| 0.3 | Z | adelante izquierda | S0 | 900 mA | 400 |
| 0.5 | X (CoreXY) | por confirmar | S1 | 1300 mA | 80 |
| 0.6 | Y (CoreXY) | por confirmar | S0 | 1300 mA | 80 |
| 124.0 | Extrusor Sherpa Micro (en el cabezal) | cabezal | S1 | 650 mA | **558** (calibrado con 100 mm) |

- En CoreXY, los motores 0.5 y 0.6 se mueven **juntos** tanto en X como en Y.
- Para saber dónde está el motor 0.5: `G91`, luego `G1 H2 X10 F1500`, luego `G90`. El motor que gira
  es el 0.5 (el cabezal se mueve en diagonal).
- Los puntos `M671` (●) son los apoyos del gantry, 50 mm fuera de la cama, en el orden 0.0, 0.1, 0.2, 0.3.

## 4. Qué se conecta a qué

### Placa principal (Duet 3 Mini 5+)

| Conector | Qué tiene |
|---|---|
| `out0` | Calentador de la cama |
| `temp0` | Termistor de la cama (100K, B4725) |
| `io0.in` | Tope **Y** |
| `io1.in` | Tope **X** |
| `out5` | Barra LED simple (aparece como ventilador 2, "LED Strip") |
| `out6` | Ventilador de la placa **y** de la Raspberry (ventilador 3) |
| `io3.out` | Libre; usado en pruebas con una tira de 25 LEDs WRGB |
| NEOPIXEL (`led`) | Libre; necesita 5 V externos en EXT 5V |
| CAN | Placa del cabezal |

### Placa del cabezal (SHT36 Max V3, `124.`)

| Conector | Qué tiene |
|---|---|
| `124.0` | Motor del extrusor |
| `124.out0` | Calentador del hotend TZ-E3 3.0 |
| `124.temp0` | Termistor de la boquilla (ATC 104NT; jumper PT1000 **quitado**) |
| `124.temp1` | Termistor de la bobina eddy |
| `124.out1` | Ventilador del disipador (ventilador 1; se enciende sobre 50 °C) |
| `124.out2` | Ventiladores de capa (ventilador 0) |
| `124.io1.in` | Sensor **TAP**. Lee 0 en reposo y 1 al levantarse la boquilla |
| `124.io0.in` | Libre |
| `124.io2.in` | Libre (previsto para el sensor de filamento) |
| `124.rgbled` | 3 Neopixels del Dragonburner: luces de estado (tira 0, `M950 E0`; ver sección 8) |
| `124.i2c.ldc1612` | Bobina eddy integrada |
| Acelerómetro | Integrado (orientación `I16`) |

## 5. Sondas

| | K0: TAP | K1: bobina eddy |
|---|---|---|
| Uso | Cero de Z (solo en el centro) | Nivelado del gantry y mesh de la cama |
| Offset X, Y desde la boquilla | 0, 0 (la boquilla es la sonda) | **X −25, Y +10** (25 mm a la izquierda, 10 mm atrás) |
| Altura de disparo | −1,12 mm (medida con papel; manda `config-override.g`) | 4 mm (altura de escaneo) |
| Toques | 2 (500 y 150 mm/min, tolerancia 0,05) | escaneo continuo |

**Importante sobre el offset de la bobina:** para que la *bobina* quede sobre un punto, la *boquilla*
va 25 mm más a la derecha y 10 mm más adelante. Por eso, durante el mesh, el recorrido del cabezal se
ve corrido. Es normal. El homing usa el TAP y no tiene corrimiento.

**Corrección de esquinas:** la bobina lee las esquinas distinto que el TAP (hasta 0,1 mm entre izquierda
y derecha). `truelevel.g` lo compensa con los valores `H` (medidos el 2026-12-08, cama a 60 °C). Se vuelven
a medir con la macro **Eddy Levelling Test**. El mesh no tiene esa compensación.

**Bobina eddy:** nivel de potencia 14 (`M558.2 K1 S14 R219547`). Con la boquilla a menos de 3 mm de la cama
lee 999999 (inválido), por eso escanea a 4 mm y se calibra entre 3,2 y 4,8 mm. Subir el montaje de la
bobina permitiría escanear más cerca.

**Importante sobre el TAP:** dispara cerca de 1 mm *bajo* el cero. La altura de aproximación (`M558 H`) se
cuenta desde el disparo, así que se calcula como `altura libre - altura de disparo`.

## 6. Secuencias

| Orden | Archivo | Qué hace |
|---|---|---|
| `G28` | `homeall.g` | Sube Z 10 mm, homing de X e Y, y Z tocando con el TAP en el centro |
| `G32` | `bed.g` | Calienta la cama si está fría y, a mano, la boquilla a 140 °C; hace homing, nivela el gantry y hace el mesh |
| (desde G32) | `truelevel.g` | `G28`, calibra la bobina y mide 4 esquinas sin contacto, hasta 3 pasadas. Respaldo con TAP: `truelevel_tap.g` |
| `G29` | `mesh.g` | TAP fija Z en el centro, calibra la bobina contra ese cero y escanea 11 × 11 puntos (25–275 mm) |
| Inicio de impresión | `lib/print_start.g` | Cama, reposo de 300 s si es de 90 °C o más, boquilla a 140 °C, `G32`, temperatura final y purga |
| Pausa | `pause.g` | Retrae 2 mm, sube, aparca adelante y deja la boquilla a 170 °C |
| Reanudar | `resume.g` | Recupera la temperatura de impresión, vuelve al punto y devuelve los 2 mm |
| Cargar / descargar | `lib/filament_load.g`, `lib/filament_unload.g` | A temperatura de impresión. Durante una pausa dejan la boquilla a 170 °C en vez de apagarla |
| Fin de impresión | `stop.g` | Aparca atrás a la derecha y apaga calentadores |

El homing de Z se niega a bajar con la boquilla a más de 180 °C.

Temperaturas de boquilla por material (carga y descarga): PLA 200, PETG 240, ABS 250, TPU 220 (sin calibrar).
En Orca, ABS imprime a 250 °C con la cama a 115 °C.

PETG calibrado el 2026-12-08: 245 °C la primera capa y 240 el resto, flujo 0,97, pressure advance 0,05
(`filaments/PETG/config.g`) y retracción 0,3 mm (en el perfil de impresora de Orca, vale para todos).

### Velocidad y aceleración X/Y (medido el 2026-12-08 y 09)

Por qué cada valor, cómo se midió y todos los datos: [calibration/](../calibration/README.md).

- En `config.g` (modo silencioso fijo): **170 mm/s por motor, 12000 mm/s², jerk 9 mm/s**, impresión 5500 y viaje 8000. El proceso Rapido sube a 400 mm/s en spreadCycle fijo. Orca tiene los límites de 400 mm/s.
- Motores X/Y con **un modo fijo, sin cambio de modo mientras se mueve** (decidido el 2026-12-11): el modo automático
  (`V94`, cambia a ~96 mm/s de motor) cruzaba el umbral unas mil veces por minuto en una impresión y hacía ruidos raros y
  marcas en la pieza. El datasheet del TMC2209 (cap. 6.5) avisa de que cambiar de modo en movimiento produce un tirón de
  corriente que crece con la velocidad. Por defecto stealthChop fijo (`M569 P0.x D3 V0 F3 B0 Y5:0`); el proceso Rapido
  usa spreadCycle fijo (`D2`). Con el automático: 450 mm/s y 9000 pasaban la prueba larga, 15000 perdía pasos, y cambiar
  a unos 170 mm/s (`V55`) perdía pasos ya con 6000.
- Probado por separado, con prueba larga: fuerte 450 mm/s, 15000 y jerk 30 (topes impuestos, no el límite real);
  silencioso 200 mm/s, 15000 y jerk 30. Desde 210 mm/s el silencioso chilla y vibra mucho.
- Ruido: el silencioso tiene una resonancia fuerte entre 50 y 65 mm/s **de motor** (1 g); en una diagonal un motor va
  1,41 veces más rápido que el cabezal, así que a 45 mm/s de cabezal ya entra. Pasa de 180 mm/s: +9 dB, 190: +14 dB y
  1,2 g, 210: chilla. Por eso el tope silencioso es 170. El fuerte (spreadCycle) suena en 8–20 kHz con un pico en
  12–16 kHz, incluso parado, y no hay ajuste del chopper que lo quite (ver [calibration/ANALISIS_MODOS.md](../calibration/ANALISIS_MODOS.md)).
- Macros `Motors/`: **1 - Silent only (default)** (170 mm/s), **2 - Strong only** (400 mm/s) y **3 - Automatic (not for
  printing)**, solo para experimentos. Anotan el modo en `global.motorMode`.
- El G-code de inicio de Orca llama `sys/lib/print_motors.g`: con el proceso **Rapido** (`S2`) imprime en spreadCycle
  fijo; con los demás (`S1`, Silencioso y Normal) en stealthChop fijo. Al terminar o cancelar, `stop.g` vuelve a
  silencioso. Los archivos laminados antes del 2026-12-11 llevan `S0` o `S1`: se imprimirían en silencioso con tope de
  170 mm/s, así que hay que laminarlos de nuevo.
- La bobina barre la cama a 190 mm/s pedidos y `mesh.g` lo hace con 5500 mm/s².
- Los traslados de home, nivelación, pausa, reanudar y fin van a 133 mm/s (`F8000`, `T8000`). Al terminar aparca en X295 Y295.
- Jerk del extrusor 900 mm/min (15 mm/s), en `config.g` y en Orca. El firmware limita la aceleración al extruir
  según ese jerk y el pressure advance: con 150 y PA 0,06 quedaba en unos 1200 mm/s².
- Búsqueda de límites a mano en `macros/Calibration/` (lógica en `sys/lib/cal_*.g`, resultados en
  `/sys/limitfinder.txt`): 2 a 5 en modo fuerte y 6 en silencioso; al terminar dejan el modo silencioso por defecto. `D1` hace una prueba en seco. `M` no sirve como
  nombre de parámetro.

## 7. Archivos y macros

- `sys/config.g`: configuración principal.
- `sys/config-override.g`: lo que guarda `M500` (offsets de las sondas y modelos de calentador).
  **Tiene prioridad sobre `config.g`**: si cambias un offset en `config.g`, guarda también con `M500 P31`.
- `sys/daemon.g`: bucle de fondo que pinta las luces de estado y, cada 15 s, llama `sys/lib/pi_fan.g`
  (ventilador de la Raspberry según su temperatura).
- `sys/M1150.g`: el comando `M1150` para las luces.
- `sys/lib/`: luces (`led.g`, `led_init.g`), calentamiento, carga y descarga de filamento, inicio de impresión.
- `filaments/ABS, PETG, PLA, TPU`: pressure advance y temperaturas por material. El *skew* (escuadra del
  marco) está en `config.g`, igual para todos.
- Macros `Probe Offset/`:
  - **Eddy Levelling Test**: compara la bobina con el TAP en las esquinas.
  - **Step 1 - Paper Test** y **Step 2 - Measure And Save**: miden la altura del TAP.
  - **Step 1** muestra Z 3 mm más alto que lo real, para poder bajar con los botones de DWC.
  - **Eddy Drive Level**: busca el nivel de la bobina y lo informa; para usarlo hay que copiarlo a la línea
    `M558.2` de `config.g`.
- Otras macros: LEDs On / Off / Demo / Color Test, Move To Front, Filament Sensor On / Off (sin efecto hasta instalar el sensor).
- Neopixels del cabezal: activos, como luces de estado (sección 8).
- Sensor de filamento: soporte listo pero desactivado (`global.filamentSensor` y líneas comentadas en `config.g`).

## 8. Luces de estado

Cada cabezal tiene 3 Neopixels RGBW en serie: **el LED 1 y el 2 apuntan a la boquilla** y **el LED 3 es el
logo** (arriba). Se encienden en blanco al encender la impresora y después muestran lo que está haciendo. El logo en
blanco va **atenuado** (`ledLogoWhite`), porque apunta a los ojos; con cualquier otro color va al máximo.

| Qué está pasando | Boquilla (LED 1 y 2) | Logo (LED 3) |
|---|---|---|
| Reposo, inicio y primera capa | blanco total (RGB + W) | blanco atenuado |
| Capa 2 | blanco | **rojo** |
| Capa 3 en adelante (imprimiendo) | **rojo** | **rojo** |
| Calentando la cama o la boquilla (fuera de las capas) | naranjo respirando | naranjo respirando |
| Llegó a la temperatura (20 s) o impresión terminada (10 min) | verde | verde |
| Homing | cian | cian |
| Nivelado del gantry y mesh | azul | azul |
| Calibración (PID, resonancia, límites, bobina eddy) | magenta | magenta |
| Prueba del papel (altura del TAP) | blanco | magenta |
| Cargar o descargar filamento | blanco | amarillo |
| Te necesita: pausa o pregunta en pantalla | blanco | amarillo parpadeando |
| Falla: calentador, impresión abortada o error | rojo parpadeando | rojo parpadeando |
| Apagadas a mano | apagado | apagado |

- Cancelar una impresión vuelve a blanco (no a verde).
- La falla parpadea hasta una nueva impresión o `LEDs On`; la de un calentador, hasta borrarla (`M562`).
- Si la placa del cabezal no responde o hay parada de emergencia, las luces no se pueden actualizar.

### Mandarlas a mano

| En la consola | Qué hace |
|---|---|
| `M1150 S"white"` (`"red"`, `"green"`, `"blue"`, `"off"`) | Deja ese color en todos los cabezales |
| `M1150 S"off" T1` | Igual, pero solo en el cabezal `T1` (como `M104 T1`) |
| `M1150 S"auto"` | Vuelve a automático |
| `M1150` | Dice qué muestra cada cabezal |

Macros: **LEDs On** (vuelve a automático y enciende la barra), **LEDs Off** (apaga hasta `LEDs On` o una
nueva impresión), **LEDs Demo** (recorre los estados, sin mover ni calentar) y **LEDs Color Test**.
`M150` directo funciona, pero se repinta con el siguiente cambio de estado.

### Cómo funciona

- `sys/daemon.g` mira la impresora (impresión, capa, calentadores, pausa, mensajes) y es **el único que
  pinta**. Las macros solo avisan: `M98 P"/sys/lib/led.g" S"homing"` … `S"standby"` (ver el encabezado de `led.g`).
- La capa sale de las marcas `;LAYER_CHANGE` que Orca escribe en el archivo. Un archivo sin esas marcas
  se queda en blanco durante toda la impresión.
- Ajustes en `config.g`: `ledBrightness`, `ledLogoWhite` (logo en blanco, 0 a 255; 50 se ve más o menos a media
  intensidad), `ledLogoLayer`, `ledPrintLayer`, `ledDoneSeconds`. Los colores de cada estado están en las tablas
  `nozzle` y `logo` de `daemon.g`.
- **Respiración:** sube de apagado al máximo y vuelve a apagarse, unos 3,5 s por ciclo, sin pausas. El firmware
  aplica el brillo de forma lineal y el ojo no: cerca de apagado un paso se nota mucho y cerca del máximo casi nada.
  Por eso `daemon.g` calcula al arrancar una curva de 48 niveles (luminosidad CIE 1931). Un cambio de
  `ledBrightness` afecta a la respiración al recargar `daemon.g`. Con dos cabezales respirando a la vez cada ciclo
  tarda más.
- Después de editar `daemon.g`: `set global.daemonReload = true`.
- Un cambio tarda hasta 1,5 s en verse, o hasta una respiración completa mientras calienta. No frena los motores.
  En modo SBC cada línea de `daemon.g` cuesta unos milisegundos, así que el bucle está escrito para ejecutar pocas:
  en reposo usa cerca del 3 % de un núcleo de la Raspberry y respirando entre 32 y 40 %. Conviene mantenerlo así si
  se le agregan cosas.

### Segundo cabezal (cuando se instale)

1. La segunda placa va en otra dirección CAN (por ejemplo `125`) y con la misma versión de firmware.
2. En `config.g`, descomentar `M950 E1 C"125.rgbled" T2 U3` y poner `global ledStripOfTool = {0, 1}`.
3. En `config.g`, esperar también esa placa al arrancar (`while #boards < 3`).
4. Con su herramienta `T1` definida (`M563 P1`), tiene luces propias (`M1150 ... T1`), respira cuando calienta
   **su** boquilla y muestra los estados de la máquina igual que `T0`.

Por decidir entonces: si el cabezal estacionado debe quedar apagado o tenue mientras imprime el otro.

## 9. Cuidados

- **La alimentación de la Raspberry va justa:** el registro muestra avisos de bajo voltaje (`Undervoltage detected`)
  desde antes de las luces de estado, y aparecen también con más carga de procesador. Conviene revisar su fuente de
  5 V y el cable. Se consulta con `vcgencmd get_throttled` (distinto de `0x0` = hubo avisos).
- Apaga con el botón de apagado de DWC (*Shut down*) y espera antes de cortar la corriente. Un corte
  brusco ya dejó archivos vacíos en la tarjeta una vez.
- No reinicies (`M999`) ni apagues con una impresión en curso o calentadores encendidos.
- Si el cable del TAP se suelta, la impresora lo lee como activado y no baja.
- Al actualizar el firmware, la placa del cabezal (SHT36) se actualiza **aparte**: su archivo
  `Duet3Firmware_SHT36MAX3.uf2` no viene con los paquetes de Duet ni está en `firmware/`. Las dos placas
  deben quedar en la misma versión.

## 10. Pendiente (calibración, necesita impresiones)

1. Probar a mano, mirando: `G32`, cargar y descargar filamento, y pausar / reanudar.
2. Primera capa de prueba para confirmar la altura del TAP y la línea de purga.
3. Impresión de confirmación con los límites nuevos (nada se probó calentando ni extruyendo), mirando de paso el input shaping (`mzv` 40 Hz, medido a 8000 mm/s²). Revisar también las esquinas con las aceleraciones nuevas. La vibración de 190 Hz del modo silencioso es de milésimas de milímetro. No bajar la corriente de X/Y (1300 mA): con 900 y 700 mA se perdieron pasos y el ruido no bajó (prueba del 2026-12-08).
4. Pressure advance de PLA, ABS y TPU (los actuales son del cabezal anterior).
5. Flujo máximo de PETG, calibrar los otros materiales y volver a medir el skew.
6. Confirmar la posición de los motores 0.5 y 0.6.

Hecho el 2026-12-07: nivelado del gantry, primer mesh con la bobina (11 × 11, desviación 0,066 mm),
Home X / Home Y por separado, ajuste del hotend (`M303 T0 S250`; estable a 220 °C) y pasos del extrusor.

Al guardar ajustes usa siempre `M500 P31`; `M500` a secas borraría los offsets de las sondas.
