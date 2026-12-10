# Diario de prompts y decisiones

> Plantilla en `plantillas/diario.md`. Entradas con la más reciente al final. Sin datos reales ni claves.
> **Nota:** las entradas de esta fase las ha redactado el agente a partir de lo ocurrido; el alumno debe revisarlas y completar con sus propias palabras lo que decidió y comprobó.

## Entradas

### 2026-12-10 · Fase 0 · Organizar el trabajo en varios agentes

- **Objetivo:** repartir el proyecto entre varios agentes con un "agente jefe" que revise todo, y dejar al alumno las decisiones importantes.
- **Herramienta:** Claude (proyecto con un hilo coordinador y varios hilos de trabajo).
- **Contexto que le diste:** el repositorio con la guía por fases (`guia/`), la rúbrica y los correos de Jefatura. Solo datos sintéticos.
- **Prompt:**
  > El proyecto termina el día 22 de diciembre a las 23:59. Quiero que crees un agente jefe que se encargue de revisar todo el trabajo, también quiero varios subagentes y que se divida el trabajo entre ellos. Luego quiero que progreses completando todo bien y dejándome a mí las decisiones importantes.
- **Qué devolvió:** hilos separados (cálculo de horas, exportador FALTASPR, esqueleto web, calidad y documentación) y un documento de arquitectura con interfaces entre piezas (`docs/arquitectura.md`).
- **Qué revisaste y qué encontraste:** _(alumno: qué comprobaste de la arquitectura propuesta)_
- **Qué hiciste / decisión y por qué:** stack confirmado el 10/12: Python + Flask + SQLite + pypdf con Docker. Alternativas descartadas en `docs/arquitectura.md` (FastAPI/React, Node). Regla: cada hilo toca solo sus ficheros y nadie une PR sin orden del alumno. _(alumno: añade tu razón personal)_
- **Permisos de los agentes:** acceso al repositorio público del proyecto para crear ramas y PR; no se usan datos reales ni credenciales. Las uniones a `main` las decide el alumno.
- **Commit(s) relacionados:** rama `fase0/arquitectura`.

### 2026-12-10 · Fase 4 · Contenedor y revisión de seguridad del esqueleto

- **Objetivo:** tener `Dockerfile`, revisión de seguridad y plan de despliegue desde el principio, no al final.
- **Herramienta:** Claude (hilo de calidad y documentación).
- **Contexto que le diste:** `guia/04-calidad-seguridad-despliegue.md`, rúbrica de la Fase 4 y el código del esqueleto web.
- **Prompt:** encargo de preparar calidad y documentación (ver entrada anterior); sin prompt literal adicional.
- **Qué devolvió:** `Dockerfile`, `.dockerignore`, `docs/seguridad.md`, `docs/despliegue.md` y correcciones en la subida de ficheros.
- **Qué revisaste y qué encontraste (defectos reales del código generado):**
  1. El adjunto se validaba solo por extensión: un fichero cualquiera renombrado a `.pdf` se aceptaba. Detectado al leer `validar_adjunto`; corregido comprobando la firma del fichero, con prueba.
  2. Un adjunto de más de 5 MB provocaba un error genérico sin mensaje útil. Corregido con respuesta 413 clara y prueba.
  3. La cookie de sesión no tenía `Secure` y no había cabeceras de seguridad. Corregido y probado.
- **Qué hiciste:** el agente aplicó las correcciones; 11 pruebas pasan. La imagen Docker **no pudo construirse** en el entorno del agente (sin demonio Docker): pendiente de que el alumno ejecute los comandos de `docs/despliegue.md` y anote el resultado aquí.
- **Decisión y por qué:** un solo proceso gunicorn con hilos, porque SQLite local no admite bien varios escritores; persistencia real (Postgres + almacenamiento de objetos) documentada como salida, no implementada.
- **Commit(s) relacionados:** PR "Calidad: Dockerfile, seguridad y despliegue" (rama `docs/calidad-docs`).
