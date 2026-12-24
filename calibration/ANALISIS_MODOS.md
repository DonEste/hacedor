# stealthChop, spreadCycle y el pitido agudo

Análisis del 11 de diciembre de 2026, hecho después de notar ruidos raros al cambiar de modo y marcas en una pieza.

## Qué se cambió a raíz de esto

La primera calibración adoptó el **modo automático** (`M569 ... D3 V94`): stealthChop hasta unos 96 mm/s de motor y
spreadCycle por encima. Se eligió midiendo pasos perdidos, ruido y vibración en movimientos de prueba, **sin mirar la
superficie de una pieza**. Se reemplazó por **un modo fijo por perfil**:

| Perfil | Motores | Tope por motor |
|---|---|---|
| Silencioso y Normal | stealthChop fijo (`D3 V0`) | 170 mm/s |
| Rapido | spreadCycle fijo (`D2`) | 400 mm/s |

## Por qué el cambio de modo era un problema

![Cuántas veces cambiaba de modo](graficas/cambios_de_modo.png)

Con el umbral en 96 mm/s, casi cada esquina, línea de relleno y viaje lo cruza. Estimación sobre archivos reales, con
un modelo del planificador que reproduce los tiempos de Orca con 1 a 3 % de error: unos **1,4 millones de cambios** en
una impresión de 10 h 42 (unos 2200 por minuto).

| Fuente | Qué dice |
|---|---|
| Datasheet TMC2209 rev. 1.09, cap. 6.5 | Al pasar de modo de voltaje (stealthChop) a modo de corriente (spreadCycle) hay un tirón de corriente, que crece con la velocidad a la que se cambia. Recomienda un umbral de velocidad baja; 96 mm/s son unas 143 RPM con 40 mm por vuelta |
| Mismo capítulo | Si la velocidad cambia bruscamente mientras el chopper está en el otro modo, se pueden perder pasos |
| Registro `TPWMTHRS` (cap. 5.2) | La comparación tiene una histéresis de 1/16: sube a spreadCycle sobre ~102 mm/s y vuelve bajo ~96 |
| Diccionario G-code de Duet (`M569`) | `D3` es stealthChop, `D2` spreadCycle; en `D3`, `V0` significa que nunca cambia |

Que las marcas de la pieza vinieran del cambio es coherente con esto, pero no se demostró con una comparación impresa.

El modo se puede comprobar con `M569.2 P0.5 R111`: el bit 30 del registro `0x6F` vale 1 en stealthChop.

## El pitido agudo de spreadCycle

![Ruido por bandas](graficas/ruido_agudo.png)

Es el chopper, y suena **incluso con los motores parados**. Sobre stealthChop: 8 a 12 kHz **+23 dB**, 12 a 16 kHz
**+38 dB**, 16 a 20 kHz **+26 dB**. El nivel en dBA muestra solo +12 porque pondera poco las frecuencias altas.

- Los ajustes del chopper probados cambian 1 a 2,5 dB; ninguno lo quita.
- En movimiento hay además un tono que sigue la velocidad (unas 10 veces la velocidad en Hz: 2,2 kHz a 220 mm/s). Es el
  canto mecánico del motor y el chopper no lo cambia.
- No se sabe si un chopper más rápido (`TOFF=1`) lo sacaría del rango audible: el micrófono no ve sobre 24 kHz.

Lo que más pesa es no usar spreadCycle donde no hace falta: por eso Normal quedó en stealthChop.

## Lo que costó en tiempo

![Tiempo estimado por perfil](graficas/tiempos_por_perfil.png)

Estimación para la misma pieza. La gráfica es del momento de decidir: "actual" y "de hoy" son los perfiles anteriores.
Normal en stealthChop fijo tarda un 10 % más que el automático.

## Pendiente

1. Probar `1:2:0:0`, `1:3:0:0`, `2:2:0:0` y `2:3:0:0` con varias grabaciones cada uno, y ver si el micrófono puede
   grabar a 96 kHz. Meta: 3 dB menos entre 8 y 20 kHz sin más vibración ni temperatura.
2. Menos corriente solo en Rapido (con prueba de pasos).
3. Mecánica: correas, amortiguadores bajo los motores, tornillos de poleas y paneles.
4. Jerk de 9 a 5 o 6 mm/s y volver a medir el input shaping con cada modo fijo.
