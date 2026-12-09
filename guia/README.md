# Guía de trabajo: Anexo II con IA

Módulo **CL7021-OP2 · IADW** · 2º DAW · IES Galileo

Esta guía te lleva paso a paso por el proyecto del **Anexo II**. Es un encargo real de Jefatura de Estudios: hoy las ausencias del profesorado se justifican en papel y alguien las teclea una a una en un programa de 1985. Tu versión tiene que automatizar ese trabajo.

Lo vas a construir **tú solo, con ayuda de la IA**. La IA escribe mucho código, pero el criterio es tuyo: tú decides qué se construye, qué datos se usan, qué se acepta y qué se rechaza. Eso es lo que se evalúa.

> Jefatura de Estudios ya ha entregado todo lo que se esperaba (horarios, tabla de motivos, reglas de cómputo y la tabla `FALTASPR` vacía). Si algo no está claro, **anótalo como hipótesis** en tu especificación y pregúntalo en clase.

## El encargo en cinco líneas

1. El profesor rellena un **formulario web** con los datos del Anexo II y adjunta su justificante.
2. La aplicación genera el **PDF del Anexo II** con esos datos, para imprimirlo, firmarlo y archivarlo.
3. El director revisa en un **panel** el justificante junto a lo solicitado, y marca la ausencia como justificada o no, ajustando las franjas horarias si hace falta.
4. La aplicación calcula cuántas horas **lectivas y complementarias** afecta cada ausencia, cruzando las fechas con el horario del profesor.
5. Jefatura exporta cada mes un fichero con el formato de la tabla **`FALTASPR` de Borland Paradox**, para integrarlo en IES2000 y generar el informe de Inspección.

## Reglas del juego

- **Es individual.** Cada persona hace su propia versión, en su propio repositorio.
- **Usar IA no solo se permite: se exige.** Lo que se evalúa es cómo la usas: tus prompts, el contexto que le das, lo que revisas y lo que corriges.
- **Nunca datos reales.** Ni de profesorado, ni horarios reales, ni justificantes reales. Trabajas con los datos sintéticos que se te entregan o con otros inventados por ti. Nada real entra en el repositorio ni en una conversación con una IA.
- **Los justificantes no se analizan con IA.** Es una decisión de Jefatura, porque son datos sensibles. La IA te ayuda a *construir* la aplicación; la aplicación no usa IA con datos de nadie.
- **Copiar** (entregar como tuyo el trabajo de otra persona, o dejar que lo copien) deja esa entrega en 0.
- **Fuera de alcance:** la firma electrónica del Anexo II (por ahora se imprime y se firma a mano) y la fusión con la base real de IES2000. Jefatura las contempla para más adelante.
- **Sin fechas aquí.** Cada entrega tiene su límite en la tarea de Teams correspondiente.

## Nivel mínimo y ampliación

El proyecto es largo y la Pieza 5 (formato binario de Paradox) es la más difícil. Para que no se coma todo el tiempo:

- **Nivel mínimo (aprobado):** piezas 1 a 4 funcionando de extremo a extremo y un exportador que genere los 16 campos con la estructura de `FALTASPR`, comprobado leyendo de vuelta el fichero.
- **Ampliación:** exportador que reproduzca byte a byte el `.DB` (y su índice `.PX`) de referencia que dio Jefatura, en `docs/AnexoII/referencia/`, y que se acepte en IES2000.

La rúbrica premia el nivel mínimo bien hecho y comprobado antes que una ampliación a medias.

## Fases y resultados de aprendizaje

| Fase | Qué haces | RA |
| --- | --- | :---: |
| [0. Punto de partida](00-punto-de-partida.md) | Entiendes el encargo y dejas listo el repositorio y el agente | condición |
| [1. Decisión y riesgos](01-decision-y-riesgos.md) | Decides qué hace la IA y qué no, con los riesgos y los datos a la vista | RA1 |
| [2. Especificación, contexto y prompts](02-especificacion-contexto-prompts.md) | Escribes qué construir y cómo hablar con la IA | RA2 y RA3 (b, g) |
| [3. Desarrollo con agentes](03-desarrollo-con-agentes.md) | Construyes las cinco piezas y revisas lo que genera la IA | RA3 |
| [4. Calidad, seguridad y despliegue](04-calidad-seguridad-despliegue.md) | Dejas la aplicación segura y lista para desplegar | RA4 (c, f, g) |
| [Cierre](05-cierre.md) | Documentas lo que has aprendido y limpias el repositorio | todos |

La [rúbrica](rubrica.md) detalla cómo se puntúa cada fase.

## Cómo está organizada cada fase

1. **Objetivo y criterios** de evaluación que trabajas.
2. **Fichas de conceptos.** Cada una tiene lo que necesitas saber *antes* de hacer la fase: qué es, para qué te sirve aquí y un ejemplo. Son breves a propósito.
3. **Tareas**, en orden.
4. **Entregables**: lo que tiene que existir en tu repositorio al terminar.
5. **Criterios de la rúbrica** de la fase, para que sepas qué se mira.

## Tu repositorio

Puedes **hacer un fork** de `iesgalileo-anexoII` o **crear uno propio** y subir lo que hayas descargado del original. En los dos casos:

- Añade a tu profesor como **colaborador** (usuario de GitHub: `alexcatesp`) para que pueda ver ramas, commits y *pull requests*.
- Mantén esta estructura mínima:

```
tu-repo/
├── README.md                  ← qué es tu proyecto y cómo se arranca (un comando)
├── AGENTS.md / CLAUDE.md / GEMINI.md   ← el que uses, escrito o revisado por ti
├── docs/
│   ├── diario.md              ← tu diario de prompts y decisiones (plantilla en plantillas/)
│   ├── especificacion.md
│   ├── decisiones.md
│   └── ...
├── datos-sinteticos/          ← solo datos inventados
├── src/ y tests/              ← tu aplicación
└── Dockerfile
```

- **Tu flujo de Git lo decides tú** (ramas por fase, por pieza, solo `main`…), pero el historial tiene que ser comprensible: commits pequeños y con mensajes que digan qué cambia y por qué.

## Evaluación en dos líneas

Cada fase se puntúa de 0 a 10: **50 % producto** (lo que entregas) y **50 % evidencia individual** (tus commits y *pull requests* y tu diario de prompts y decisiones). Para aprobar el módulo hay que superar cada RA con un 5 o más. Detalle en la [rúbrica](rubrica.md).

## Material de apoyo

- [`plantillas/diario.md`](../plantillas/diario.md): plantilla del diario de prompts y decisiones.
- `docs/AnexoII/`: el Anexo II oficial en blanco, la lista de documentación que acompaña a cada permiso, la estructura de la tabla `FALTASPR` (con una copia vacía de referencia) y la transcripción de la reunión con Jefatura.
- [Presentación de la guía](presentacion-guia-anexo-ii.pptx): una sección por fase, con las fichas de conceptos.
