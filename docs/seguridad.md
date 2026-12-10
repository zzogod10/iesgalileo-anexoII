# Revisión de seguridad (Fase 4)

Revisión de la lista de la guía sobre la rama con el esqueleto web (formulario, subida de justificante, roles). Se actualizará cuando lleguen el panel, el PDF y el exportador. **Estado: borrador del agente, pendiente de que el alumno lo revise y lo haga suyo.**

| Punto | Qué se encontró | Qué se hizo | Prueba |
|---|---|---|---|
| Secretos en código e historial | Búsqueda en todo el historial (`git log -p`): no hay claves; `.env.example` solo trae nombres sin valor y `.env` está en `.gitignore`. `SECRET_KEY` se lee del entorno y la app **no arranca** sin ella fuera de `APP_ENV=dev`. | Nada que corregir. Se añade `.dockerignore` para que `.env` y `data/` no entren en la imagen. | `test_sin_secret_key_en_produccion_no_arranca` |
| Entradas sin validar | Formulario: fechas, casilla, letra y sesión ya se validaban en servidor. Adjunto: solo se comprobaba la **extensión** (un ejecutable renombrado a `.pdf` pasaba). Un fichero de 6 MB devolvía una página de error genérica. | Se comprueba la **firma** del fichero (PDF/PNG/JPG) y se responde 413 con mensaje claro. El nombre guardado es un UUID, nunca el del usuario. | `test_adjunto_con_extension_falsa_rechazado`, `test_fichero_enorme_413_con_mensaje` |
| Roles | Cada ruta del profesor exige rol; una solicitud ajena responde 404 (no revela que existe); el director no entra al formulario. | Sin cambios. **Pendiente** al llegar el panel: probar que un profesor recibe 403 en él. | `test_profesor_no_ve_solicitud_ajena`, `test_director_no_entra_al_formulario` |
| CSRF y sesión | Hay token CSRF en todos los POST. La cookie no llevaba `Secure`. | `SESSION_COOKIE_SECURE` activo salvo en `APP_ENV=dev`. | `test_sin_csrf_rechazado` |
| Cabeceras | No había ninguna de seguridad. | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` y una CSP restrictiva. | `test_cabeceras_de_seguridad` |
| Datos personales en logs y errores | La app no escribe logs propios; los mensajes de error no incluyen datos del profesor ni del justificante. | Regla para el futuro: ningún `print` ni `logging` con contenido de solicitudes, justificantes o NIF. Revisar en cada PR. | Revisión manual (`grep -rn "print\|logging" src`) |
| Dependencias | `flask`, `gunicorn` y `pypdf` existen, son de uso común y se instalan de PyPI con versión mínima. | **Pendiente**: fijar versiones exactas (`pip freeze`) antes de la entrega y pasar `pip-audit`. | — |

## Defectos reales de esta revisión (para `revision-critica.md`)

1. **Adjunto con extensión falsa.** Caso: subir un fichero `MZ…` llamado `falso.pdf`. Se aceptaba. Detectado leyendo `validar_adjunto`; corregido comprobando la firma. Prueba: `test_adjunto_con_extension_falsa_rechazado`.
2. **Mi propia corrección rompió la interfaz.** Caso: con la CSP `default-src 'self'` el `<style>` en línea de `base.html` se bloquea y la página queda sin estilos. Lo detectó la revisión del agente jefe, no mis pruebas. Corregido moviendo el CSS a `/static/estilo.css`. Prueba: `test_estilos_compatibles_con_la_csp`. Lección: una prueba de cabeceras no basta; hay que mirar la página con ellas.
3. **Cookie de sesión sin `Secure`** y sin cabeceras. Caso: sesión enviable por HTTP plano. Corregido (ver tabla).

## Riesgos que quedan (decisión del alumno)

- **Sin límite de intentos de login.** Aceptable en el entorno de clase con usuarios simulados; en producción real haría falta bloqueo o SSO del centro.
- **Contraseñas de demostración**: solo existen con `APP_ENV=dev` y `DEMO_PASSWORD`; en producción no se crean usuarios.
- **Justificantes (posibles datos de salud)** en disco local sin cifrar: en producción irán a almacenamiento externo con acceso restringido (ver `despliegue.md`).
