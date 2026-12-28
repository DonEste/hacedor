# Calibración de Hacedor

Velocidad, aceleración, ruido y modo de los motores X/Y: qué está configurado y por qué. Medido entre el 8 y el 11 de
diciembre de 2026 con el micrófono de un PC, el acelerómetro del cabezal y los finales de carrera. Los demás valores
calibrados (extrusor, hotend, sondas, filamento) están al final.

| Documento | Qué tiene |
|---|---|
| Este README | Los valores configurados y la razón de cada uno |
| [METODOLOGIA.md](METODOLOGIA.md) | Cómo se midió y cómo repetirlo |
| [RESULTADOS.md](RESULTADOS.md) | Ruido y vibración por velocidad, límites probados, chopper, corriente |
| [ANALISIS_MODOS.md](ANALISIS_MODOS.md) | Por qué el modo de los motores es fijo y de dónde sale el pitido |
| [Hacedor_calibracion.xlsx](Hacedor_calibracion.xlsx) | La planilla: valores, perfiles, mapas y todas las mediciones |
| [datos/](datos/) | Las mediciones en CSV |
| [herramientas/](herramientas/) | Los scripts que miden y generan la planilla y las gráficas |

> **Corriente de los motores.** Todo se midió con X/Y a **1300 mA**, que es lo que dice `sys/config.g` en este
> repositorio. El 24 de diciembre de 2026 la impresora tenía puestos **1000 mA en X/Y y 700 mA en Z** (cambio manual
> posterior). **A 1000 mA no se ha probado nada de lo que sigue**: menos corriente es menos fuerza y más riesgo de perder
> pasos. Ver [Corriente](#corriente).

## Lo que está configurado

| Qué | Silencioso y Normal | Rapido |
|---|---|---|
| Modo del driver (TMC2209) | stealthChop fijo | spreadCycle fijo |
| Velocidad máxima por motor | **170 mm/s** | **400 mm/s** |
| Aceleración máxima (`M201`) | **12000 mm/s²** | **12000 mm/s²** |
| Jerk (`M566`) | 9 mm/s | 9 mm/s |
| Corriente X/Y (`M906`) | 1300 mA | 1300 mA |
| Chopper | 3:0:5:0 (stealthChop) | 2:2:5:0 |
| Input shaping (`M593`) | mzv 40 Hz | mzv 40 Hz |

`sys/config.g` arranca en el modo silencioso. El G-code de inicio de Orca llama `sys/lib/print_motors.g`, que pasa a
spreadCycle solo con el proceso Rapido; al terminar o cancelar, `stop.g` vuelve a silencioso. A mano: macros `Motors/`.

## Dos ideas para leer los números

**1. Velocidad de motor y velocidad de cabezal no son lo mismo.** En una CoreXY, al moverse en X o en Y los dos motores
van a la velocidad del cabezal. En una diagonal de 45° un solo motor hace el trabajo, **1,41 veces más rápido**, y el
otro queda quieto. Los límites de `M203` y las resonancias son de motor.

**2. Hay tres números distintos:**

| Número | Qué es | Ejemplo en silencioso |
|---|---|---|
| Máximo probado | Lo más exigente que aguantó la prueba sin perder pasos | 200 mm/s, 15000 mm/s² |
| Tope configurado | Lo más que el firmware deja pedir (`M203`, `M201`) | 170 mm/s, 12000 mm/s² |
| Lo que se usa | Lo que pide el laminador para cada tipo de línea | 70 a 120 mm/s, 2000 a 4000 mm/s² |

## Por qué estas velocidades

![Ruido y vibración según la velocidad](graficas/ruido_vibracion.png)

### 170 mm/s por motor en silencioso

Los motores aguantan más (200 mm/s pasaron la prueba larga), pero **desde 170 dejan de ser silenciosos**:

| Velocidad de motor | 160 | **170** | 180 | 190 | 200 | 210 |
|---|---|---|---|---|---|---|
| Ruido sobre la impresora quieta | +3 dB | **+5 dB** | +9 dB | +14 dB | +11 dB | +27 dB |
| Vibración del cabezal | 0,2 g | **0,3 g** | 0,6 g | 1,2 g | 0,8 g | 2,4 g |

Unos 10 dB de más suenan más o menos al doble de fuerte. A 210 mm/s chilla.

### 400 mm/s por motor en Rapido

450 mm/s pasaron la prueba larga (con 15000 mm/s² y jerk 30); 450 era el tope fijado para la prueba, no el límite de los
motores. Se dejan 400, un 11 % por debajo. En spreadCycle el ruido es alto pero parejo (+13 a +22 dB) a cualquier
velocidad, así que no hay una velocidad "silenciosa" que buscar ahí.

### Velocidades de cada perfil de Orca

![Perfiles de Orca](graficas/perfiles.png)

Velocidad de cabezal en mm/s (entre paréntesis, la del motor en una diagonal de 45°, ya recortada por el tope):

| | Silencioso | Normal | Rapido |
|---|---|---|---|
| Pared exterior | 70 (99) | 80 (113) | 150 (212) |
| Pared interior | 90 (127) | 110 (156) | 220 (311) |
| Relleno sólido | 100 (141) | 120 (170) | 220 (311) |
| Relleno | 110 (156) | 120 (170) | 250 (354) |
| Superficie superior | 70 (99) | 80 (113) | 120 (170) |
| Viaje | 120 (170) | 170 (170) | 350 (400) |

- **stealthChop resuena entre 50 y 65 mm/s de motor** (casi 1 g). Por eso las paredes van a 70 u 80: el motor más
  rápido queda siempre por encima de la banda. Una pared a 45 mm/s, que parece más suave, pone ese motor en 45 a 64,
  dentro de ella; fue la primera elección y se corrigió. El motor más lento todavía puede pasar por la banda en algunas
  direcciones.
- **El viaje en Silencioso es 120** para que ni en diagonal pase de 170. En Normal y Rapido el viaje diagonal queda
  recortado por el tope, que no hace daño.
- **Rapido está limitado por el plástico antes que por los motores.** Con ABS (15 mm³/s en su perfil, valor no medido)
  una línea de 0,2 mm de alto no pasa de unos 180 a 200 mm/s: el laminador recorta las velocidades mayores.
- La primera capa de Silencioso (relleno a 45 mm/s) sí cae en la resonancia en diagonal. Bajarla a 35 está pendiente.

## Por qué estas aceleraciones

![Qué combinaciones se probaron](graficas/limites.png)

### 12000 mm/s² como tope

**15000 mm/s² pasó la prueba larga en los dos modos fijos**, sin perder un paso. 15000 era el máximo que se decidió
probar sin vigilancia (el cabezal está en un cambiador de herramientas), así que el límite real está más arriba. Se
dejan 12000, el 80 %.

Antes fueron 8000: con el modo automático (ya descartado) se perdían pasos a 15000 y 300 mm/s. Con modo fijo ese
problema no existe.

### Lo que se usa al imprimir es menos, a propósito

| Dónde | mm/s² | Por qué |
|---|---|---|
| Paredes exteriores y superficie superior | 2000 (Silencioso), 3000 (Normal), 5000 y 3000 (Rapido) | Es lo que se ve: menos aceleración, menos marcas |
| Paredes interiores y relleno | 3000, 4000, 8000 | Solo afecta al tiempo |
| Viaje | 4000, 5000, 8000 | No extruye |
| `M204 P5500 T8000` | 5500 impresión, 8000 viaje | Valor por defecto si el archivo no pide otro |

- Sobre unos **5000 mm/s²** las esquinas empiezan a redondearse con el input shaping actual. Es una **estimación, no una
  medición**.
- El **extrusor** pone otro límite: el firmware frena la aceleración según el jerk del extrusor y el pressure advance.
  Con jerk 2,5 mm/s quedaba en unos 1200 mm/s²; con 15 mm/s (`M566 E900`) ronda los 11500.

## Jerk

9 mm/s, el valor que ya tenía la impresora. En los modos fijos se probó hasta 30 mm/s sin perder pasos, pero más jerk es
más golpe y ruido en cada esquina. Duet sugiere unos 5 mm/s con input shaping: queda por probar.

## Corriente

1300 mA es el valor que ya tenía la impresora y alcanzó para todos los topes, así que no se subió. Se probó **bajarla**
el 8 de diciembre (stealthChop, 5500 mm/s², jerk 9, hasta 190 mm/s):

| Corriente X/Y | 1300 | 1100 | 900 | 700 | 900 más suave (3500, jerk 5) | 1300 otra vez |
|---|---|---|---|---|---|---|
| Pasos perdidos | no | no | no | **0,4 mm** | **0,8 mm** | no |
| Ruido a 190 mm/s (dBA) | -46,5 | -47,1 | -46,7 | -47,0 | -47,0 | -45,8 |

El ruido casi no cambió (menos que lo que varía el micrófono entre dos pruebas iguales), y a 700 mA, y a 900 en la
variante suave, se perdieron pasos. Por eso se dejó 1300. **Con los 1000 mA actuales falta repetir la prueba de pasos** a 170 y 400 mm/s y
12000 mm/s², o volver a 1300.

## Chopper e input shaping

- **Chopper 2:2:5:0** (`M569 ... F2 B2 Y5:0`) solo en spreadCycle: alrededor de 1 dB más callado que el de fábrica,
  sin más vibración.
- **Input shaping mzv 40 Hz:** el eje Y resuena a 39 Hz. Se midió antes de fijar los modos; conviene repetirlo.

## Otros valores calibrados

| Qué | Valor | Cómo |
|---|---|---|
| Pasos del extrusor (`M92 E`) | 558 por mm | Prueba de 100 mm (7-12-2026) |
| Modelo del hotend (`M307 H1`) | En `config.g` | Autoajuste `M303 T0 S250` (7-12-2026) |
| Bobina eddy, nivel de potencia | 14 (`M558.2`) | Macro `Probe Offset/Eddy Drive Level` |
| Altura del TAP (`G31 K0 Z`) | La guardada en `config-override.g` | Prueba del papel, macros `Probe Offset/` |
| Escuadra del marco (`M556`) | X -0,25, Y -0,402, Z -0,15 | Igual para todos los filamentos |
| PETG | 245 °C primera capa, 240 el resto; flujo 0,97; PA 0,05; retracción 0,3 mm | 8-12-2026; PA con patrón a 5000 mm/s² |
| ABS | 250 °C, cama 115 °C, flujo 0,96 | Perfil de Orca; pressure advance pendiente |
| PLA, TPU | Sin calibrar | |

En la impresora, el 24-12-2026, el pressure advance de ABS y PETG estaba en 0,04 y el reposo de la cama en 60 s
(aquí, 0,032 / 0,05 y 300 s).

## Qué no está probado

- Los límites se midieron **sin calentar ni extruir**. Falta evaluar una impresión con estos valores.
- Todo se midió a 1300 mA (ver arriba).
- No se revisó la tensión de las correas. Si se retensan, hay que repetir el mapa de ruido y el input shaping.
- El micrófono (48 kHz) varía unos dB entre sesiones y el acelerómetro mide hasta 400 Hz.
- Pendiente: jerk 5 a 6, torre de aceleración para las marcas en esquinas, y reducir el pitido de spreadCycle.
