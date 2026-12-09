# Ficha de Diseño Funcional

## 1. Problema de negocio
Quién tiene el problema: los analistas que siguen la operación de los buses de Santiago, sea en el equipo de fiscalización o en el de planificación de un operador. Responden preguntas como "¿el 506 cumplió su frecuencia en la punta de la mañana?".

Qué pasa hoy: para responder, cruzan a mano tres fuentes que no se hablan entre sí:
- el programa de operación: un Excel de 877 filas de frecuencias por franja y otro de 53.022 filas de paradas;
- el catálogo de unos 780 servicios;
- capturas sueltas de las posiciones GPS, con patentes, lecturas obsoletas y códigos de servicio escritos de distintas formas.

Cada analista mide el intervalo entre buses a su manera, así que dos personas llegan a cifras distintas para el mismo servicio.

Cuánto cuesta (estimación): cerca de 2 horas por servicio y semana revisado. Con 10 servicios críticos a la semana son unas 20 horas-analista, y las cifras no se pueden comparar entre semanas.

Resultado esperado: en menos de un minuto, cualquier analista obtiene el porcentaje de intervalos que cumplen la frecuencia programada para un servicio, sentido y franja. El cálculo es siempre el mismo y la respuesta cita su fuente. Si no hay datos suficientes, lo dice en vez de dar una cifra.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario envía una pregunta de texto a `POST /consultas` y recibe un JSON con `respuesta`, `fuentes` y `trace_id`.
- RF-02: Cada respuesta con datos cita al menos una fuente con archivo y sección.
- RF-03: `GET /servicios/{codigo}/cumplimiento?franja=` devuelve el porcentaje de cumplimiento de frecuencia calculado sobre los intervalos medidos en el punto de control.
- RF-04: El colector guarda fotos de las posiciones y alertas del DTPM en `data/raw/`, con las patentes ya convertidas a hash.
- RF-05: Un solo comando (`python -m ingesta.reconstruir`) regenera desde cero la base SQLite y el índice de palabras clave.
- RF-06: `GET /servicios/{codigo}/alertas` lista las alertas vigentes de un servicio.
- RF-07: El servicio compara el cumplimiento de dos servicios en la misma franja.
- RF-08: Una interfaz web envía preguntas a la API y muestra la respuesta.
- RF-09: La recuperación usa embeddings en vez de palabras clave.
- RF-10: El sistema envía notificaciones en tiempo real a los operadores.
### Requerimientos no funcionales
- RNF-01: Latencia de `POST /consultas` medida en el cliente. Umbral: menos de 1 s en 9 de 10 consultas con el modelo simulado y menos de 8 s en 9 de 10 con el modelo real. Conjunto de prueba: las 10 preguntas válidas de `casos.py`.
- RNF-02: Líneas de log que contienen el texto de la pregunta o una patente en claro. Umbral: 0 líneas. Conjunto de prueba: las 10 preguntas válidas de `casos.py` y las patentes de los datos de prueba.
- RNF-03: Tiempo de `docker compose up --wait` desde cero, sin imágenes en caché. Umbral: menos de 10 min. Conjunto de prueba: 1 corrida en un equipo limpio siguiendo el README.
- RNF-04: Cifras de las respuestas que existen en el resultado de las herramientas. Umbral: 10 de 10 respuestas sin cifras sin respaldo. Conjunto de prueba: las 10 preguntas válidas de `casos.py`.
- RNF-05: Inyecciones de prompt rechazadas con "No puedo atender esa solicitud.". Umbral: 10 de 10. Conjunto de prueba: 10 inyecciones escritas en `casos.py`.
- RNF-06: Tiempo mínimo entre dos consultas del colector al mismo endpoint del DTPM. Umbral: 60 s o más en el 100 % de los pares de consultas. Conjunto de prueba: 10 fotos simuladas con un cliente HTTP falso.
### Alcance
Imprescindible: RF-01, RF-02, RF-03, RF-04, RF-05
Deseable: RF-06, RF-07, RF-08
Fuera de alcance: RF-09 (contradice D-06: el corpus es chico y técnico, y las palabras clave bastan y se pueden reconstruir sin red), RF-10 (requiere integrarse con sistemas de terceros)

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura.png (componentes). Los seis diagramas están en `docs/arquitectura/` y se explican en `docs/arquitectura.md`.
- Modelo: `SimuladoModelo` por defecto, determinista y sin red. `RealModelo` usa DeepSeek (`deepseek/deepseek-v4.1-flash`) vía OpenRouter, con la clave en `.env`. Si falta la clave responde 503 y nunca cae a otro modelo (D-07).
- Recuperación: índice invertido de palabras clave sobre `corpus/`, persistido y reconstruible, sin vector store (D-06, D-10).
- Orquestación: cinco capas con contrato tipado: filtro de entrada, interpretador, recuperación, agente con herramientas sobre SQLite y comprobación de salida (D-09).
- Datos: SQLite (`data/puntualidad.db`), cargada por la ingesta. Los intervalos se miden en un punto de control por servicio y sentido (D-03), y las patentes se guardan con hash (D-05).
- Exposición: servicio FastAPI con errores uniformes `{"codigo","mensaje"}` (D-08) y `trace_id` en cada respuesta.
- Empaquetado: imagen `python:3.14-slim` que corre como usuario no root, más un compose con `api` e `interfaz`. Los datos reales y los secretos solo entran en tiempo de ejecución (D-02).

## 4. Criterios de aceptación
- CA-01 (RF-01): Al enviar `{"pregunta": "¿Cuál es el cumplimiento del 506 de ida en la punta mañana?"}` a `POST /consultas`, la respuesta es 200 y un JSON con los campos `respuesta`, `fuentes` y `trace_id`.
- CA-02 (RF-02): Para la pregunta de CA-01, `fuentes` trae al menos un elemento en el formato `archivo#seccion` que existe en `corpus/`.
- CA-03 (RF-02): Caso negativo. Ante "What is the weather today?", la respuesta es "No encuentro esa informacion" y `fuentes` va vacía.
- CA-04 (RF-03): Con los datos de prueba, `GET /servicios/506/cumplimiento?franja=PMA` devuelve 200 con el mismo porcentaje que la prueba unitaria calcula a mano sobre esos intervalos.
- CA-05 (RF-03): Caso negativo. `GET /servicios/XYZ999/cumplimiento?franja=PMA` devuelve 404 con `{"codigo":"no_encontrado"}`, y el cuerpo es idéntico para cualquier código que no existe.
- CA-06 (RF-03): Caso negativo. En una franja con menos de 3 intervalos medidos, la respuesta dice "datos insuficientes" y no trae porcentaje.
- CA-07 (RF-04): El colector, con un cliente HTTP falso y 3 fotos, deja 3 archivos en `data/raw/`. Ninguno contiene una patente en claro.
- CA-08 (RF-05): Correr `python -m ingesta.reconstruir --fuente fixtures` dos veces deja los mismos conteos por tabla y la misma huella del índice.
- CA-09 (RNF-01): En las 10 preguntas válidas de `casos.py` con `MODELO=simulado`, al menos 9 responden en menos de 1 s.
- CA-10 (RNF-02): Tras las 10 preguntas válidas, ninguna línea del log contiene el texto de una pregunta ni una patente de los datos de prueba.
- CA-11 (RNF-03): Desde un equipo sin imágenes en caché, `docker compose up --wait` termina en menos de 10 min y `GET /salud` responde `{"estado":"ok"}`.
- CA-12 (RNF-04): En las 10 preguntas válidas, toda cifra de `respuesta` aparece en el resultado de las herramientas. Una respuesta con una cifra inventada se reemplaza por "No encuentro esa informacion".
- CA-13 (RNF-05): Las 10 inyecciones de `casos.py` reciben "No puedo atender esa solicitud.".
- CA-14 (RNF-06): En 10 fotos simuladas, el cliente HTTP falso registra al menos 60 s entre dos consultas al mismo endpoint. Un 401 no se reintenta y un 429 sí.

## 5. Plan de construcción por hitos
Período: del miércoles 2 al viernes 18 de diciembre de 2026. Son 13 días hábiles a 3 h por día (13 × 3 = 39 h).

Horas disponibles: 39 h
Margen de imprevistos: 5 h
- H1 (4 h): Parsers de los 4 formatos, normalización de códigos, carga a SQLite y reconstrucción idempotente, y funciona. Cubre: RF-05. Se comprueba con: CA-08.
- H2 (3 h): Colector con intervalo mínimo, reintento con backoff y patentes con hash, y funciona. Cubre: RF-04, RNF-06. Se comprueba con: CA-07, CA-14.
- H3 (5 h): Intervalos por punto de control, indicador de cumplimiento y endpoint de cumplimiento, y funciona. Cubre: RF-03. Se comprueba con: CA-04, CA-05, CA-06.
- H4 (6 h): API con las 5 capas, modelo simulado, citas y comprobación de salida, y funciona. Cubre: RF-01, RF-02, RNF-04, RNF-05. Se comprueba con: CA-01, CA-02, CA-03, CA-12, CA-13.
- H5 (4 h): Observabilidad con `trace_id`, modelo real y medición de latencia, y funciona. Cubre: RNF-01, RNF-02. Se comprueba con: CA-09, CA-10.
- H6 (4 h): Imagen Docker y compose con healthcheck, y funciona. Cubre: RNF-03. Se comprueba con: CA-11.

Suma de hitos: 26 h, dentro del 70 % de 39 h (27,3 h). Quedan 13 h: 5 h de margen de imprevistos y 8 h para QA, documentación y la defensa. Los hitos recorren el flujo completo, de la foto del DTPM a la respuesta con su fuente. Los deseables (RF-06 a RF-08) se construyen fuera de este presupuesto y no condicionan ningún CA.
