# Exportador a FALTASPR (Pieza 5)

`src/anexo2/paradox.py` (formato Paradox 4.x, solo biblioteca estándar) y `src/anexo2/exportador.py` (validación y escritura).

```python
from anexo2.exportador import exportar_mes, leer_faltaspr
exportar_mes(filas, "salida/FALTASPR.DB")   # escribe también salida/FALTASPR.PX; no sobrescribe
leer_faltaspr("salida/FALTASPR.DB")
```

Línea de órdenes, con un CSV de los 16 campos: `PYTHONPATH=src python -m anexo2.exportador datos-sinteticos/FALTASPR_SINTETICO.csv salida/FALTASPR.DB --anno 2025 --mes 9`.
Pruebas: `python -m unittest discover -s tests -t .`

## Qué hace
- Solo **añade filas**: crea un `.DB` nuevo con las filas de **un mes**; no lee ni modifica la base real ni el historial. Jefatura lo fusiona con copias de seguridad.
- Rechaza (sin escribir nada): clave primaria repetida (`Anno, Mes, Diac, Diaf, Profesor, Sesioninicio`), filas de más de un mes, valores fuera de rango o que no caben (Profesor ≤ 4, Sesión ≤ 2, Motivo ≤ 4 caracteres ASCII), horas negativas, lista vacía y destino existente.
- Escribe a ficheros temporales y los renombra al final: un fallo no deja `.DB` sin `.PX` ni ficheros a medias.
- Las filas se guardan ordenadas por clave primaria, como hace Paradox.

## Formato (resumen)
Registro de 36 bytes; cabecera de 2048; bloques de 2048 con 6 bytes de cabecera (siguiente, anterior, desplazamiento del último registro) y 56 registros. `S` = 2 bytes big-endian con el bit de signo invertido (0 = `80 00`; `00 00` es nulo); `A` = ASCII relleno con `00`. Las cabeceras parten de las de la copia vacía de Jefatura (`docs/AnexoII/referencia/`): solo se rellena el número de registros y de bloques.
Índice primario: un nivel, una entrada de 20 bytes por bloque de datos (clave del primer registro, nº de bloque, nº de registros, 0).

## Cómo se ha comprobado
1. **Lectura con una herramienta independiente:** `pxlib` (biblioteca C de Paradox, `apt install libpx-dev`) lee los 16 campos y valores de cada mes de los datos sintéticos, y acepta el `.PX` como índice primario (`tests/pxlib_ayuda.py`, por ctypes). Sin `pxlib` esas pruebas se saltan.
2. **Byte a byte con la referencia:** la tabla vacía generada es **idéntica** a `FALTASPR_VACIA.DB` y `FALTASPR_VACIA.PX`. Con filas, la cabecera del `.DB` solo difiere de la vacía en el número de registros.
3. Los bloques del `.PX` con filas son idénticos a los que escribe `pxlib` para el mismo `.DB`.

## Límites conocidos (decisiones para el alumno / Jefatura)
- **No se ha podido comparar un `.PX` con filas contra uno real de IES2000**: solo hay copia vacía. La disposición de las entradas (clave del primer registro del bloque) sigue a `pxlib`. Si IES2000 protestase por el `.PX`, bastaría con entregar el `.DB` y reconstruir el índice desde Paradox.
- Índice de **un solo nivel**: hasta 102 bloques de datos (5.712 filas). Un mes está muy por debajo; si se superase, falla con un mensaje claro.
- Los campos de la cabecera que Paradox rellena con fechas, contadores y punteros se dejan como en la copia vacía; no los interpreta ningún lector probado.
- Solo ASCII en `Profesor`, sesiones y `Motivo` (códigos de cuatro caracteres como los de IES2000).
- Códigos de sesión admitidos: `#` o 1-2 caracteres alfanuméricos en mayúscula (`1`, `N1`, `3R`…).
