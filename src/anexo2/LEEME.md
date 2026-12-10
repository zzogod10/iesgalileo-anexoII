# anexo2.calculo: horas afectadas por una ausencia

Librería pura (sin UI, solo biblioteca estándar). Entrada: horario HORA2026 + fechas y sesiones. Salida: una entrada por mes.

```python
from anexo2 import cargar_horario, calcular_horas, calcular_ausencia
h = cargar_horario("datos-sinteticos/HORA2026_SINTETICO.txt")
calcular_horas(h, nif, fecha_inicio, fecha_fin, "#", "#")        # -> [HorasMes]  (solicitado o justificado)
calcular_ausencia(h, nif, inicio, fin, "K", justificada=True, mensuales=0, profesor="0007")  # -> [FilaFaltas]
```

Reglas (Jefatura, 1/12/2026): reducción = solo `DD`; `T#` de clase `R` y recreo no cuentan; módulos y `T#` de clase `L` que
no son `DD` = lectivas; clase `C` = complementarias; mensuales las pasa quien llama (0 por defecto).

Sesiones: cada código (`1`–`7`, `N1`–`N7`, `3R`, `NR`) se traduce al periodo HORA2026 de `horario.SESION_A_PERIODO` (tabla de
`guia/03`); se cuentan las filas `H#` del profesor del mismo día de la semana cuyo periodo cae en el tramo. `#` = jornada completa.
Una ausencia de varios días con sesiones: `sesion_inicio` vale para el primer día y `sesion_fin` para el último
(confirmado por el usuario el 10/12/2026: el primer día cuenta desde la sesión de inicio hasta el final de la jornada, el último desde el principio hasta la sesión de fin y los intermedios son completos). Una ausencia que cruza de mes da una entrada por mes, con `Diac`/`Diaf` dentro del mes
(las sesiones van solo en el primer y último trozo; el resto `#`).

Fines de semana: 0 horas. Festivos: los datos no los traen; se pasan en `festivos={date, …}`.
Esquema de sesiones (confirmado por el usuario el 10/12/2026 para la mañana; la tarde se supone igual): `1-2-3`, recreo (`3R`), `4-5-6`; tarde `N1-N2-N3`, recreo (`NR`), `N4-N5-N6`. La sesión `7` (14:10–15:00, periodo 9) y `N7` (hueco 15:00–15:45) vienen de `guia/03`; Jefatura solo confirmó `1`–`5`.

Pruebas: `python -m unittest discover -s tests -t .`
