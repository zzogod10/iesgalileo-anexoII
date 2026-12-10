# Anexo II · imagen de la aplicación (Flask + gunicorn). Solo datos sintéticos.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PORT=8080 \
    DATABASE_PATH=/data/anexo2.sqlite \
    UPLOAD_DIR=/data/justificantes

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY tests ./tests

# Usuario sin privilegios; /data es el único directorio donde escribe la app.
RUN useradd --system --no-create-home app && mkdir /data && chown app /data
USER app

EXPOSE 8080

# SECRET_KEY es obligatoria (la app no arranca sin ella en APP_ENV=prod).
# Un solo proceso con hilos: SQLite local no admite varios escritores de forma cómoda.
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 4 'anexo2.web:crear_app()'"]
