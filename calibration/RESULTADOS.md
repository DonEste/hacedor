# Resultados

Medidos el 8 y 9 de diciembre de 2026 con 1300 mA en X/Y. 469 mediciones en
[datos/measurements.csv](datos/measurements.csv); las mismas, ordenadas, en
[Hacedor_calibracion.xlsx](Hacedor_calibracion.xlsx). Las velocidades son **de motor**.

## Ruido y vibración por velocidad

Promedio de X e Y a 3000 mm/s². Ruido en dB sobre la impresora quieta en stealthChop.

| mm/s | stealthChop dB | stealthChop g | | mm/s | spreadCycle dB | spreadCycle g |
|---|---|---|---|---|---|---|
| 30 | +1 | 0,12 | | 60 | +15 | 0,18 |
| 45 | +5 | 0,19 | | 100 | +16 | **0,58** |
| 50 | +10 | 0,38 | | 120 | +15 | 0,20 |
| **60** | **+17** | **0,90** | | 160 | +13 | 0,20 |
| 70 | +7 | 0,29 | | 170 | +14 | 0,25 |
| 90 | +4 | 0,21 | | 200 | +16 | 0,26 |
| 100 | +7 | 0,35 | | 220 | +19 | 0,23 |
| 120 | +9 | 0,38 | | 250 | +18 | 0,21 |
| 150 | +4 | 0,20 | | 280 | +22 | 0,18 |
| 160 | +3 | 0,22 | | 300 | +21 | 0,21 |
| 170 | +5 | 0,32 | | 330 | +20 | 0,33 |
| 180 | +9 | 0,61 | | 360 | +16 | 0,22 |
| **190** | **+14** | **1,17** | | 400 | +17 | 0,23 |
| **210** | **+27** | **2,40** | | 450 | +18 | 0,26 |
| **220** | **+29** | **2,68** | | | | |

spreadCycle **quieto** ya suena +12 dB: es el pitido del chopper, no el movimiento.

## Límites probados sin perder pasos

| Modo | Máximo que pasó la prueba larga | Qué lo limitó |
|---|---|---|
| spreadCycle fijo | 450 mm/s, 15000 mm/s², jerk 30 | El tope fijado para la prueba |
| stealthChop fijo | 200 mm/s, 15000 mm/s², jerk 30 | El tope fijado; desde 210 chilla |
| Automático a ~96 mm/s (`V94`) | 450 mm/s, 9000 mm/s², jerk 10 | Perdió 0,8 mm a 300 mm/s y 15000 |
| Automático a ~170 mm/s (`V55`) | (no llegó a la prueba larga) | Perdió 0,4 mm a 300 mm/s y 6000 |

Las únicas pérdidas de pasos de la búsqueda de límites fueron con cambio automático de modo.

## Chopper de spreadCycle

`toff:tblank:hstart:hend`. El de fábrica es 3:0:5:0.

- **2:2:5:0** (elegido): en 15 comparaciones a igual velocidad y dirección, en promedio 1 dB más callado.
- Otros probados a 60, 100 o 120 y 200 mm/s (2:1:5:0, 2:2:0:0, 2:3:5:0, 3:1:5:0, 3:2:0:0, 3:2:4:4, 3:2:5:0,
  4:2:5:0, 5:2:5:0): ninguno fue claramente mejor. 2:2:0:0 baja 1 a 2,5 dB la banda del pitido y queda por
  confirmar. `TOFF` 4 y 5 desplazan el pitido hacia donde se oye más.
- Ninguno elimina el pitido agudo ([ANALISIS_MODOS.md](ANALISIS_MODOS.md)).

## Corriente reducida

[datos/corriente_reducida.csv](datos/corriente_reducida.csv). stealthChop, 5500 mm/s², jerk 9, hasta 190 mm/s.

| Ajuste | Ruido a 30 / 90 / 190 mm/s (dBA) | Vibración al frenar X / Y (g) | Desvío X / Y (mm) |
|---|---|---|---|
| 1300 mA | -58,1 / -53,5 / -46,5 | 0,50 / 0,40 | -0,01 / -0,01 |
| 1100 mA | -60,0 / -54,4 / -47,1 | 0,48 / 0,61 | 0,00 / 0,01 |
| 900 mA | -58,9 / -55,3 / -46,7 | 0,59 / 0,73 | 0,00 / 0,01 |
| 700 mA | -60,7 / -55,7 / -47,0 | 0,78 / 0,84 | **0,41 / -0,39** |
| 900 mA, 3500 y jerk 5 | -60,1 / -53,5 / -47,0 | 0,61 / 0,57 | **-0,81** / 0,09 |
| 1300 mA repetido | -61,2 / -53,6 / -45,8 | 0,31 / 0,43 | 0,01 / 0,12 |

Las dos filas de 1300 mA son el mismo ajuste y difieren hasta 3 dB: esa es la repetibilidad del micrófono. Las
diferencias de ruido entre corrientes son de ese orden o menores. Que la prueba suave perdiera más que la normal no tiene
explicación medida; es otra razón para no confiar en el margen por debajo de 1100 mA.
