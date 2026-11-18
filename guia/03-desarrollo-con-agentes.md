# Fase 3 · Desarrollo con agentes

**RA3** · Criterios **a, c, d, e, f, h, i**

## Objetivo

Construir las **cinco piezas** con ayuda de tu agente, comprobando de forma automática y a mano todo lo que genera. Aquí se ve si lo has entendido: la IA escribe, tú decides si vale.

## Fichas de conceptos

### Skill (instrucción reutilizable)

**Qué es.** Un paquete de instrucciones que el agente carga **cuando hace falta** para una tarea repetitiva: pasos, criterios, a veces scripts. Es como un procedimiento de trabajo que le das una vez y reutilizas. Cada agente las llama de una forma, pero la idea es la misma.

**Para qué te sirve aquí.** Hay tareas que repetirás: generar datos sintéticos válidos, comprobar que un fichero exportado cumple el formato, preparar una entrada del diario. **Tienes que escribir o revisar al menos una skill** y justificar por qué compensa.

**Ejemplo.** Una skill «comprobar-faltaspr» que, dado un fichero exportado, verifica el número de campos, los tipos y que los identificadores son correlativos, y devuelve un informe.

**Flojo / mejor.**
> Flojo: «Haz una skill para el proyecto» (demasiado ancho).
> Mejor: «Escribe una skill que, dado un fichero generado, compruebe los 16 campos y la numeración correlativa, y diga qué falla. Incluye dos ejemplos: uno correcto y uno con un campo mal».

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
- El motivo se elige en un desplegable. Jefatura necesita después una **letra de clasificación** por cada motivo. En el historial hay letras de la A a la L (y una Z), pero el Anexo II tiene diez casillas: **PENDIENTE** la tabla de correspondencia entre casilla y letra, y cuál se usa para los casos que no encajan. Diseña la correspondencia como datos (una tabla), no escrita dentro del código.
- Según el motivo elegido, indica **qué documentación hay que aportar** (lista en `docs/AnexoII/`).
- Validaciones: fechas coherentes, campos obligatorios, tipo y tamaño del adjunto.
- El justificante se puede subir **después** de la solicitud, días más tarde.
- **Se sabe que está bien si:** un profesor ficticio puede enviar una solicitud completa, ver su estado y no puede ver las de otros.

### Pieza 2 · Cálculo de horas lectivas y complementarias

- Dadas las fechas de la ausencia y el profesor, cruza con su **horario** y devuelve cuántas horas lectivas y cuántas complementarias quedan afectadas.
- **PENDIENTE:** formato del fichero de horarios (HORA2026), identificación de las franjas (`H#`), tipos de hora (lectiva, complementaria, recreo…) y significado de los códigos de sesión (`#`, 1–7, N1–N5, 3R) con sus horas. Hasta que llegue, trabaja con el horario sintético que se te entregue y diseña el cálculo detrás de una interfaz clara para poder cambiar la fuente.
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

- Genera la tabla `FALTASPR` en formato Paradox, con **los 16 campos** de `Estructura.docx`: año, mes, día de inicio, día de fin, código de profesor, sesión de inicio y de fin, motivo, y las horas justificadas e injustificadas (lectivas, de reducción, complementarias y mensuales).
- Los registros llevan **identificador correlativo**. Se exporta **un mes entero** de ausencias resueltas.
- Necesita una **tabla de correspondencia profesor ↔ código** (en `FALTASPR` el código es de cuatro caracteres; **PENDIENTE** cómo se forma y cómo se relaciona con el identificador de IES2000): la real la cargará Jefatura en producción; tú usas la sintética.
- **PENDIENTE:** una copia del `.DB` real de referencia (anonimizada o seudonimizada, con su versión en CSV para comparar), significado de las horas de reducción y las mensuales y cuándo se rellenan, y qué se hace con las sesiones.
- Fusionar con la base real de IES2000 **no es tu trabajo**: lo hace Jefatura con copias de seguridad. Tu fichero **no sobrescribe nada**.
- **Se sabe que está bien si:** lo lees de vuelta con **una herramienta independiente de tu código** (por ejemplo una biblioteca que lea Paradox, como `pxlib`, o un visor de tablas Paradox) y obtienes los mismos 16 campos y la misma numeración. Esa es la comprobación del **nivel mínimo**. Cuando Jefatura entregue el `.DB` de referencia, la **ampliación** es compararlo byte a byte. Elige y justifica tu herramienta de lectura, y comprueba que existe y es de fiar: un agente puede inventarse una biblioteca.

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
