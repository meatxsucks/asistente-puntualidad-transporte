FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/app/data/puntualidad.db \
    INDICE_PATH=/app/data/indice.json \
    FUENTE=muestra \
    MODELO=simulado

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ingesta/ ingesta/
COPY analisis/ analisis/
COPY servicio/ servicio/
COPY corpus/ corpus/
COPY prompts/ prompts/
COPY data/muestra/ data/muestra/

# Los archivos de OneDrive llegan con permisos 600: se hacen legibles para el usuario sin privilegios
RUN useradd --create-home --uid 10001 app && chmod -R a+rX /app && chown -R app /app/data
USER app
EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --start-period=120s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

# Sin base montada (quien clona el repo), la construye desde FUENTE; con la base real montada, la usa tal cual.
CMD ["sh", "-c", "[ -f \"$DB_PATH\" ] || python -m ingesta.reconstruir --fuente \"$FUENTE\" --db \"$DB_PATH\" --indice \"$INDICE_PATH\"; exec uvicorn servicio.main:app --host 0.0.0.0 --port 8000"]
