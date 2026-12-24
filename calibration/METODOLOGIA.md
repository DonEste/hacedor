# Cómo se calibró

## Equipo

| | |
|---|---|
| Impresora | CoreXY, Duet 3 Mini 5+ (RepRapFirmware 3.7.0, modo SBC), TMC2209 a 24 V |
| Motores X/Y | 42HS60-1504JA05-D20 |
| Cabezal | Toolboard SHT36 Max V3 con acelerómetro |
| Oído | Micrófono USB de un PC, 48 kHz, cerca de la impresora |
| Pasos perdidos | Los propios finales de carrera de X e Y |
| Control | Un script en el PC por la API HTTP de la impresora ([herramientas/mic_cycle.py](herramientas/mic_cycle.py)) |

Nada se calentó ni se extruyó: solo movimientos.

## Cómo se detectan los pasos perdidos

Antes de cada tanda se guarda dónde disparan los finales de carrera de X e Y. Después de cada prueba se vuelve a tocar
cada uno (`G1 H3`) y se compara. Más de **0,15 mm** de diferencia en cualquiera cuenta como pérdida de pasos
(`sys/lib/cal_check.g`).

## Tipos de prueba

| Prueba | Qué hace | Qué se anota |
|---|---|---|
| Quieta | Motores parados y energizados | Ruido de fondo: la referencia de 0 dB |
| Ruido | Pasadas largas a velocidad constante en X, en Y y en diagonal, a 3000 mm/s² (`cal_sweep.g`) | Ruido, tono principal y vibración del cabezal |
| Búsqueda | Un ciclo de unos 10 s parecido a imprimir: tramos largos, de 40, 8 y 2 mm, y viajes (`cal_moves.g`) | Pasos perdidos |
| Prueba larga | El mismo ciclo repetido unos 10 minutos con la mejor combinación | Pasos perdidos |

- **Ruido:** nivel ponderado A (dBA) de la mediana de bloques de 100 ms, contado sobre la impresora quieta en
  stealthChop. 3 dB es un cambio pequeño; 10 dB suena más o menos al doble.
- **Vibración:** valor RMS del acelerómetro (en g) en los tramos sin aceleración.
- **Pitido agudo:** análisis aparte del audio grabado, por bandas de 0,5 a 23 kHz, contra la impresora quieta
  ([hf_analysis.py](herramientas/hf_analysis.py)).

## Fases

| Fase | Qué se hizo | Resultado |
|---|---|---|
| 0 | Validar el método | El ruido repite con ±1 dB y la vibración con ±8 % dentro de una sesión. `M203` limita cada motor |
| 1 | Mapa de ruido en stealthChop | Resonancia 55 a 65; tranquilo hasta 45, 70 a 100 y 140 a 170; 210 a 220 muy malo |
| 2 | Mapa en spreadCycle | Parejo hasta 220 |
| 3 | Ajustes del chopper de spreadCycle | 2:2:5:0 |
| 4 | Máximos en spreadCycle: velocidad, luego aceleración, luego jerk | 450, 15000 y 30 juntos, prueba larga pasada |
| 5 | Lo mismo en stealthChop | 200, 15000 y 30, prueba larga pasada |
| 6 | Modo automático (cambia de modo según la velocidad) | Perdía pasos; adoptado al principio con 8000 y descartado después |
| 7 | Aplicar a `config.g` y Orca, input shaping | |
| 8 | Modos fijos (11-12-2026) | Ver [ANALISIS_MODOS.md](ANALISIS_MODOS.md) |

La velocidad se subió desde valores conservadores, luego la aceleración a varias velocidades, luego el jerk, parando en
la primera combinación que perdiera pasos. Los topes fijados de antemano fueron 450 mm/s, 15000 mm/s² y jerk 30 mm/s:
todo lo que se probó en modo fijo llegó a esos topes, así que **no se conoce el límite real**.

## Seguridad

[watchdog.py](herramientas/watchdog.py) vigila mientras se prueba: detiene la tanda si el micrófono oye un ruido muy
fuerte y sostenido (golpe o motor trabado), si la placa se calienta, si el firmware informa una falla o si hay un
trabajo de impresión. En una falla grave manda parada de emergencia (`M112`) y reinicia la placa. Además:

- Nunca con una impresión en curso ni con calentadores encendidos.
- Todos los movimientos lejos del marco (entre 60 y 240 mm).
- Se puede parar creando un archivo `STOP` junto al script.

## Límites del método

- Hasta mitad de la fase 4, la comprobación de pasos leía el resultado de la prueba anterior (error del programa, ya
  corregido). Los máximos se confirmaron después con pruebas largas ya corregidas.
- El micrófono varía unos dB entre sesiones; una tanda con ruido ambiente no se usa en los mapas.
- El acelerómetro mide hasta 400 Hz y el micrófono no ve nada sobre 24 kHz.

## Cómo repetirlo

**Sin PC (solo pasos perdidos):** macros `Calibration/2` a `6` de la impresora, con la cama vacía. Resultados en
`/sys/limitfinder.txt`. La macro `1 - Resonance Test` mide la frecuencia para el input shaping.

**Con ruido y vibración:** los scripts de [herramientas/](herramientas/README.md).

**Cuándo repetirlo:** si se cambia la corriente, los motores, las correas o poleas, el peso del cabezal o el marco.
