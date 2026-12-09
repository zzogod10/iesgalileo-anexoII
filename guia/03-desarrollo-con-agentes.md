# Fase 3 · Desarrollo con agentes

**RA3** · Criterios **a, c, d, e, f, h, i**

## Objetivo

Construir las **cinco piezas** con ayuda de tu agente, comprobando de forma automática y a mano todo lo que genera. Aquí se ve si lo has entendido: la IA escribe, tú decides si vale.

## Fichas de conceptos

### Skill (instrucción reutilizable)

**Qué es.** Un paquete de instrucciones que el agente carga **cuando hace falta** para una tarea repetitiva: pasos, criterios, a veces scripts. Es como un procedimiento de trabajo que le das una vez y reutilizas. Cada agente las llama de una forma, pero la idea es la misma.

**Para qué te sirve aquí.** Hay tareas que repetirás: generar datos sintéticos válidos, comprobar que un fichero exportado cumple el formato, preparar una entrada del diario. **Tienes que escribir o revisar al menos una skill** y justificar por qué compensa.

**Ejemplo.** Una skill «comprobar-faltaspr» que, dado un fichero exportado, verifica el número de campos, los tipos y que no hay dos filas con la misma clave primaria, y devuelve un informe.

**Flojo / mejor.**
> Flojo: «Haz una skill para el proyecto» (demasiado ancho).
> Mejor: «Escribe una skill que, dado un fichero generado, compruebe los 16 campos y que no se repite la clave primaria, y diga qué falla. Incluye dos ejemplos: uno correcto y uno con un campo mal».

### Revisión crítica del código generado

**Qué es.** Leer, ejecutar y probar lo que genera la IA antes de aceptarlo, y rechazarlo si hace falta. El código generado suele **funcionar en apariencia**: pasa el caso feliz y falla en los límites.

**Para qué te sirve aquí.** Fallos típicos: validaciones que faltan, secretos escritos en el código, dependencias que no existen, errores de cálculo en fechas y festivos, permisos mal separados, texto de usuario sin escapar. Cada pieza tiene sus riesgos (el exportador, un formato binario exacto; el cálculo, un error que perjudica a un docente).

**Lista breve para revisar.**
- ¿Hace lo que pide la especificación, o solo lo que parece?
- ¿Qué pasa con entradas vacías, fechas raras, ficheros enormes?
- ¿Hay claves o datos personales a la vista?
- ¿Hay dependencias que no conoces? ¿Existen y son de fiar?
- ¿Se entiende? ¿Podrías mantenerlo?

**Flojo / mejor.**
> Flojo: «Revisa el código» (la IA dirá que está bien).
> Mejor: «Revisa `calculo.py` buscando solo errores con fechas en cambios de mes, año bisiesto y fines de semana. Dame cada error con el caso que lo provoca».

### Comprobaciones deterministas y puertas de calidad

**Qué es.** Comprobaciones **automáticas que no dependen del modelo**: formateo, análisis estático y **pruebas**. Una **puerta de calidad** impide que se incorpore lo que no las pasa.

**Para qué te sirve aquí.** El agente es probabilístico, las pruebas no. Si el exportador cambia un solo byte, una prueba lo detecta. Configura que las pruebas se ejecuten antes de cada commit o *pull request*.

**El bucle de corrección.** Producir → comprobar → corregir → repetir, con un **tope de intentos** y devolviendo el fallo concreto (qué prueba, qué evidencia). Si en tres intentos no sale, el humano decide.

**Qué se automatiza y qué no.** Formato, cálculo, estructura del fichero: sí. «¿Este justificante justifica esto?»: lo decide una persona.

### Varios agentes y trabajo en paralelo

**Qué es.** Puedes lanzar varios agentes a la vez, cada uno con su tarea, con estados (trabajando, esperando, terminado). Funciona si **no tocan los mismos ficheros**.

**Para qué te sirve aquí.** Por ejemplo, uno para el formulario y otro para el exportador, en ramas distintas. Si se pisan, tendrás conflictos que resolver.

### Git, ramas y *pull requests*

**Qué es.** Una *pull request* (PR) es la petición de unir una rama a otra, con una descripción y una revisión. Es el sitio natural para **explicar qué cambias y por qué**.

**Para qué te sirve aquí.** Tu profesor te revisará por ahí. **Una PR buena** dice qué problema resuelve, qué pruebas hay, qué decidiste y qué dudas quedan. Hazte **tú** la revisión antes de unir.

## Las cinco piezas

Construye en este orden, o en otro justificado. Cada pieza trae los requisitos del encargo y cómo saber que está bien; tus **criterios de aceptación definitivos** son los de tu especificación.

### Pieza 1 · Formulario y almacenamiento

- Todos los campos del Anexo II: datos personales, **motivo** (las diez casillas), observaciones, periodo y **adjuntar justificante**.
- El motivo se elige en un desplegable. Jefatura necesita después una **letra de clasificación** por cada motivo. Jefatura ha enviado la tabla de letras (la usa Inspección):

  | Letra | Motivo |
  |---|---|
  | A | Licencias por enfermedad de más de 3 días |
  | B | Licencias por matrimonio |
  | C | Licencias por riesgo en el embarazo |
  | D | Licencias por estudios |
  | E | Licencias por asuntos propios |
  | F | Actividades de formación y perfeccionamiento |
  | G | Maternidad-paternidad, adopción o acogida, lactancia, exámenes prenatales, preparación del parto, guarda legal y motivos familiares |
  | H | Traslado de domicilio, funciones sindicales, exámenes finales y asistencia a tribunales de selección o comisiones de valoración |
  | I | Deber inexcusable de carácter público o personal |
  | J | Asistencia a consulta médica propia o de un familiar |
  | K | Baja por enfermedad de uno a tres días |
  | L | Otros motivos: huelga, dificultades meteorológicas insuperables, accidentes |

  El historial real también contiene una `Z` y registros sin letra, que esta tabla no explica. Jefatura aconseja **no automatizar** la correspondencia entre las diez casillas del Anexo II y estas letras, porque una misma situación puede encajar en varias: que **el profesor elija la categoría en un desplegable**. Diseña la lista de categorías como datos (una tabla).
- Según el motivo elegido, indica **qué documentación hay que aportar** (lista en `docs/AnexoII/`).
- Validaciones: fechas coherentes, campos obligatorios, tipo y tamaño del adjunto.
- El justificante se puede subir **después** de la solicitud, días más tarde.
- **Se sabe que está bien si:** un profesor ficticio puede enviar una solicitud completa, ver su estado y no puede ver las de otros.

### Pieza 2 · Cálculo de horas lectivas y complementarias

- Dadas las fechas de la ausencia y el profesor, cruza con su **horario** y devuelve cuántas horas lectivas y cuántas complementarias quedan afectadas.
- Trabaja con el horario sintético que se te entregue y diseña el cálculo detrás de una interfaz clara para poder cambiar la fuente. Lo que se sabe del formato real está en [Formato del horario (HORA2026)](#formato-del-horario-hora2026), al final de este documento.
- La marca `S` de las filas `H#` indica un módulo de **sección bilingüe**. El cuarto campo de `P#` (vale `N` para todo el profesorado) no aporta información: Jefatura tampoco sabe qué es.
- Cuando una ausencia no cubre un día completo, hay que traducir las horas de inicio y fin a sesiones: decide y documenta cómo.
- Decide y documenta qué haces con festivos, fines de semana y ausencias de varios días.
- **Se sabe que está bien si:** tienes casos de prueba con resultado calculado a mano, incluidos los límites (mes distinto, año nuevo, día sin clase).

### Pieza 3 · PDF del Anexo II

- Genera el PDF a partir del **Anexo II oficial en blanco**, con los datos del formulario en su sitio, para **imprimirlo, firmarlo y archivarlo** junto al justificante.
- Debe respetar el diseño oficial. La firma es manuscrita: deja el espacio.
- **Se sabe que está bien si:** impreso se parece al original, no se corta ningún texto largo y el motivo marcado es el correcto.

### Pieza 4 · Panel de revisión del director

- Lista las solicitudes pendientes. Al abrir una, muestra a un lado **el justificante** y al otro **lo que pidió el profesor**, para cotejarlos de un vistazo.
- Permite **marcar como justificada o no justificada**, y **ajustar días y franjas horarias** cuando el justificante no cubre todo lo solicitado. Lo ajustado **se guarda aparte**: los datos originales del profesor no se modifican.
- Muestra las horas lectivas y complementarias que quedarían justificadas e injustificadas tras el ajuste.
- Debe ser **muy rápido de usar**: es una tarea de unos segundos por solicitud.
- **Se sabe que está bien si:** el flujo completo (abrir, cotejar, ajustar, resolver) se hace con pocos clics y queda registrado quién resolvió y cuándo.

### Pieza 5 · Exportador a Borland Paradox (`FALTASPR`)

- Genera la tabla `FALTASPR` en formato Paradox, con **los 16 campos** de `Estructura.docx` (los tipos, los tamaños y la cabecera de la tabla real, sin datos, están en [`docs/AnexoII/ESQUEMA_FALTASPR.txt`](../docs/AnexoII/ESQUEMA_FALTASPR.txt)): año, mes, día de inicio, día de fin, código de profesor, sesión de inicio y de fin, motivo, y las horas justificadas e injustificadas (lectivas, de reducción, complementarias y mensuales).
- La tabla **no tiene un campo identificador**, aunque en la reunión se habló de uno que se incrementa: cada fila se identifica por su **clave primaria**, los seis primeros campos (`Anno`, `Mes`, `Diac`, `Diaf`, `Profesor`, `Sesioninicio`), y no puede haber dos filas iguales en ellos. Se exporta **un mes entero** de ausencias resueltas.
- Necesita una **tabla de correspondencia profesor ↔ código** (en `FALTASPR` el código es de cuatro caracteres, y en `PROFESOR.DB` es el campo `Codigo`; el horario identifica al profesor por su NIF; la tabla `PROFESOR.DB` reducida a `Codigo` ↔ NIF es el puente entre ambos): la real la cargará Jefatura en producción; tú usas `PROFESORES_SINTETICO.csv`.
- Reglas confirmadas por Jefatura (1/12/2026):
  - Solo cuentan como **reducción** las horas `DD` (despacho de dirección); responsable TIC o jefatura de departamento no suman. Las `T#` con `R` (permisos) no se tienen en cuenta ni como lectivas ni como complementarias. `Ireduccion` podría ser > 0, pero no se ha dado el caso.
  - `Jmensuales` e `Imensuales` son las 5 horas semanales de reuniones: **no se calculan, se introducen a mano**. Es flexible: unos meses se cubren las 5 horas por semana y otros no, así que el campo debe poder rellenarse libremente (por defecto 0, con una regla de tres sobre 5 por semana solo como sugerencia).
  - En ausencias parciales, `Sesioninicio`/`Sesionfinal` llevan el código de periodo (`1`, `N1`…); `#` es la jornada completa. **No se contabiliza el recreo**, y el hueco `N7` (15:00–15:45) no debería tener nada.
  - Una ausencia que cruza de mes se registra en **una fila por mes**.
  - **No se tocan los registros antiguos** (sin letra, `Z`, fechas no válidas): solo se añaden filas nuevas.
  - La tabla original son exactamente los 16 campos de arriba; cualquier columna extra que veas en un CSV de trabajo no pertenece a ella.
- Las `T#` de clase `L` que no son `DD` (tutoría, jefatura de departamento, apoyo, reducción por edad…) se tratan como **lectivas**.
- La `Z` y los demás registros históricos dudosos se ignoran.
- **Recibido (9/12/2026):** una copia **vacía** (0 filas, sin datos de personas) de la tabla, `FALTASPR_VACIA.DB`, y de su índice primario, `FALTASPR_VACIA.PX`, en [`docs/AnexoII/referencia/`](../docs/AnexoII/referencia/LEEME.txt) para la comparación byte a byte de la ampliación. La clave primaria son los 6 primeros campos (`Anno`, `Mes`, `Diac`, `Diaf`, `Profesor`, `Sesioninicio`). El `LEEME.txt` lista qué tramos de la cabecera dependen de los datos y no hay que esperar idénticos.
- Fusionar con la base real de IES2000 **no es tu trabajo**: lo hace Jefatura con copias de seguridad. Tu fichero **no sobrescribe nada**.
- **Se sabe que está bien si:** lo lees de vuelta con **una herramienta independiente de tu código** (por ejemplo una biblioteca que lea Paradox, como `pxlib`, o un visor de tablas Paradox) y obtienes los mismos 16 campos, con los mismos valores y sin claves repetidas. Esa es la comprobación del **nivel mínimo**. Con el `.DB` y el `.PX` de referencia ya entregados, la **ampliación** es compararlos byte a byte. Elige y justifica tu herramienta de lectura, y comprueba que existe y es de fiar: un agente puede inventarse una biblioteca.

## Tareas

1. Construye las cinco piezas con tu agente, **en ramas o PR si lo decides así**.
2. **Escribe o revisa al menos una skill** y guárdala en el repositorio con una nota en el diario sobre por qué la elegiste.
3. **Configura comprobaciones deterministas**: pruebas automáticas, y que se ejecuten antes de aceptar un cambio.
4. **Aplica tu método** (SDD, TDD o ambos) tal como lo decidiste en la Fase 2. Si cambias, anótalo y explica por qué.
5. **Revisión crítica.** Encuentra y documenta **al menos tres defectos reales** que hubiera en el código generado (qué era, cómo lo detectaste y cómo lo corregiste). Si dices que no encontraste ninguno, no has mirado.
6. **Mantén un historial comprensible:** commits pequeños y con mensajes claros. Las PR, descritas.
7. Conecta una herramienta o conector externo **solo si lo necesitas**, y anota qué permisos le diste y por qué.
8. **Diario** de cada pieza, con los prompts que importaron y lo que corregiste.

## Entregables

- El código de las cinco piezas, funcionando en local con un comando.
- Pruebas automáticas que se ejecutan con un comando.
- Al menos una skill.
- `docs/revision-critica.md` con los defectos encontrados y corregidos.
- `docs/diario.md` actualizado.
- Un historial de Git comprensible, con *pull requests* si las usas.

## Criterios de la rúbrica de esta fase

- Cada pieza cumple sus criterios de aceptación; la integración de extremo a extremo funciona.
- Pruebas automáticas que de verdad detectan fallos (no solo pasan).
- Revisión crítica con defectos reales y su corrección.
- Skill útil y justificada.
- Git: historial legible; PR con descripción y autorrevisión.
- Evidencia individual: diario coherente con los commits.


## Formato del horario (HORA2026)

Jefatura exporta el horario desde HORA2026 (Stilus) a un fichero de texto en Windows-1252 y sin cabecera. El `HORA2026.txt` original usa la **coma** como separador. Si se abre con Excel y se guarda como CSV, queda con `;` y los códigos de módulo largos se estropean (`1.22421E+11`), así que hay que partir siempre del TXT. Tu código debe detectar el separador. La primera columna lleva un prefijo que indica el tipo de registro:

| Prefijo | Qué es | Campos principales |
|---|---|---|
| `J#` | Jornada del centro: franjas | centro, día (0–4), periodo, inicio, fin, tipo (`lectivo`, `recreo`, `no lectivo`), turno (`D` día, `V` tarde) |
| `A#` | Aulas | código, nombre |
| `M#` | Módulos o materias | código largo, abreviatura, nombre |
| `T#` | Tipos de hora | código, nombre, `L` o `C`, número |
| `P#<NIF>` | **Un bloque por profesor** | nombre, apellidos, `N` (constante), fecha de nacimiento, apellido 1, apellido 2 |
| `G#` | Grupos que tutoriza ese profesor | grupo, centro, NIF del tutor y, en algún caso, NIF de un cotutor en la columna siguiente |
| `H#` | Cada hora de su horario | centro, día (0–4), periodo, aula, módulo, (vacío), grupo, NIF, inicio, fin, marca `S` |

- El enlace entre profesor y hora es el **NIF**, repetido en sus líneas `G#` y `H#`.
- Una línea `G#` puede llevar un segundo NIF (cotutor) justo después del tutor. En el horario de ejemplo aparece en 1 de 58 líneas `G#`. El script de anonimización lo seudonimiza igual que el del tutor, y tu código debe aceptar la columna vacía o con NIF.
- Con datos reales, el fichero lo procesa un script que ejecuta Jefatura en local. Tú trabajas con el equivalente sintético, que tendrá **el mismo formato**.
- Los tipos `T#` tienen la clase `L`, `C` o `R`. `R` aparece en los permisos (guarda legal, lactancia). Solo `DD` (clase `L`) cuenta como reducción; el resto de clase `L` cuenta como lectivas; `C` como complementarias; las `R` no se contabilizan.
- Correspondencia entre los códigos de periodo de IES2000 y los números de periodo de HORA2026 (columna 3 de `J#` y `H#`):

  | IES2000 | Horas | HORA2026 |
  |---|---|---|
  | 1 | 08:15–09:05 | 1 |
  | 2 | 09:10–10:00 | 2 |
  | 3 | 10:05–10:55 | 3 |
  | 3R | 10:55–11:20 | 4 (recreo) |
  | 4 | 11:20–12:10 | 5 |
  | 5 | 12:15–13:05 | 6 |
  | 6 | 13:10–14:00 | 7 |
  | 7 | 14:10–15:00 | 9 |
  | N1 | 15:45–16:35 | 11 |
  | N2 | 16:35–17:25 | 12 |
  | N3 | 17:25–18:15 | 13 |
  | NR | 18:15–18:35 | 14 (recreo) |
  | N4 | 18:35–19:25 | 15 |
  | N5 | 19:25–20:15 | 16 |
  | N6 | 20:15–21:05 | 17 |

  Los periodos 8 (recreo, 14:00–14:10) y 10 (no lectivo, 15:00–15:45) no tienen código de sesión que usar: en IES2000 el hueco de 15:00 a 15:45 se llama `N7`, pero no debe llevar nada, y el recreo no se contabiliza (solo caen guardias).
- Al exportar el CSV, Excel puede convertir el código de módulo a notación científica (`1.22421E+11`) y perderlo. Si te llega así es un defecto de la exportación: avísalo y no intentes reconstruirlo.
