# Asistente de puntualidad del transporte (DTPM)

Mide si los buses de Santiago cumplen la **frecuencia programada** y responde preguntas sobre eso, citando la fuente.

- Toma las posiciones GPS que publica el DTPM cada minuto.
- Mide el intervalo entre buses al pasar por un **punto de control**: la parada central de cada recorrido.
- Compara cada intervalo con el programado: cumple si se aleja 20 % o menos.
- Con menos de 3 intervalos, responde "datos insuficientes".

Proyecto final (Gate 3) de la Especialización en IA Generativa (Accenture/Skillnest), perfil Data / DevOps. Período: del 2 al 18 de diciembre de 2026 (39 h).

> **Estado:** Fases 0 a 7: datos, colector, indicador, API con 5 capas, modelo real, Docker con interfaz web, documentación de entrega y video. Pendiente: informe de un día laboral completo.

## Video de presentación

[![Video de presentación en YouTube (8:56)](docs/video_portada.png)](https://youtu.be/0_l_-4WwGR0)

**[Ver en YouTube (8:56)](https://youtu.be/0_l_-4WwGR0)**. Recorre el README, la interfaz, la demo por API con el modelo real, los casos de borde y las fallas documentadas.

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/gate3_ejecucion.md`](docs/gate3_ejecucion.md) | Guía de ejecución paso a paso y resultados medidos |
| [`docs/matriz_pruebas.md`](docs/matriz_pruebas.md) | Criterios de aceptación, camino feliz, casos de borde y fallas corregidas |
| [`docs/limitaciones_y_riesgos.md`](docs/limitaciones_y_riesgos.md) | Limitaciones y matriz de riesgos |
| [`docs/decisiones.md`](docs/decisiones.md) | Decisiones de arquitectura (D-01 a D-10) |
| [`docs/arquitectura.md`](docs/arquitectura.md) | Diagramas de contexto, contenedores, componentes, secuencia, datos y despliegue |
| [`corpus/fuentes.md`](corpus/fuentes.md) | Diccionario de datos de las 6 fuentes |
| [`corpus/metodo.md`](corpus/metodo.md) | Cálculo del indicador |

## Cómo funciona

```
API DTPM ──(colector, 1 foto por minuto)──► data/raw/ ──┐
DTPM_DIR (catálogo, frecuencias, paradas, Anexo 3) ─────┼──► parsers ──► normalización y filtros ──► data/puntualidad.db
data/muestra/ (1 hora real versionada) ─────────────────┤                                          data/indice.json ◄── corpus/
tests/fixtures/ (datos sintéticos) ─────────────────────┘
```

Cada pregunta pasa por 5 capas, un módulo por capa en `src/servicio/`:
1. **Filtro de entrada** (`filtro.py`): rechaza inyecciones con "No puedo atender esa solicitud.".
2. **Interpretador** (`interpretador.py`, `modelo_real.py`): extrae servicio, sentido, franja y métrica, validados con Pydantic.
3. **Recuperación** (`recuperacion.py`): palabras clave sobre `corpus/`.
4. **Agente** (`agente.py`): llama a las herramientas de `src/analisis/` y redacta con sus datos.
5. **Comprobación de salida** (`comprobacion.py`): una cifra ausente de los datos cambia la respuesta a "No encuentro esa informacion".

## Puesta en marcha

```bash
python3.14 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt   # dependencias y src/ como paquete editable
cp .env.example .env                  # completar las claves
```

## Construir la base

`reconstruir` regenera la base SQLite y el índice desde cero; dos corridas dejan el mismo resultado.

```bash
python -m ingesta.reconstruir --fuente muestra    # 1 hora real versionada, sin credenciales
python -m ingesta.reconstruir --fuente dtpm       # DTPM_DIR + fotos de data/raw/ (o RAW_DIR)
python -m ingesta.reconstruir --fuente fixtures   # datos sintéticos de las pruebas
```

- Imprime conteos por tabla, lecturas descartadas por motivo y la huella del índice.
- `python scripts/generar_fixtures.py` regenera los datos sintéticos con semilla fija.

## Recolectar fotos reales

```bash
python -m ingesta.colector --minutos 60 --destino ~/dtpm_raw
```

- Una foto de posiciones y una de alertas por minuto, con las patentes en hash antes de escribir a disco.
- Reintenta con espera de 15, 30 y 60 s ante 429, 5xx, cortes de red y estados -1 y -104.
- Se detiene ante 401, 403 y estados -101 y -103.
- El log registra rutas, códigos y conteos.
- Volumen: unos 410 MB por hora.
- `probar_dtpm.ipynb` (local, fuera de git) explora la API a mano con autenticación Basic y 60 s entre consultas.

## API

```bash
uvicorn servicio.main:app --port 8000     # documentación interactiva en http://localhost:8000/docs
```

| Ruta | Qué hace |
|---|---|
| `GET /salud` | Estado de la base, modelo en uso y huella del prompt |
| `POST /consultas` | Pregunta en texto libre → `{respuesta, fuentes, trace_id}` |
| `GET /servicios/{codigo}/cumplimiento?franja=PTA1` | Cumplimiento por sentido |
| `GET /servicios/{codigo}/alertas` | Alertas de la última foto, agrupadas por tipo |
| `GET /servicios` | Día de los datos, franjas con minutos de datos y servicios con más buses (interfaz) |
| `GET /servicios/{codigo}/linea?franja=PTA1` | Horas de paso por el punto de control e intervalos frente al programado (interfaz) |

```bash
curl -s -X POST localhost:8000/consultas -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Cuál es el cumplimiento del 506 de ida en la punta tarde?"}'
```

- **Errores:** forma `{"codigo", "mensaje"}`. 404 idéntico para cualquier servicio inexistente; 503 `fuente_no_disponible` sin base; 503 `modelo_no_disponible` si el modelo real falla.
- **Modelo:** con `MODELO=real`, DeepSeek (`deepseek/deepseek-v4.1-flash`) vía OpenRouter. Con `MODELO=simulado`, un interpretador determinista y local. El prompt está en `prompts/interpretador.md` y se versiona por su huella `sha256[:12]`.
- **Logs:** una línea JSON por capa con el mismo `trace_id`, también en la cabecera `X-Trace-Id`. Campos: latencia, largos, conteos, códigos de servicio, tokens y costo en USD. Las preguntas y las patentes quedan fuera del log.

### Por qué DeepSeek

El modelo se eligió en el Gate 1 del programa: la misma pregunta enviada a tres candidatos, una ejecución por modelo. Precios de OpenRouter y de MiniMax consultados el 2026-10-21.

| Criterio | Gemini 3.6 Flash | DeepSeek 4.1 Flash | MiniMax 3.1 Flash |
|---|---|---|---|
| Precio (USD por millón de tokens, entrada / salida) | 0,75 / 3,75 | 0,0342 / 0,1368 | 0,15 / 0,60 |
| Costo de la llamada medida | US$0,003786 | US$0,000251 | US$0,000389 |
| Latencia medida | 7,21 s | 18,26 s | 12,26 s |
| Contexto | 1.048.576 tokens | 1.048.576 tokens | 1.000.000 tokens |

- **Criterio que decide: el costo.** DeepSeek costó unas 15 veces menos que Gemini y 1,5 veces menos que MiniMax por llamada.
- **Costo de la elección: la latencia.** Fue el más lento de los tres en esa prueba.
- **Rol en este proyecto:** el modelo solo interpreta la pregunta (servicio, sentido, franja y métrica) y entrega un JSON que valida Pydantic; las cifras salen de la base. Sobre la base real: 10 de 10 interpretaciones correctas, US$0,0004 por las 10 preguntas y de 0,8 a 4,3 s por pregunta (`docs/gate3_ejecucion.md`).
- **Alternativa:** MiniMax, si la latencia llega a pesar más que el costo.

### Por qué OpenRouter

OpenRouter es el intermediario entre la API y DeepSeek: un solo endpoint (`https://openrouter.ai/api/v1/chat/completions`) para los modelos de su catálogo.

| Aspecto | Cómo queda en este proyecto |
|---|---|
| Cambio de modelo | Una constante: `MODELO` en `src/servicio/modelo_real.py`. Gemini y DeepSeek se cotizaron en OpenRouter en el Gate 1 |
| Cliente | `urllib` de la librería estándar, formato de chat compatible con OpenAI; `requirements.txt` queda sin SDK de proveedor |
| Claves | Una sola variable, `OPENROUTER_API_KEY`, en `.env` |
| Costo por consulta | La respuesta trae `usage.prompt_tokens` y `usage.completion_tokens`; el log de la capa `modelo` registra tokens y costo en USD |
| Pruebas | `OPENROUTER_URL` redirige el cliente: `tests/test_modelo_real.py` lo apunta a un servidor local y `tests/conftest.py` lo apunta a un puerto cerrado en toda la suite |

- **Costo de la elección:** un tercero más en el camino. Si OpenRouter falla o rechaza la clave, la API responde 503 `modelo_no_disponible`; el simulado corre solo con `MODELO=simulado` (R-06, `test_falla_de_openrouter_da_503_sin_caer_al_simulado`).
- **Qué sale hacia OpenRouter:** el prompt versionado y el texto de la pregunta; solo el interpretador (capa 2) llama al modelo. Las patentes y las cifras de la base quedan en la API.

### Por qué palabras clave y no embeddings

La recuperación usa un índice invertido de palabras clave (`data/indice.json`), sin embeddings ni vector store (D-06).

| Criterio | Palabras clave (elegida) | Embeddings con vector store |
|---|---|---|
| Recall@3 | 0,933 en 15 preguntas etiquetadas de este corpus | 0,95 en la práctica RAG del programa, con otro corpus |
| Tiempo por pregunta | Búsqueda local, sin red | 1,0 a 1,1 s de embedding y búsqueda (práctica RAG, `gemini-embedding-001` y Chroma) |
| Claves y servicios | Ninguno: se reconstruye sin red (D-10) | `GEMINI_API_KEY` y Chroma |
| Sinónimos | Sin reconocer: "mapa" no recupera la sección de posiciones (LIM-14) | Acercan palabras por significado; sin medición en este corpus |

- El corpus son 11 secciones propias con vocabulario fijo.
- Las cifras salen de la base SQLite; la recuperación solo aporta la definición y la cita `archivo#seccion`.
- `scripts/evaluar_recuperacion.py` falla si recall@3 baja de 0,9: ese es el aviso para pasar a embeddings.

## Docker (API + interfaz)

```bash
docker compose up -d --build --wait     # API en :8000, interfaz web en :8080
python scripts/verificar_stack.py       # STK-1..7: arranque, salud, interfaz→API, 23 casos y baja limpia
docker compose down
```

- Monta `./data`: usa `data/puntualidad.db` si existe; si no, la construye al arrancar desde `data/muestra/`.
- `MODELO=real` por omisión, con `OPENROUTER_API_KEY` del `.env`. Al contenedor entran `MODELO`, `FUENTE` y `OPENROUTER_API_KEY`.
- Corre con un usuario sin privilegios (uid 10001), con healthcheck sobre `/salud`. La interfaz arranca cuando la API está sana.
- Los puertos 8000 y 8080 deben estar libres: `docker ps` muestra qué contenedor los ocupa.
- La interfaz muestra, por servicio y franja, la línea de tiempo de pasadas reales frente al programa, y un chat con el asistente.

## Pruebas y verificadores

```bash
python -m pytest -q                       # pruebas en ~1 s, con datos sintéticos y el modelo simulado
python scripts/verificar_ficha.py         # formato de la ficha y de la revisión de alcance
python scripts/evaluar_recuperacion.py    # precision@k y recall@k sobre 15 preguntas; falla si recall@3 < 0,9
python scripts/buscar_secretos.py         # claves en git y patentes en hash en la muestra
python scripts/verificar_readme.py        # este README contra el proyecto
python scripts/probar_en_frio.py          # clon limpio: instala, prueba, arma la base y consulta
python scripts/generar_api_md.py          # docs/api.md con ejemplos ejecutados; --comprobar falla si quedó viejo
python scripts/verificar_transferencia.py # docs/transferencia.md: cada observación resuelta o declarada
python scripts/generar_diagramas.py       # PNG de docs/arquitectura/ (Graphviz)
bash scripts/demo.sh                      # demo paso a paso para el video
```

Demo en vivo y Gate 3:

```bash
python scripts/ensayo_demo.py --respaldo  # 7 pasos cronometrados en :8100 y :8101; escribe docs/demo_respaldo.md
python scripts/ensayo_demo.py --comprobar # falla si el respaldo quedó viejo
python scripts/registrar_ejecucion.py     # con el stack arriba y el código en git: docs/registro_ejecucion.md
python scripts/verificar_registro.py      # el registro corresponde al último commit del código
python scripts/verificar_gate3.py --con-docker --escribir   # puntaje por criterio en docs/gate3.md
```

- Los verificadores imprimen `PASA` o `FALLA` por comprobación y terminan con `N de M comprobaciones cumplidas`.
- `verificar_gate3.py` ejecuta los demás y los agrupa con la rúbrica de `scripts/rubrica_gate3.py`: código 0 aprueba, 1 no aprueba y 2 es provisional (falta Docker o el guion de la defensa, que vive fuera del repo en `DEFENSA_DIR`).

## Variables de entorno

Se copian de `.env.example` a `.env`; `.env` está en `.gitignore`.

| Variable | Uso | Valor por omisión |
|---|---|---|
| `MODELO` | `real` o `simulado` | `real` en `.env.example` y compose; `simulado` en el código y en `pytest` |
| `FUENTE` | `dtpm`, `muestra` o `fixtures` | `dtpm` en `.env.example`; `muestra` en Docker |
| `OPENROUTER_API_KEY` | Modelo real | — |
| `DTSM_USER`, `DTSM_PASSWORD` | Credenciales de la API del DTPM (cabecera `Authorization`) | — |
| `DTPM_DIR` | Carpeta con el catálogo, las frecuencias, las paradas y el Anexo 3 | — |
| `RAW_DIR` | Carpeta de fotos para `reconstruir --fuente dtpm` | `data/raw` |
| `VIGENCIA_MIN` | Minutos de vigencia de una lectura GPS (D-01) | `5` |
| `DEFENSA_DIR` | Carpeta del guion de la defensa, fuera del repo (`verificar_gate3.py`) | `../Vault/Notas/gate3-defensa` |

## Estructura

```
src/
  ingesta/        colector, parsers, normalización de códigos, UTM, carga a SQLite, índice y reconstrucción
  analisis/       pasos por punto de control, intervalos, cumplimiento y herramientas del agente
  servicio/       API FastAPI: main, errores, datos y las 5 capas de una consulta
  interfaz/       interfaz web (RF-08) y su Dockerfile
tests/            pruebas, casos.py (30 casos de la API) y fixtures/ (datos sintéticos)
scripts/          verificadores (verificar_*, buscar_secretos, probar_en_frio), ensayo_demo, rúbrica, generar_*, demo.sh
docs/             ficha, revisión de alcance, arquitectura, decisiones y documentos de entrega
corpus/           fuentes y método que la recuperación cita (archivo#sección)
prompts/          prompt versionado del interpretador
data/             muestra/ versionada; raw/, la base y el índice son locales
Dockerfile, compose.yaml, pyproject.toml, requirements.txt, requirements-dev.txt, .env.example
```

## Datos

| Qué | Dónde | En git |
|---|---|---|
| Datos sintéticos: 60 fotos, catálogo, frecuencias y paradas, con casos sucios y patentes ficticias `TEST..` | `tests/fixtures/` | Sí |
| Muestra real autorizada: catálogo, frecuencias y paradas en CSV, y una hora de fotos (`.json.gz`, patentes con hash) | `data/muestra/` | Sí |
| Catálogo y programa de operación del DTPM | `DTPM_DIR` | No |
| Fotos del colector, con patentes en hash | `data/raw/` o `RAW_DIR` | No |
| Base y índice | `data/puntualidad.db`, `data/indice.json` | No |
| Credenciales | `.env` | No |

Las patentes se almacenan como `sha256(patente)[:10]` desde la ingesta (D-05).
