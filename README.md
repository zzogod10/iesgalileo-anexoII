# iesgalileo-anexoII

Proyecto de 2º DAW (módulo IADW) con Jefatura de Estudios del IES Galileo: gestionar los Anexos II de ausencias del profesorado.

Flujo: formulario web → PDF del Anexo II → revisión por dirección (justificante junto a lo solicitado, ajuste de franjas) → exportación a `FALTASPR` (Borland Paradox 4.x) para IES2000.

Cada alumno lo desarrolla **de forma individual, con ayuda de IA**, en su propio repositorio (fork o copia) y con el profesor como colaborador.

## Contenido
- [`guia/`](guia/README.md): guía de trabajo del alumnado, por fases y en correspondencia con los RA, con la [rúbrica](guia/rubrica.md) y la [presentación](guia/presentacion-guia-anexo-ii.pptx) (47 diapositivas, una sección por fase).
- [`plantillas/diario.md`](plantillas/diario.md): plantilla del diario de prompts y decisiones.
- [`herramientas/anonimizar.py`](herramientas/anonimizar.py): script que seudonimiza en local `HORA2026`, `PROFESORES.DB` y `FALTASPR.DB` antes de compartirlos (solo biblioteca estándar de Python, sin IA). Pruebas con datos inventados: `python -m unittest herramientas/test_anonimizar.py`. Uso: `python herramientas/anonimizar.py --hora HORA2026.csv --profesores PROFESORES.DB --faltas FALTASPR.DB --salida salida-anonimizada`. Con `--esquema FALTASPR.DB` vuelca solo la estructura de la tabla (sin filas). Su lector de Paradox se ha probado con la cabecera de la tabla real (vacía y con filas); la lectura de las filas reales no se ha comprobado.
- [`herramientas/generar_sinteticos.py`](herramientas/generar_sinteticos.py): genera datos inventados con el mismo formato que los reales (sin leer ningún dato real; misma semilla, mismos ficheros). Salida en [`datos-sinteticos/`](datos-sinteticos/LEEME.txt): horario `HORA2026_SINTETICO.txt` (con comas, como el TXT original), `PROFESORES_SINTETICO.csv` y `FALTASPR_SINTETICO.csv`. Uso: `python herramientas/generar_sinteticos.py [--semilla N] [--profesores N]`. Pruebas: `python -m unittest herramientas/test_generar_sinteticos.py`. Las horas de las faltas se calculan con las reglas que confirmó Jefatura el 1/12/2026 (reducción = solo `DD`; sin permisos `R` ni recreo; mensuales a 0) y no repiten la clave primaria de `FALTASPR` (sus 6 primeros campos). Ver el `LEEME.txt`.
- [`docs/correos/`](docs/correos/2026-11-23-jefatura-pendientes.md): borrador de correo a Jefatura y su [respuesta del 1/12/2026](docs/correos/2026-12-01-respuesta-jefatura.md).
- `docs/AnexoII/`: transcripción de la reunión con Jefatura, Anexo II en blanco, documentación a aportar, estructura de `FALTASPR` (más `ESQUEMA_FALTASPR.txt`, con tipos, tamaños y cabecera de la tabla real, sin filas) y presentación resumen generada con IA.

## Pendiente de Jefatura de Estudios
Recibido el 23/11/2026: letras de motivo A–L, códigos de periodo IES2000 ↔ HORA2026, estructura del CSV de HORA2026 (con los datos reales sustituidos por etiquetas) y los nombres de campo de `FALTASPR.DB` y `PROFESOR.DB`. Con `PROFESOR.DB` ya se tiene la tabla `Codigo` ↔ NIF, y el esquema de `FALTASPR.DB` (tipos y longitudes) lo lee el script. Respondido el 1/12/2026 ([resumen](docs/correos/2026-12-01-respuesta-jefatura.md)): reducción = solo `DD`, los permisos `R` no cuentan, las horas mensuales son las 5 semanales de reuniones y se introducen a mano, `S` = sección bilingüe, `N` de `P#` sin significado conocido, el profesor elige la letra en un desplegable, una fila por mes en ausencias que cruzan de mes, el recreo no se contabiliza, los registros antiguos no se tocan. Decidido después: las `T#` de clase `L` que no son `DD` cuentan como lectivas, la `Z` y los datos históricos dudosos se ignoran, y las horas mensuales son flexibles (cada mes se cubren las 5 semanales o no). Recibido el 9/12/2026: la copia **vacía** de `FALTASPR.DB` y de su índice `FALTASPR.PX` (0 filas) para la ampliación de comparar byte a byte, en [`docs/AnexoII/referencia/`](docs/AnexoII/referencia/LEEME.txt) (clave primaria = 6 primeros campos). Ya no queda nada pendiente de Jefatura.

## Datos reales
Los datos reales (historial de faltas, horarios, tablas de profesorado, ficheros `.db`) **no se suben al repositorio**: están en `.gitignore`. El alumnado trabaja solo con datos sintéticos.

## Nota para el profesorado
Este repositorio no incluye `CLAUDE.md`, `AGENTS.md` ni `GEMINI.md` en la raíz a propósito: parte de la evaluación es que el alumnado escriba o revise el suyo. Si se añadiera uno aquí, los forks lo heredarían.
