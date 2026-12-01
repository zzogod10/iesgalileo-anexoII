# Respuesta de Jefatura de Estudios (1/12/2026)

Respuesta de Javier (Jefatura) al [borrador de dudas](2026-11-23-jefatura-pendientes.md), tras probar el registro de faltas en IES2000. Resumen por pregunta; las citas son suyas.

| # | Duda | Respuesta |
|---|---|---|
| 1 | Horas de reducción (`Jreduccion`, `Ireduccion`) | Solo cuentan como reducción las horas con código **`DD`** (despacho de dirección), que en Stilus son de clase `L`. Probó responsable TIC y jefatura de departamento y **no suman**. Las `T#` con `C` no cuentan como reducción en ningún caso que haya visto. Las `T#` con `R` (guarda legal, lactancia) **no se tienen en cuenta en IES2000**: ni complementarias ni lectivas. `Ireduccion` podría ser mayor que 0 en teoría, pero no se ha dado el caso. |
| 2 | `Jmensuales`, `Imensuales` | Son las **5 horas semanales de reuniones**, que no figuran en el horario y no son fijas. **No se calculan: se introducen a mano** en el programa. Quizá se podrían obtener con una regla de tres (5 por semana). |
| 3 | Marca `S` de `H#` y `N` de `P#` | `S` = módulo de **sección bilingüe** (todos los módulos con ese tipo de desdoble). La `N` de `P#` no la conoce; es igual para todo el profesorado, así que no aporta información. |
| 4 | Casillas del Anexo II ↔ letras A–L | La clasificación es complicada (una situación puede encajar en varias letras). **Que el profesor elija la categoría en un desplegable.** |
| 5 | Ausencia parcial | `SesionInicio` y `SesionFinal` llevan el código de periodo (`1`, `N1`, `N6`…). `#` se usa para la jornada completa y es muy frecuente. En el **recreo** solo caen guardias: lo mejor es **no contabilizarlo**. El periodo de 15:00 a 15:45 existe en IES2000 como **`N7`**, pero no debería haber nada definido en ese hueco. Si la ausencia cruza de un mes a otro, hay **una fila por mes**. |
| 6 | Datos antiguos dudosos (sin letra, `Z`, fecha no válida) | **No tocarlos.** Solo se añaden registros nuevos. |
| 7 | `bloque_origen`, `posicion_en_bloque` | Confirmado: **no forman parte de la tabla original**; son de la exportación a CSV. |

Cierre del correo: Jefatura espera que el proyecto ahorre mucho tiempo al personal del centro.

## Consecuencias para el proyecto

- El exportador **solo añade filas** de un mes; no modifica ni borra el historial.
- Una ausencia que cruza de mes se **parte en una fila por mes** (con `Diac`/`Diaf` dentro de cada mes).
- Reducción = solo horas `DD`. Las horas `R` y el recreo no se contabilizan. Lectivas = módulos y `T#` de clase `L` que no son `DD`. Complementarias = clase `C`.
- `Jmensuales`/`Imensuales`: valor introducido por el usuario que resuelve (por defecto 0), no un cálculo del horario.
- Letra de motivo: desplegable que elige el profesor.
- Decisiones posteriores (nuestras, 1/12/2026): las `T#` de clase `L` que no son `DD` cuentan como lectivas; la `Z` y los datos históricos se ignoran; las horas mensuales son flexibles (unos meses se cubren las 5 semanales y otros no). No hace falta el `.DB` con datos; como mucho una copia vacía.
