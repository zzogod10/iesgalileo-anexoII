# iesgalileo-anexoII

Proyecto de 2º DAW (módulo IADW) con Jefatura de Estudios del IES Galileo: gestionar los Anexos II de ausencias del profesorado.

Flujo: formulario web → PDF del Anexo II → revisión por dirección (justificante junto a lo solicitado, ajuste de franjas) → exportación a `FALTASPR` (Borland Paradox 4.x) para IES2000.

Cada alumno lo desarrolla **de forma individual, con ayuda de IA**, en su propio repositorio (fork o copia) y con el profesor como colaborador.

## Contenido
- [`guia/`](guia/README.md): guía de trabajo del alumnado, por fases y en correspondencia con los RA, con la [rúbrica](guia/rubrica.md) y la [presentación](guia/presentacion-guia-anexo-ii.pptx) (47 diapositivas, una sección por fase).
- [`plantillas/diario.md`](plantillas/diario.md): plantilla del diario de prompts y decisiones.
- `docs/AnexoII/`: transcripción de la reunión con Jefatura, Anexo II en blanco, documentación a aportar, estructura de `FALTASPR` y presentación resumen generada con IA.

## Pendiente de Jefatura de Estudios
Formato del horario (HORA2026), tabla de letras de motivo (el CSV usa A–L y una Z, y hay registros sin letra), códigos de sesión (`#`, 1–7, N1–N5 y 3R), tipos de hora y franjas (`H#`) de HORA2026, tabla profesor ↔ código de cuatro caracteres, criterio de horas de reducción y mensuales, y un `FALTASPR.DB` de referencia (copia, anonimizada). Todo ello se pidió a Jefatura por correo. En la guía aparece como **PENDIENTE**. Después: `datos-sinteticos/` con profesorado, horarios y faltas inventados.

## Datos reales
Los datos reales (historial de faltas, horarios, tablas de profesorado, ficheros `.db`) **no se suben al repositorio**: están en `.gitignore`. El alumnado trabaja solo con datos sintéticos.

## Nota para el profesorado
Este repositorio no incluye `CLAUDE.md`, `AGENTS.md` ni `GEMINI.md` en la raíz a propósito: parte de la evaluación es que el alumnado escriba o revise el suyo. Si se añadiera uno aquí, los forks lo heredarían.
