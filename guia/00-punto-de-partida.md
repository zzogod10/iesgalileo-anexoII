# Fase 0 · Punto de partida

**Condición para evaluar las fases siguientes.** Esta fase no puntúa por sí misma, pero si no está hecha no se puede revisar tu trabajo.

## Objetivo

Entender el encargo y dejar listo tu entorno: repositorio, colaborador, agente de IA funcionando y diario abierto.

## Lo que vas a construir

```
Profesor ──► Formulario web ──► Almacén ──► PDF del Anexo II (imprimir, firmar, archivar)
                 │                 ▲
          sube el justificante     │
                                   │
Director ──► Panel de revisión ────┘   (justificante junto a lo solicitado;
                                        justificada o no; ajustar franjas)
                                   │
Jefatura ──► Exportar el mes ──► fichero FALTASPR (Paradox) ──► IES2000
```

Cinco piezas: **formulario**, **almacenamiento**, **PDF del Anexo II**, **panel de revisión** y **exportador a Paradox**. Entre ellas, un cálculo que las une: dadas unas fechas y un profesor, **cuántas horas lectivas y cuántas complementarias** quedan afectadas según su horario.

### Qué te llega ya hecho

En `docs/AnexoII/` tienes:

- el **Anexo II oficial en blanco** (el formato que debe respetar tu PDF);
- la **documentación que acompaña a cada permiso** (te servirá para saber qué justificante pedir en el formulario);
- la **estructura de la tabla `FALTASPR`** (los 16 campos que debe llevar tu exportación) y una **copia vacía** de la tabla real, con su índice, en `docs/AnexoII/referencia/`;
- la **transcripción de la reunión** con Jefatura de Estudios, donde explican el problema con sus palabras;
- una **presentación** resumen.

> **Ojo con la presentación.** Está generada con IA y propone cosas que Jefatura **ha descartado** (analizar los justificantes con IA local, por ejemplo) y afirma cosas muy rotundas («tasa de error nula»). Léela como una propuesta, no como el encargo. El encargo es lo que dice la transcripción.

Los datos sintéticos (profesorado, horarios y faltas inventados) están en `datos-sinteticos/`. Se entregan con el formato de horarios real de HORA2026 (ver [Formato del horario](03-desarrollo-con-agentes.md#formato-del-horario-hora2026)). Jefatura ya ha explicado las horas de reducción (solo `DD`) y las mensuales (reuniones, introducidas a mano); la tabla profesor ↔ código es `PROFESORES_SINTETICO.csv` (en producción la carga Jefatura a partir de `PROFESOR.DB`).

Lo que sabes ya del historial real (sin verlo) y Jefatura ha confirmado: los motivos se clasifican con **letras** (de la A a la L; el historial tiene además una `Z` y registros sin letra, que se ignoran), la sesión es `#` (jornada completa), un número del 1 al 7 o `N1`…`N6` (turno de tarde), y el recreo no se contabiliza. La tabla **no tiene un campo identificador**: cada fila se distingue por su clave primaria, formada por los seis primeros campos (`Anno`, `Mes`, `Diac`, `Diaf`, `Profesor`, `Sesioninicio`). Lo que no esté confirmado, trátalo como hipótesis y anótalo así en tu especificación.

## Fichas de conceptos

### Agente de IA

**Qué es.** Un asistente de chat responde y ya está. Un **agente** actúa: lee tus ficheros, escribe código, ejecuta comandos y mira el resultado para decidir el siguiente paso. Por dentro es un bucle: *instrucción → el modelo decide → usa una herramienta → observa el resultado → repite hasta terminar*.

**Para qué te sirve aquí.** Vas a construir una aplicación entera, y un agente puede crear ficheros, ejecutar tus pruebas y corregirse. Pero es probabilístico: puede equivocarse con total seguridad, así que todo lo que hace hay que comprobarlo.

**Ejemplo.** Le pides «crea el formulario del Anexo II». El agente crea ficheros, arranca la aplicación, ve que falla un campo y lo corrige. Tú tienes que comprobar que el resultado respeta el Anexo II de verdad.

**Flojo / mejor.**
> Flojo: «Haz la app del Anexo II».
> Mejor: «Lee `docs/AnexoII/` y propón (sin escribir código aún) la lista de pantallas y datos que necesita el formulario del profesor. Pregúntame lo que dudes».

### Herramientas, MCP y permisos

**Qué es.** Una **herramienta** es una acción que el agente puede ejecutar: leer un fichero, escribir, ejecutar un comando, buscar en internet. **MCP** es un estándar para conectar al agente con herramientas externas (una base de datos, un calendario, un navegador). Los **permisos** controlan qué puede hacer sin preguntarte.

**Para qué te sirve aquí.** Cuanto más puede hacer un agente, más daño puede hacer: borrar ficheros, subir una clave a GitHub o leer datos que no debía. Concede permisos con criterio y conecta solo lo que necesitas.

**Ejemplo.** Permitir al agente ejecutar tus pruebas sin preguntar es razonable. Permitirle `git push` o borrar carpetas sin avisar, no.

**Flojo / mejor.**
> Flojo: dar acceso total a todo «para que no moleste».
> Mejor: permitir lectura y ejecución de pruebas; pedir confirmación para escribir fuera de `src/` y para cualquier comando de Git que modifique el historial.

### Git como red de seguridad

**Qué es.** Un historial de cambios que te permite volver atrás. Con un agente, nunca trabajes en una carpeta sin Git: un cambio mal hecho se deshace en segundos.

**Para qué te sirve aquí.** Además, tu historial es parte de tu evidencia: se ve cuándo hiciste qué, y se compara con tu diario.

**Ejemplo.** Haces un commit antes de pedirle un cambio grande. Si sale mal, `git restore` o `git revert` y vuelves.

## Tareas

1. **Lee el encargo.** Transcripción y Anexo II. Escribe, con tus palabras y en cinco líneas, qué problema resuelves y para quién.
2. **Prepara tu repositorio** (fork o propio) y **añade a tu profesor como colaborador**.
3. **Elige tu agente** (el que prefieras: Claude Code, Gemini CLI, Codex u otro) y **compruébalo**: algunos entornos del dominio educativo bloquean instalaciones en rutas estándar. Haz una prueba sencilla y anota qué ha pasado.
4. **Crea tu `docs/diario.md`** a partir de `plantillas/diario.md` y escribe la primera entrada: tu agente, cómo lo has instalado y los permisos que le has dado.
5. **Haz el primer commit** con un `README.md` mínimo.

## Entregables

- Tu repositorio con el profesor como colaborador.
- `README.md` mínimo.
- `docs/diario.md` con al menos una entrada.
- Una nota en el diario con el agente elegido, los permisos concedidos y por qué.

## Antes de pasar a la Fase 1

- [ ] Sé explicar con mis palabras qué hace cada una de las cinco piezas.
- [ ] Mi agente funciona y sé qué permisos tiene.
- [ ] Mi repositorio tiene Git y mi profesor puede verlo.
