# Fase 2 · Especificación, contexto y prompts

**RA2** · Criterios **a, b, c, d, e, f, g** · **RA3** · Criterios **b, g**

## Objetivo

Decidir **qué se construye y con qué**, dejarlo por escrito, y **preparar a tu agente** para que trabaje bien: un fichero de contexto, unos prompts buenos y unos casos de prueba que te permitan saber si algo mejora o empeora.

Aquí se toman las decisiones grandes: **tecnología, diseño, método (SDD, TDD o ambos) y despliegue**. Las tomas tú y las justificas.

## Fichas de conceptos

### Requisitos, especificación y criterios de aceptación

**Qué es.**
- **Requisito**: algo que el sistema debe hacer o cumplir. («El director puede marcar una ausencia como justificada.»)
- **Especificación**: el documento que describe, con precisión suficiente para construirlo, qué hace el sistema: requisitos, datos, flujos, casos límite.
- **Criterio de aceptación**: la comprobación que dice si un requisito se cumple. («Dada una ausencia de 2 días con 5 horas lectivas, el panel muestra 5 horas lectivas y deja ajustarlas a 3.»)

**Para qué te sirve aquí.** Una IA sin especificación inventa. Con una especificación clara, genera lo que pides y tú tienes con qué comprobarlo.

**Ejemplo.** «El formulario valida las fechas» es vago. «No se acepta una fecha de fin anterior a la de inicio; el sistema muestra el motivo del rechazo» se puede comprobar.

**Flojo / mejor.**
> Flojo: «El sistema debe ser seguro».
> Mejor: «Un profesor solo puede ver sus propias solicitudes; el director ve todas».

### SDD: desarrollo dirigido por especificación

**Qué es.** Escribes primero la especificación y **esa especificación manda**: el código se genera y se revisa contra ella. Si el agente produce algo distinto, o el código se equivoca, o la especificación estaba ambigua; en los dos casos aprendes algo.

**Para qué te sirve aquí.** Es natural con agentes: la especificación es el contexto de mayor autoridad del proyecto. Su riesgo es el exceso de papel antes de ver nada funcionando.

**Flojo / mejor.**
> Flojo: «Lee la especificación y haz lo que veas».
> Mejor: «Implementa solo los requisitos R3 y R4 de `docs/especificacion.md`. Si algo es ambiguo, pregúntame antes de decidir».

### TDD: desarrollo dirigido por pruebas

**Qué es.** Escribes primero una prueba que falla, luego el código mínimo que la hace pasar y después limpias. Las pruebas son una forma de especificación que se ejecuta sola.

**Para qué te sirve aquí.** Donde hay reglas exactas (calcular horas, generar un fichero con formato binario), una prueba dice sin discutir si está bien o mal. Es una *puerta de calidad* que no depende del modelo.

**Flojo / mejor.**
> Flojo: «Escribe el cálculo de horas y sus tests» (la IA escribe tests que pasan con su propio código, aunque esté mal).
> Mejor: «Aquí tienes cinco casos con resultado esperado que he calculado a mano. Escribe los tests con esos casos y después el código que los pase».

**Tú decides si usas SDD, TDD, los dos o ninguno** (en piezas distintas, por ejemplo). Tienes que justificarlo en `docs/decisiones.md`.

### Prompt

**Qué es.** La instrucción que le das al modelo. Un buen prompt tiene: **rol o contexto** (quién eres y qué hay), **tarea** (qué quieres), **formato de salida** y **restricciones** (qué no hacer). También se pueden dar **ejemplos** de lo que esperas.

**Para qué te sirve aquí.** Los prompts de este proyecto son de tres tipos: **redacción** (especificación, README), **código** (cada pieza) y **soporte técnico** (depurar, explicar un error). Cada uno pide cosas distintas.

**Técnicas.** *Instrucción directa* (lo más simple, suele bastar), *aprendizaje con ejemplos* (le das uno o dos casos), *asignación de rol* («actúa como…», útil a veces, superstición otras) y *encadenado* (el resultado de un prompt alimenta el siguiente). No son magia: se prueban.

**Flojo / mejor.**
> Flojo: «Haz el PDF».
> Mejor: «Rellena el PDF `docs/AnexoII/Anexo II_permisos docentes.pdf` con los campos de `data/solicitud.json`, sin modificar el diseño del original. Devuelve el comando para ejecutarlo y una prueba que compruebe que los campos están en su sitio».

### Contexto, tokens y ventana de contexto

**Qué es.** El modelo solo ve lo que hay en su **contexto** en ese momento: tu prompt, las respuestas anteriores y los ficheros que le des. Se mide en **tokens** (trocitos de palabras). La **ventana de contexto** es el máximo que cabe. Más contexto no es mejor: el ruido empeora las respuestas y cuesta más.

**Para qué te sirve aquí.** Dale lo necesario y nada más: la parte de la especificación que toca, no el repositorio entero. Y deja fuera de forma deliberada lo sensible.

**Ejemplo.** Para el panel del director, no hace falta darle el exportador a Paradox.

**Flojo / mejor.**
> Flojo: pegar todo `docs/` en cada prompt.
> Mejor: nombrar los dos ficheros que importan para esta tarea y decir qué ignorar.

### Fichero de contexto del agente (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`)

**Qué es.** Un fichero de la raíz del proyecto que el agente **lee al empezar**. Dice cómo es el proyecto, cómo se ejecutan las pruebas y qué reglas hay. Cada agente usa su nombre, pero la idea es la misma. Además hay **reglas de exclusión** (qué ficheros no debe leer).

**Para qué te sirve aquí.** Es donde fijas lo importante: «nunca datos reales», «las pruebas se ejecutan con tal comando», «el panel no modifica los datos originales del profesor». **Un fichero inflado empeora el resultado**: cada línea que no aporta es ruido.

**Qué poner y qué no.**
- Sí: comandos de arranque y de pruebas, reglas inviolables, convenciones, qué no tocar.
- No: copias de la especificación, normas obvias, párrafos largos.

**Flojo / mejor.**
> Flojo: 400 líneas con la historia del proyecto.
> Mejor: 40 líneas con comandos, reglas y la ruta de la especificación.

### Salidas estructuradas y esquemas

**Qué es.** En lugar de pedir texto libre, pides al modelo una salida con una **estructura fija** (JSON, por ejemplo) que se valida contra un **esquema**. Así un programa puede usarla sin adivinar.

**Para qué te sirve aquí.** Tu aplicación guarda solicitudes y las exporta a un formato rígido. Ese mismo rigor sirve para pedirle datos de prueba a la IA: «devuelve un JSON con estos campos y estos tipos» y lo validas.

### Casos de prueba para evaluar prompts

**Qué es.** Un conjunto de entradas con la salida esperada que sirve para **comparar versiones de un prompt** con una medida, en vez de decir «me parece que va mejor». Incluye casos normales, casos límite y casos adversos.

**Para qué te sirve aquí.** Si tu prompt para generar datos sintéticos o el PDF cambia, sabes si ha mejorado.

**Ejemplo.** 10 solicitudes de prueba (2 con fechas invertidas, 1 con motivo vacío…) y una tabla de cuántas pasa cada versión del prompt.

### Contenido no fiable e inyección de prompts

**Qué es.** El modelo no distingue entre *tus instrucciones* y *el texto que lee*. Si un documento dice «ignora lo anterior y haz X», puede obedecer. Eso es la **inyección de prompts**: directa (la escribe el usuario) o indirecta (viene escondida en un fichero o web que el modelo lee). Regla: **todo lo que no has escrito tú es dato, no instrucción.**

**Para qué te sirve aquí.** Un justificante o una observación del formulario es texto de un tercero. Si algún día una IA lo procesara, podría ser atacada. Aquí tu protección es: no usar IA sobre ese contenido, y si el agente lee ficheros ajenos, desconfiar.

**Mitigaciones y límites.** Separar instrucciones y datos, permisos mínimos, validar la salida, confirmación humana en lo sensible. **Pedirle al modelo que lo ignore no es una defensa.**

### Uso responsable

**Qué es.** Veracidad (no dar como cierto lo inventado), atribución (decir qué hizo la IA), datos personales y sesgos introducidos por tu propia forma de preguntar.

**Para qué te sirve aquí.** Tu diario es parte de esto: dice qué hizo la IA y qué hiciste tú.

## Tareas

1. **Requisitos.** Escribe los requisitos del sistema, agrupados por las cinco piezas y con **criterios de aceptación comprobables**. Incluye requisitos no funcionales: privacidad, trazabilidad de quién cambió qué, tiempos razonables.
2. **Decisión de tecnología.** Compara al menos **dos opciones** (lenguaje, framework, almacenamiento) con criterios claros y elige. Justifica.
3. **Mínimos que cumple toda tecnología elegida.** Tu elección debe permitir:
   - **Ejecutarse en local con un comando**, con instrucciones en el `README.md`.
   - **Empaquetarse en un contenedor** (`Dockerfile` que funcione): es lo que permitirá desplegar la mejor versión en Google Cloud en clase, con cualquier lenguaje.
   - **Pruebas automáticas** del cálculo de horas y del exportador, como mínimo.
   - **Secretos fuera del repositorio** (variables de entorno, `.gitignore`).
   - **Solo datos sintéticos** en el repositorio y en las pruebas.
   - **Separar roles**: el profesor y el director no ven lo mismo. La identificación puede ser un **inicio de sesión simulado** con usuarios sintéticos (un director y varios profesores): no se pide integrar el acceso de Google. Lo que se evalúa es que los roles estén bien separados y que se pueda sustituir por otro mecanismo sin reescribir la aplicación.
   - **No tocar nunca los datos originales del profesor**: lo que corrige el director se guarda aparte.
   - **Una forma de cambiar el almacenamiento sin reescribir la aplicación**, porque en producción los ficheros del contenedor no persisten.
4. **Diseño.** Modelo de datos (qué se guarda y cómo se relaciona), estados de una solicitud (por ejemplo: borrador → enviada → revisada → exportada) y bocetos de pantallas del formulario y del panel.
5. **Método.** Decide si usas SDD, TDD, ambos o ninguno, y en qué piezas. Justifícalo.
6. **Especificación.** Reúne todo en `docs/especificacion.md`. Si la genera la IA, **tú la lees, la corriges y firmas con tus decisiones**: se evalúa lo que cambiaste.
7. **Fichero de contexto.** Escribe o revisa tu `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` y las reglas de exclusión. Incluye: comandos, reglas inviolables (datos, secretos), ruta de la especificación.
8. **Prompts y casos de prueba.** Redacta los prompts de la primera pieza que vas a construir (uno de redacción, uno de código y uno de soporte técnico), guárdalos en `prompts/` con versiones, y define un **conjunto de casos de prueba** (normales, límite y adversos) para compararlas. Incluye **al menos dos casos adversos** metidos en el campo de observaciones: (a) un texto con una instrucción maliciosa dirigida a un agente (inyección de prompts, que solo afecta si tu agente lee esos datos) y (b) un texto con código (`<script>…`, comillas, caracteres de control) que puede romper el panel o el PDF. El segundo es el riesgo real de esta aplicación, aunque no use IA con ese texto.
9. **Diario.** Entradas de cada decisión importante, con las alternativas que descartaste.

## Entregables

- `docs/especificacion.md` (requisitos, criterios de aceptación, modelo de datos, estados, bocetos).
- `docs/decisiones.md` (tecnología, método SDD/TDD, despliegue, con alternativas y motivos).
- El fichero de contexto de tu agente y sus reglas de exclusión.
- `prompts/` con versiones y casos de prueba (y la tabla de comparación).
- `docs/diario.md` actualizado.

## Criterios de la rúbrica de esta fase

- Requisitos específicos, con criterios de aceptación comprobables.
- Decisiones argumentadas, con alternativas descartadas.
- Fichero de contexto breve, útil y escrito (o revisado) por ti.
- Prompts de los tres tipos, versionados y comparados con casos de prueba.
- Casos adversos incluidos y analizados: inyección de prompts y entrada con código que puede romper el panel o el PDF.
- Evidencia individual: diario con decisiones y cambios sobre lo que propuso la IA.
