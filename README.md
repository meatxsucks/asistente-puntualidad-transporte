# Asistente de puntualidad del transporte (DTPM)

Mide si los buses de Santiago cumplen la **frecuencia programada** y responde preguntas sobre eso, citando la fuente.

Toma las posiciones GPS del DTPM, mide el intervalo entre buses cuando pasan por un **punto de control** (una parada del programa de operación) y calcula qué porcentaje de esos intervalos cae dentro de lo programado, con ±20 % de tolerancia. Si hay menos de 3 intervalos, responde "datos insuficientes" en vez de inventar una cifra.

Proyecto final (Gate 3) de la Especialización en IA Generativa (Accenture/Skillnest), perfil Data / DevOps junior. Período: del 2 al 18 de diciembre de 2026 (39 h).

> **Estado:** Fases 0 y 1 listas: diseño, ingesta, SQLite y reconstrucción. Fase 2 en curso: colector listo y probado contra la API real. El indicador, la API, Docker y la defensa vienen en las fases 3 a 7 (ver `docs/ficha_diseno_funcional.md`).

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

## Pruebas y verificadores

```bash
python -m pytest -q             # todo, en menos de 1 s y sin red
python verificar_ficha.py       # formato de la ficha y de la revisión de alcance
python scripts/generar_diagramas.py   # regenera los PNG de docs/arquitectura/ (Graphviz)
```

## Variables de entorno

Se copian de `.env.example` a `.env`, que nunca se commitea.

| Variable | Para qué | Por omisión |
|---|---|---|
| `FUENTE` | `fixtures` (sin red) o `dtpm` | `fixtures` |
| `MODELO` | `simulado` o `real` | `simulado` |
| `DTSM_USER`, `DTSM_PASSWORD` | Credenciales de la API del DTPM (autenticación HTTP, en la cabecera `Authorization`) | — |
| `DTPM_DIR` | Carpeta con el catálogo y el programa de operación | — |
| `OPENROUTER_API_KEY` | Modelo real (DeepSeek vía OpenRouter) | — |
| `GEMINI_API_KEY` | Reutilizada del proyecto anterior | — |
| `VIGENCIA_MIN` | Minutos de vigencia de una lectura GPS (D-01) | `5` |

## Estructura

```
ingesta/            colector, parsers, normalización de códigos, UTM, carga a SQLite, índice y reconstrucción
corpus/             notas que la recuperación cita (archivo#sección)
scripts/            generar_fixtures.py, generar_diagramas.py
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
