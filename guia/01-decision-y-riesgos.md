# Fase 1 · Decisión y riesgos

**RA1** · Criterios que trabajas: **b, c, d, e, f**. *(El criterio a, hitos históricos de la IA, se evalúa en otra actividad.)*

## Objetivo

Antes de escribir una línea, decidir con cabeza **qué papel tiene la IA en este proyecto, qué datos se manejan y qué riesgos hay**. Sin dramatismo, pero sin ingenuidad: aquí hay datos de personas reales y, en el caso de los justificantes, datos de salud.

## Fichas de conceptos

### Datos personales y categorías especiales (RGPD)

**Qué es.** Un dato personal es cualquier información sobre una persona identificable: nombre, NIF, correo, teléfono, pero también un código que, combinado con otra tabla, lleva a una persona. Hay **categorías especiales**, como los datos de salud, que exigen más protección.

**Para qué te sirve aquí.** El Anexo II lleva datos identificativos, y un justificante médico es un dato de salud. Todo lo que diseñes debe tratarlos con ese cuidado.

**Ejemplo.** «Baja por enfermedad» es un dato de salud. Un justificante de asistencia a un examen no lo es, aunque lleve el nombre del profesor.

**Flojo / mejor.**
> Flojo: pegar un justificante real en el chat de una IA «para que lo lea».
> Mejor: usar un justificante inventado con la misma estructura.

### Base legal y minimización

**Qué es.** Para tratar datos personales hace falta una **base legal** (una razón que lo permita). La **minimización** dice que solo se recogen los datos estrictamente necesarios para el fin.

**Para qué te sirve aquí.** No decides tú cuál es la base legal del centro, pero sí tienes que **identificar qué datos recoges y justificar por qué cada uno es necesario**. Si un dato no hace falta, no se pide.

**Ejemplo.** ¿Hace falta guardar el domicilio completo del profesor para exportar a `FALTASPR`? Pista: mira los 16 campos de la tabla.

**Flojo / mejor.**
> Flojo: «Guardo todo por si acaso».
> Mejor: una tabla con cada dato, de dónde sale, para qué se usa y cuánto tiempo se conserva.

### Anonimizar frente a seudonimizar

**Qué es.**
- **Anonimizar**: se elimina toda forma de identificar a la persona, de manera irreversible. Un dato verdaderamente anónimo ya no es un dato personal.
- **Seudonimizar**: se sustituye lo que identifica (el nombre, por ejemplo) por un código, pero existe una tabla que permite volver atrás. **Sigue siendo dato personal.**

**Para qué te sirve aquí.** El horario y las faltas del profesorado van por códigos: eso es seudonimizar, no anonimizar. Si a un conjunto de códigos se le puede asociar una persona (por el horario, por ejemplo), los códigos no te protegen.

**Ejemplo.** Cambiar «Ana Pérez» por «P0042» y guardar en otro sitio la tabla que dice quién es P0042 es seudonimizar. Cambiar toda la plantilla por personas inventadas sin relación con las reales y con horarios inventados es generar **datos sintéticos**.

**Flojo / mejor.**
> Flojo: «Sustituye los nombres por códigos y ya es anónimo».
> Mejor: «Genera 40 profesores ficticios, con códigos que no correspondan a ninguno real, y horarios inventados con la misma estructura».

### Datos sintéticos

**Qué es.** Datos inventados que **imitan la estructura** de los reales, sin corresponder a ninguna persona.

**Para qué te sirve aquí.** Con ellos desarrollas, pruebas y depuras sin riesgo, y puedes dárselos a una IA.

**Ejemplo.** Una ausencia de `P0042` entre el 3 y el 4 de junio con motivo «deber inexcusable» que **no existió**, pero cuyo formato es el de una real.

### Alucinación y límites de los modelos

**Qué es.** Los modelos de lenguaje generan el texto más probable, no el verdadero. Pueden **inventar** funciones, librerías, normas legales o datos con total aplomo. También tienen un **corte de conocimiento** y no comprenden lo que escriben.

**Para qué te sirve aquí.** Un agente puede decirte que «el formato Paradox 4 usa bloques de X bytes» y equivocarse. Lo mismo con artículos de ley. Todo dato técnico o legal que vaya a decidir algo se comprueba en una fuente fiable.

**Ejemplo.** Que una presentación generada con IA afirme «tasa de error nula» es una promesa que ningún sistema puede cumplir: la tarea 5 va de esto.

**Flojo / mejor.**
> Flojo: «¿Qué dice la ley sobre los datos de salud?» y fiarte.
> Mejor: pedir la referencia exacta y comprobarla tú en el texto oficial.

### RAG (recuperación aumentada)

**Qué es.** Una técnica en la que, antes de responder, se **busca información en tus propios documentos** y se añade al contexto del modelo. Así responde con datos tuyos sin reentrenarlo.

**Para qué te sirve aquí.** Este proyecto **no usa RAG**: no hay IA respondiendo sobre datos. Pero te conviene saber qué es y por qué aquí sería una mala idea (datos de salud enviados a un servicio externo). Lo verás aplicado en el proyecto del chatbot.

**Ejemplo.** Un chatbot del instituto que responde sobre el horario de secretaría buscando antes en un documento propio. Con justificantes médicos, no.

### IA, aprendizaje automático y ramas (en este encargo)

**Qué es.** La IA es el campo general; el **aprendizaje automático** son sistemas que aprenden de datos; las **redes neuronales** y el **aprendizaje profundo** son un tipo de aprendizaje automático. Un **modelo generativo de lenguaje** (el que hay detrás de tu agente) es aprendizaje profundo aplicado al **procesamiento del lenguaje natural**. Leer un justificante escaneado sería **visión artificial** (OCR).

**Para qué te sirve aquí.** Te ayuda a ver qué tipo de IA usas (un LLM como herramienta de desarrollo) y qué tipo propone la presentación recibida (visión artificial sobre documentos médicos), que es la que Jefatura descartó.

## Tareas

1. **Inventario de datos.** Haz una tabla con todos los datos que recogerá o producirá tu aplicación:

   | Dato | De dónde sale | ¿Es personal? | ¿Categoría especial? | Para qué se usa | ¿Es necesario? | Cuánto se conserva |
   | --- | --- | --- | --- | --- | --- | --- |

2. **Base legal y minimización.** Escribe qué base legal crees que ampara el tratamiento y **marca como hipótesis** lo que no puedas confirmar (hay que consultarlo con Jefatura). Elimina del inventario todo dato que no sea necesario.
3. **¿Qué hace la IA y qué no?** Rellena esta matriz para cada tarea del proyecto: leer el justificante, calcular horas, generar el PDF, clasificar el motivo, generar el exportador, validar la ausencia.

   | Tarea | ¿Código determinista o IA? | Riesgo | ¿Datos reales implicados? | Decisión y por qué |
   | --- | --- | --- | --- | --- |

   Responde explícitamente: **¿qué le puedes dar a la IA mientras desarrollas?** (pista: la respuesta es una lista corta).
4. **Plan de datos sintéticos.** Decide con qué datos trabajarás, cómo cumples que nada real llegue a tu repositorio ni a tu agente, y qué datos extra tienes que inventar (por ejemplo, justificantes de prueba).
5. **Lectura crítica.** Lee la presentación de `docs/AnexoII/` y señala **tres afirmaciones que no se sostienen o que contradicen lo que pide Jefatura**, con tu razonamiento.
6. **Mapa de la IA.** En un párrafo: qué ramas y tipos de IA aparecen en el encargo y cuáles has decidido usar.
7. **Riesgos y oportunidades.** Lista los cinco principales (por ejemplo: fuga de datos de salud, fallo del exportador, error de cálculo que perjudica a un docente…) con probabilidad, impacto y cómo los mitigas. Incluye al menos una oportunidad real que aporta automatizar.
8. **Diario.** Al menos dos entradas con prompts reales de esta fase (por ejemplo, el que usaste para generar datos sintéticos o para revisar tu inventario).

## Entregables

- `docs/fase1-decision-riesgos.md` con las tareas 1 a 7 (unas tres páginas, sin relleno).
- `docs/datos.md` con el inventario y el plan de datos sintéticos.
- `datos-sinteticos/` con lo que hayas generado (solo datos inventados).
- `docs/diario.md` actualizado.

## Criterios de la rúbrica de esta fase

Resumen; el detalle con puntos está en la [rúbrica](rubrica.md).

- Inventario de datos completo, con categoría especial identificada y minimización aplicada.
- Matriz de decisión razonada, con IA solo donde compensa y sin datos reales.
- Diferencia clara entre anonimizar y seudonimizar aplicada a tus datos.
- Lectura crítica con argumentos y no con opiniones.
- Riesgos y oportunidades concretos del proyecto, no genéricos.
- Evidencia individual: commits y diario coherentes.
