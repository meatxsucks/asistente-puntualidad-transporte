# Asistente de puntualidad del transporte (DTPM)

Mide si los buses de Santiago cumplen la **frecuencia programada** y responde preguntas sobre eso, citando la fuente.

Toma las posiciones GPS del DTPM, mide el intervalo entre buses cuando pasan por un **punto de control** (una parada del programa de operación) y calcula qué porcentaje de esos intervalos cae dentro de lo programado, con ±20 % de tolerancia. Si hay menos de 3 intervalos, responde "datos insuficientes" en vez de inventar una cifra.

Proyecto final (Gate 3) de la Especialización en IA Generativa (Accenture/Skillnest), perfil Data / DevOps junior. Período: del 2 al 18 de diciembre de 2026 (39 h).

> **Estado:** Fases 0 a 6 listas: diseño, ingesta, colector probado contra la API real, indicador de cumplimiento, API con sus 5 capas, logs JSON por capa, modelo real, medición de la recuperación, y Docker con interfaz web. La defensa viene en la fase 7 (ver `docs/ficha_diseno_funcional.md`).

## Cómo funciona

```
API DTPM ──(colector, 1 foto/60 s)──► data/raw/ ──┐
DTPM_DIR (catálogo, frecuencias, paradas) ────────┼──► parsers ──► normalización y filtros ──► data/puntualidad.db
tests/fixtures/ (datos sintéticos) ───────────────┘                                            data/indice.json ◄── corpus/
```

Los diagramas completos están en [`docs/arquitectura.md`](docs/arquitectura.md) y las decisiones en [`docs/decisiones.md`](docs/decisiones.md).

## Puesta en marcha

```bash
python3.14 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
```

## Poblar la base

Un solo comando regenera desde cero la base SQLite y el índice. Se puede correr las veces que se quiera y deja siempre lo mismo.

```bash
# Con datos sintéticos (sin red ni claves): lo que usan las pruebas, Docker y la demo
python -m ingesta.reconstruir --fuente fixtures

# Con la muestra real versionada (una hora de fotos del DTPM, sin credenciales)
python -m ingesta.reconstruir --fuente muestra

# Con datos reales: catálogo y programa de operación desde DTPM_DIR, fotos desde data/raw/
python -m ingesta.reconstruir --fuente dtpm
```

Imprime solo conteos: tablas, lecturas descartadas por motivo y la huella del índice.

Para regenerar los datos sintéticos (semilla fija, mismo resultado siempre):

```bash
python scripts/generar_fixtures.py
```

## Recolectar fotos reales

```bash
python -m ingesta.colector --minutos 60
```

Guarda en `data/raw/` una foto de posiciones y otra de alertas por minuto, que es lo que la fuente se actualiza. Las patentes van en hash desde antes de escribir a disco. Ante un 429, un 5xx o un corte de red reintenta con espera de 15, 30 y 60 s. Ante un 401, un 403 o una IP no enrolada (`estado -103`) se detiene. El log solo muestra rutas, códigos y conteos.

Para explorar la API a mano está `probar_dtpm.ipynb`. Usa autenticación HTTP Basic, respeta 60 s entre consultas y enmascara las patentes. Queda fuera de git porque sus salidas traen datos reales.

## Levantar la API

```bash
uvicorn servicio.main:app --port 8000     # documentación interactiva en http://localhost:8000/docs
```

| Ruta | Qué hace |
|---|---|
| `GET /salud` | `{"estado": "ok", "base": "lista"}`, o `"sin construir"` si falta `data/puntualidad.db` |
| `POST /consultas` | Pregunta en texto libre → `{respuesta, fuentes, trace_id}` |
| `GET /servicios/{codigo}/cumplimiento?franja=PMA` | Cumplimiento por sentido; "datos insuficientes" con menos de 3 intervalos |
| `GET /servicios/{codigo}/alertas` | Alertas de la última foto, agrupadas por tipo y sin patentes |

```bash
curl -s -X POST localhost:8000/consultas -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Cuál es el cumplimiento del 506 de ida en la punta mañana?"}'
```

Cada pregunta pasa por 5 capas, un módulo por capa en `servicio/`:
1. **Filtro de entrada** (`filtro.py`): rechaza inyecciones con "No puedo atender esa solicitud.".
2. **Interpretador** (`interpretador.py`): saca servicio, sentido, franja y métrica, validados con Pydantic.
3. **Recuperación** (`recuperacion.py`): palabras clave sobre `corpus/`.
4. **Agente** (`agente.py`): llama a las herramientas de `analisis/` y redacta solo con sus datos.
5. **Comprobación de salida** (`comprobacion.py`): si una cifra no está en los datos, responde "No encuentro esa informacion".

Los errores tienen la forma `{"codigo", "mensaje"}`:
- 404 idéntico para cualquier servicio inexistente;
- 503 `fuente_no_disponible` sin base;
- 503 `modelo_no_disponible` con `MODELO=real` sin modelo disponible, sin caer al simulado.

Todos los casos (10 válidos, 10 inyecciones y 10 inválidos) están en `casos.py`.

**Modelo.** Por omisión el interpretador es `SimuladoModelo`: determinista, sin red y gratis.

Con `MODELO=real` y `OPENROUTER_API_KEY` usa DeepSeek (`deepseek/deepseek-v4.1-flash`) vía OpenRouter. El prompt está en `prompts/interpretador.md` y se versiona por su huella `sha256[:12]`, que muestra `/salud`. Si falta la clave o OpenRouter falla, responde 503: nunca cae al simulado.

**Logs.** Cada petición deja una línea JSON por capa con el mismo `trace_id`, que también va en la cabecera `X-Trace-Id`. Cada línea lleva:
- latencia;
- largos y conteos;
- códigos de servicio;
- tokens y costo en USD del modelo real.

Nunca lleva el texto de la pregunta ni patentes.

## Docker (API + interfaz)

```bash
docker compose up -d --build --wait   # API en :8000, interfaz web en :8080
python verificar_stack.py             # STK-1..7: arranca, salud, interfaz→API, 23 casos y baja limpia
docker compose down
```

- Monta `./data`: si existe `data/puntualidad.db` (la base real que arma `reconstruir --fuente dtpm`), la usa tal cual. Si no existe, la construye al arrancar desde `data/muestra/`, la hora real versionada. Así funciona también para quien clona el repo sin credenciales.
- `MODELO=real` por omisión: lee `OPENROUTER_API_KEY` del `.env`. Las credenciales del DTPM no entran al contenedor.
- Corre con un usuario sin privilegios (uid 10001) y tiene healthcheck sobre `/salud`. La interfaz espera a que la API esté sana.

## Pruebas y verificadores

```bash
python -m pytest -q             # todo, en menos de 1 s y sin red
python verificar_ficha.py       # formato de la ficha y de la revisión de alcance
python scripts/generar_diagramas.py   # regenera los PNG de docs/arquitectura/ (Graphviz)
python scripts/evaluar_recuperacion.py   # precision@k y recall@k sobre 15 preguntas etiquetadas
```

## Variables de entorno

Se copian de `.env.example` a `.env`, que nunca se commitea.

| Variable | Para qué | Por omisión |
|---|---|---|
| `FUENTE` | `dtpm`, `muestra` o `fixtures` (solo pruebas) | `dtpm` en `.env.example` |
| `MODELO` | `real` (app, Docker y demo) o `simulado` (pruebas) | `real` en `.env.example` y compose; el código y `pytest` usan `simulado` |
| `DTSM_USER`, `DTSM_PASSWORD` | Credenciales de la API del DTPM (autenticación HTTP, en la cabecera `Authorization`) | — |
| `DTPM_DIR` | Carpeta con el catálogo y el programa de operación | — |
| `OPENROUTER_API_KEY` | Modelo real (DeepSeek vía OpenRouter) | — |
| `GEMINI_API_KEY` | Reutilizada del proyecto anterior | — |
| `RAW_DIR` | Carpeta de fotos para `reconstruir --fuente dtpm`; sirve para dejar un día completo (unos 10 GB) fuera de OneDrive | `data/raw` |
| `VIGENCIA_MIN` | Minutos de vigencia de una lectura GPS (D-01) | `5` |

## Estructura

```
ingesta/            colector, parsers, normalización de códigos, UTM, carga a SQLite, índice y reconstrucción
analisis/           pasos por punto de control, intervalos, cumplimiento y herramientas del agente
servicio/           API FastAPI: main, errores, datos y las 5 capas de una consulta
corpus/             notas que la recuperación cita (archivo#sección)
scripts/            generar_fixtures.py, generar_muestra.py, generar_diagramas.py
interfaz/           interfaz web (RF-08): línea de tiempo de pasadas reales frente al programa por servicio y franja, y chat
Dockerfile, compose.yaml   imagen de la API y stack API + interfaz
verificar_stack.py  verificador del stack Docker (STK-1..7)
casos.py            casos de la API: 10 válidos, 10 inyecciones y 10 inválidos
tests/              pruebas; tests/fixtures/ son los datos sintéticos
docs/               ficha, revisión de alcance, arquitectura (diagramas .dot y .png) y decisiones
verificar_ficha.py  verificador de la ficha de diseño
```

## Datos

| Qué | Dónde | ¿Se commitea? |
|---|---|---|
| Datos sintéticos: 60 fotos, catálogo, frecuencias y paradas, con casos sucios y patentes ficticias `TEST..` | `tests/fixtures/` | Sí |
| Muestra real autorizada: catálogo, frecuencias y paradas en CSV, y una hora de fotos de buses comerciales (`.json.gz`, patentes con hash) | `data/muestra/` | Sí (`scripts/generar_muestra.py`) |
| Catálogo y programa de operación reales, descargados del sitio del DTPM | `DTPM_DIR` | No |
| Fotos reales del colector, con patentes ya convertidas a hash | `data/raw/` | No (`.gitignore`) |
| Base y índice generados | `data/puntualidad.db`, `data/indice.json` | No (`.gitignore`) |
| Credenciales | `.env` | No (`.gitignore`) |
| Notebook de exploración, con salidas reales | `probar_dtpm.ipynb` | No (`.gitignore`) |

Las patentes se guardan como `sha256(patente)[:10]` desde la ingesta (D-05). Nunca aparecen en la base, los logs ni las respuestas.
