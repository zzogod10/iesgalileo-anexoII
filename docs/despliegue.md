# Plan de despliegue

**Estado:** el `Dockerfile` está escrito y su comando de arranque se ha probado en local con gunicorn; la construcción de la imagen **no se pudo ejecutar** en el entorno del agente (sin demonio Docker). Comprobarlo en tu equipo con los comandos de abajo antes de darlo por bueno.

## Construir y probar

```bash
docker build -t anexo2 .
docker run --rm anexo2 python -m unittest discover          # las pruebas dentro del contenedor
docker run --rm -p 8080:8080 -e SECRET_KEY=$(openssl rand -hex 32) \
  -e APP_ENV=dev -e DEMO_PASSWORD=demo-local anexo2          # http://localhost:8080
curl localhost:8080/salud                                    # {"estado":"ok"}
docker run --rm anexo2                                       # debe fallar: falta SECRET_KEY
```

## Variables de entorno

| Variable | Obligatoria | Para qué |
|---|---|---|
| `SECRET_KEY` | Sí (producción) | Firma de la sesión. Aleatoria, larga, en el gestor de secretos del servicio; nunca en Git |
| `PORT` | No (8080) | Puerto donde escucha; Cloud Run lo inyecta |
| `DATABASE_PATH` | No (`/data/anexo2.sqlite`) | Ruta de la base SQLite |
| `UPLOAD_DIR` | No (`/data/justificantes`) | Carpeta de justificantes |
| `APP_ENV` | No (`prod`) | `dev` permite clave temporal y usuarios de demostración. **No usar en producción** |
| `DEMO_PASSWORD` | Solo demo | Contraseña de los usuarios sintéticos |

## Arranque

`gunicorn` con un proceso y cuatro hilos (`CMD` del `Dockerfile`), usuario sin privilegios, escuchando en `$PORT`. Se usa un solo proceso porque SQLite local no gestiona bien varios escritores.

## Qué se pierde al reiniciar

En un contenedor, `/data` (base SQLite y justificantes) **desaparece** al reiniciar o reescalar el servicio. Es lo que pasa en Cloud Run con el sistema de ficheros por defecto.

- **Para la demo de clase:** se acepta; los datos son sintéticos y se vuelven a sembrar con `APP_ENV=dev`.
- **Para uso real:** (1) base de datos gestionada (p. ej. PostgreSQL en Cloud SQL) cambiando `db.py` detrás de `DATABASE_PATH`/`DATABASE_URL`; (2) justificantes en almacenamiento de objetos (Cloud Storage) con acceso privado y caducidad según la política de conservación de la Fase 1; (3) el fichero `FALTASPR` exportado se descarga y se entrega a Jefatura, no se conserva en el servidor.
- Alternativa mínima: volumen montado en `/data` (en Cloud Run, montaje de un bucket), válido solo con una instancia.

## Pendiente de acordar con el profesor

Cuenta y proyecto de Google Cloud (los gestiona el profesor), región y política de conservación de justificantes.
