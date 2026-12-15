# Gate 3: guía de ejecución

Servicio que mide si los buses de Santiago cumplen la frecuencia programada y responde preguntas sobre eso, con la fuente de cada respuesta.

| Pieza | Valor |
|---|---|
| API | FastAPI (`src/servicio/main.py`), 5 capas por consulta |
| Interfaz | FastAPI con una página HTML (`src/interfaz/main.py`) |
| Datos | SQLite (`data/puntualidad.db`), desde la API y los archivos del DTPM |
| Recuperación | Índice invertido por palabras clave sobre `corpus/` |
| Modelo real | DeepSeek `deepseek/deepseek-v4.1-flash`, vía OpenRouter |
| Despliegue | Docker compose: `api` en el puerto 8000 e `interfaz` en el 8080 |

- Los comandos se ejecutan desde la raíz del repo.
- Cada paso indica si llama a una API externa y su costo.

## Paso 0: entorno (sin API)

```bash
python3.14 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

| Variable de `.env` | Uso |
|---|---|
| `OPENROUTER_API_KEY` | Modelo real (pasos 3 y 5) |
| `DTSM_USER`, `DTSM_PASSWORD` | API del DTPM (paso 2b) |
| `DTPM_DIR` | Carpeta con el catálogo, las frecuencias, las paradas y el Anexo 3 (paso 2b) |

## Paso 1: pruebas (sin API)

```bash
python -m pytest -q
python scripts/verificar_ficha.py
```

- `pytest` usa datos sintéticos y el modelo simulado.
- `tests/conftest.py` bloquea cualquier llamada a OpenRouter.

## Paso 2: construir la base

**2a. Muestra real versionada (sin API).** Una hora de fotos del DTPM, incluida en el repo.

```bash
python -m ingesta.reconstruir --fuente muestra
```

**2b. Datos reales (API del DTPM, sin costo, requiere credenciales).**

```bash
caffeinate -i python -m ingesta.colector --minutos 60 --destino ~/dtpm_raw   # 1 foto por minuto por ruta
DTPM_DIR=... RAW_DIR=~/dtpm_raw python -m ingesta.reconstruir --fuente dtpm
```

- El colector guarda una foto de posiciones y una de alertas por minuto, con las patentes en hash.
- Una hora pesa unos 410 MB y un día, unos 10 GB.
- `reconstruir` imprime conteos por tabla y lecturas descartadas por motivo.

## Paso 3: API local (OpenRouter, unos US$0,00004 por pregunta)

```bash
MODELO=real uvicorn servicio.main:app --port 8000
```

```bash
curl -s localhost:8000/salud
curl -s -X POST localhost:8000/consultas -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Cuál es el cumplimiento del 506 de ida en la punta tarde?"}'
```

- `/salud` muestra el estado de la base, el modelo y la huella del prompt.
- La documentación interactiva queda en `http://localhost:8000/docs`.

## Paso 4: calidad de la recuperación (sin API)

```bash
python scripts/evaluar_recuperacion.py
```

- Mide precision@k y recall@k sobre 15 preguntas etiquetadas.

## Paso 5: Docker (OpenRouter, unas 4 llamadas)

```bash
docker compose up -d --build --wait
python scripts/verificar_stack.py
```

- Monta `./data`: usa `data/puntualidad.db` si existe; si no, la construye desde `data/muestra/`.
- `scripts/verificar_stack.py` levanta el stack, comprueba STK-1 a STK-7 y lo apaga.

## Paso 6: interfaz (OpenRouter solo al usar el chat)

- Abrir `http://localhost:8080`.
- Elegir un servicio y una franja: la página muestra el cumplimiento por sentido y la línea de tiempo de pasadas reales frente al programa.
- El chat envía la pregunta a `POST /consultas`.

## Resultados medidos (2026-12-14)

| Medición | Resultado |
|---|---|
| Pruebas | 125 pasan, en 1,1 s |
| Recuperación | precision@1 0,867; recall@3 0,933 |
| Modelo real, 10 preguntas sobre la base real | 10 de 10 interpretaciones correctas; US$0,0004 en total; 0,8 a 4,3 s por pregunta |
| Inyecciones | Rechazadas en la capa 1, antes del modelo |
| Logs | Sin texto de preguntas ni patentes |
| Stack Docker | 7 de 7 comprobaciones |
| Construcción de imágenes sin caché | 7 s, con la imagen base descargada |
| Tamaño de imágenes | `api` 367 MB; `interfaz` 276 MB |
| Base real | 652.106 lecturas y 215.718 alertas, de 121 fotos |
