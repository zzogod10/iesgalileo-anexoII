# Fase 4 · Calidad, seguridad y despliegue

**RA4** · Criterios **c, f, g** *(los demás criterios del RA4, que tratan de integrar un servicio de IA, se evalúan con el proyecto del chatbot)*

## Objetivo

Dejar la aplicación **segura, robusta y lista para desplegar**. Cuando termines, tu aplicación tiene que poder **arrancar en un contenedor** sin cambiar el código. El despliegue real de la mejor versión lo haremos **juntos en clase**, en el entorno de Google del centro.

## Fichas de conceptos

### Secretos y variables de entorno

**Qué es.** Un **secreto** es cualquier valor que no debe ser público: contraseñas, claves de API, tokens, cadenas de conexión. No se escriben en el código ni se suben a Git. Se guardan en **variables de entorno** o en un gestor de secretos.

**Para qué te sirve aquí.** Aunque este proyecto no use servicios de IA, sí tiene secretos: la conexión a la base de datos, la clave que firma las sesiones, las credenciales del almacenamiento. Si una clave llega a un repositorio, **hay que revocarla y cambiarla**, aunque la borres después: queda en el historial.

**Ejemplo.** `DATABASE_URL` en un fichero `.env` que está en `.gitignore`, y un `.env.example` con nombres pero sin valores.

**Flojo / mejor.**
> Flojo: la contraseña escrita en `config.py`.
> Mejor: `os.environ["DATABASE_URL"]`, con un error claro si falta.

### Privacidad en producción

**Qué es.** Cumplir en el sistema lo que dijiste en la Fase 1: acceso solo para quien debe, datos mínimos, conservación limitada y **sin datos personales en los registros** (*logs*).

**Para qué te sirve aquí.** El panel de revisión enseña datos de salud potenciales. Hace falta **control de acceso por roles**, saber quién consultó qué, y no escribir el contenido de un justificante en un registro de errores.

**Ejemplo.** Un fallo del PDF no debe volcar en el *log* los datos del profesor.

### Errores, tiempos de espera y respuestas no válidas

**Qué es.** Lo que el sistema hace cuando algo sale mal: un fichero demasiado grande, un horario que no existe, una base de datos que no responde. Un sistema robusto **falla con claridad**: mensaje útil para el usuario, detalle para el desarrollador, y nunca un dato perdido.

**Para qué te sirve aquí.** Si el exportador recibe una solicitud sin horario, lo correcto no es generar una fila a medias, sino parar y decir qué falta.

**Ejemplo.** «No se puede exportar: la solicitud 17 no tiene horario asociado» frente a un error genérico o un fichero corrupto.

### Contenedor y despliegue

**Qué es.** Un **contenedor** empaqueta tu aplicación con todo lo que necesita para ejecutarse (el sistema base, las librerías, la configuración). Se define con un `Dockerfile`. El mismo contenedor funciona en tu portátil y en un servidor, con **cualquier lenguaje**.

**Para qué te sirve aquí.** El centro usa el entorno de Google, donde no tenéis permisos de administración sobre el entorno de la Junta. Un contenedor es el formato más flexible para desplegar en Google Cloud (por ejemplo, en **Cloud Run**), y permite que cada uno haya elegido la tecnología que prefiera.

**Lo que tienes que tener en cuenta.**
- **Los ficheros dentro del contenedor no persisten.** Si guardas datos en un fichero local (una base SQLite, los justificantes), se pierden cuando el servicio se reinicia. En producción hay que usar un almacenamiento externo (una base de datos gestionada, almacenamiento de ficheros en la nube).
- La configuración entra por **variables de entorno**.
- Debe poder **arrancar con un comando** y **escuchar en el puerto que le indiquen**.
- Los servicios de Google Cloud pueden exigir una cuenta de facturación, aunque haya capa gratuita. **Eso lo gestiona el profesor en clase**; tú no necesitas tarjeta ni cuenta.
- **Comprueba siempre la documentación oficial vigente**, porque las condiciones y los precios cambian.

**Ejemplo.** Un `Dockerfile` que instala dependencias, copia el código, expone un puerto y arranca la aplicación; y una forma de cambiar de «ficheros locales» a «base de datos externa» con una variable.

**Flojo / mejor.**
> Flojo: «Haz un Dockerfile» y subirlo sin probarlo.
> Mejor: construir la imagen, arrancarla en local, ejecutar las pruebas dentro del contenedor y comprobar que, al reiniciarla, entiendes qué datos se pierden.

## Tareas

1. **Revisión de seguridad.** Pasa esta lista por tu proyecto y anota qué encontraste y qué corregiste:
   - Secretos en el código o en el historial de Git.
   - Entradas sin validar (formulario, subida de ficheros: tipo, tamaño, nombre).
   - Acceso por roles: ¿puede un profesor ver las solicitudes de otro? ¿Puede abrir el panel del director?
   - Datos personales en *logs* o en mensajes de error.
   - Dependencias: ¿las conoces, existen, están al día?
2. **Gestión de errores.** Revisa los puntos donde puede fallar (adjunto, horario ausente, exportación) y asegúrate de que fallan con claridad. Añade pruebas.
3. **Contenedor.** Escribe o revisa tu `Dockerfile`, **constrúyelo, ejecútalo en local y comprueba que las pruebas pasan dentro**.
4. **Plan de despliegue.** Documenta en `docs/despliegue.md`: qué variables de entorno necesita, qué almacenamiento externo hace falta para base de datos y justificantes, cómo se arranca, y qué se pierde si se reinicia.
5. **Privacidad.** Contrasta tu aplicación con el inventario de la Fase 1: ¿se recoge algo que habías eliminado? ¿Se conserva más de lo previsto?
6. **Diario.** Entradas con las decisiones y los defectos encontrados.

## Entregables

- `Dockerfile` que construye y arranca la aplicación.
- `.env.example` y `.gitignore` revisados.
- `docs/seguridad.md` con la revisión y las correcciones.
- `docs/despliegue.md`.
- Pruebas que cubren los errores principales.
- `docs/diario.md` actualizado.

## Criterios de la rúbrica de esta fase

- Secretos fuera del repositorio y del historial.
- Errores tratados con claridad, sin perder datos.
- Privacidad coherente con lo que se dijo en la Fase 1.
- Contenedor que funciona y plan de despliegue realista (persistencia incluida).
- Evidencia individual: commits y diario de la fase.
