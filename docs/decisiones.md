# Decisiones (ADR)

Cada decisión lleva su contexto, al menos dos alternativas, la decisión, sus consecuencias y costo, y el diagrama donde se ve. Estado: propuestas en la Fase 0 (2026-12-09). Los valores marcados con ❓ se confirman con los datos reales.

## D-01 Vigencia de las posiciones
- **Contexto:** la API de posiciones mezcla lecturas recientes con otras de hace años (buses sin transmitir), y cada bus trae entre 1 y 4 lecturas. La hora del GPS viene en UTC y `fecha_consulta`, en hora de Santiago (documentación DyS del web service).
- **Alternativas:**
  1. Usar todas las lecturas.
  2. Descartar las lecturas con `fecha_gps` más de N minutos anterior a `fecha_consulta`.
  3. Usar solo la lectura más reciente de cada bus.
- **Decisión:** la alternativa 2, con N = 5 min por omisión, configurable. Las 4 lecturas se conservan, porque dan más resolución para detectar el paso por el punto de control (D-03).
  - En los conteos se separan las lecturas de más de 7 días (`obsoletas`: GPS que no transmite) de las de más de N min (`atrasadas`). Las dos se descartan, pero así se distingue un GPS muerto de un retraso de transmisión. Cada lectura se clasifica una sola vez, en la primera foto donde aparece: el bus repite sus últimas lecturas en las fotos siguientes, y sin esto se contaban como atrasadas lecturas que ya habían entrado como válidas.
- **Consecuencias y costo:**
  - El colector cuenta las lecturas obsoletas por foto, así que la pérdida se ve.
  - Antes de comparar, la hora del GPS se pasa de UTC a hora de Santiago con `zoneinfo`. Sin esa conversión, todas las lecturas quedan 3 h "atrasadas". Así se detectó en la primera foto real.
  - Primera foto real (2026-12-09 15:13): 55.816 lecturas. Quedan 16.022 vigentes de servicios del catálogo (4.291 buses, 306 servicios). Se descartan 28.291 obsoletas, 7.255 atrasadas, 4.248 fuera de catálogo y 152 sin fecha.
  - ❓ N se ajusta con los conteos de la corrida de 60 min (Fase 2): si descarta demasiado, se sube.
  - La velocidad 0 no se descarta, porque un bus detenido en el paradero es válido.
- **Diagrama:** 05 Flujo de datos.

## D-02 Datos reales en tiempo de ejecución y sintéticos para las pruebas
- **Contexto:** los datos del DTPM traen patentes y necesitan credenciales. Las pruebas, Docker y la demo tienen que correr sin red ni claves.
- **Alternativas:**
  1. Commitear una muestra real anonimizada.
  2. Generar datos sintéticos con una semilla fija que imiten exactamente los formatos reales, y usar los reales solo en tiempo de ejecución.
  3. Mockear las funciones, sin datos.
- **Decisión:** la alternativa 2. `FUENTE=fixtures` es el valor por omisión. Con `FUENTE=dtpm` se usan `data/raw/` y `DTPM_DIR`, montados como volumen.
- **Revisión (2026-12-11):** se autorizó usar datos reales, y se suma la alternativa 1 para que la demo muestre datos reales a quien clone el repo. `data/muestra/` es un recorte real versionado que arma `scripts/generar_muestra.py`:
  - el catálogo;
  - las frecuencias y las paradas de la variante base, ya limpias y en CSV (el DTPM las publica en Excel de 15 y 80 MB);
  - una hora de fotos con solo los buses comerciales que transmitieron en el último día, comprimidas con gzip.
  
  Las patentes siguen con hash (D-05). Se usa con `FUENTE=muestra`. Las pruebas siguen con los datos sintéticos, porque son los únicos que cubren todos los casos sucios.
- **Revisión (2026-12-14):** todo lo que se muestra es real.
  - La app, Docker, la demo y el video usan datos del DTPM: `FUENTE=dtpm` en `.env.example`, o `FUENTE=muestra` para quien clona sin credenciales.
  - Las pruebas automáticas siguen con los datos sintéticos, porque necesitan valores esperados fijos, sin red ni costo.
- **Consecuencias y costo:**
  - Al repo solo entra la muestra real, que pesa unos 15 a 25 MB y nunca trae patentes en claro. `data/raw/` y las bases siguen fuera de git.
  - Hay que mantener los datos de prueba alineados con el formato real, incluidos los casos sucios.
  - Los archivos de `DTPM_DIR` se descargaron del sitio del DTPM.
- **Diagrama:** 01 Contexto, 02 Contenedores y 06 Despliegue.

## D-03 Intervalos por paso en un punto de control
- **Contexto:** la API entrega fotos instantáneas, no pasadas por paradero. Para medir el intervalo entre buses hay que fijar un lugar común.
- **Alternativas:**
  1. Medir el intervalo entre fotos consecutivas del mismo servicio, sin lugar fijo.
  2. Medir en un punto de control por servicio y sentido: una parada del consolidado de paradas, con un radio configurable.
  3. Proyectar cada lectura sobre el trazado y comparar distancias recorridas.
- **Decisión:** la alternativa 2.
  - El punto de control es la parada de `Orden Circ.` central de la variante base (lejos de los terminales, donde los buses esperan).
  - Su coordenada sale de `x` e `y` (UTM 19S). Las lecturas GPS se pasan de lat/lon a UTM (`src/ingesta/geo.py`, sin dependencias), así las distancias quedan en metros.
  - Un bus pasa cuando alguna de sus lecturas vigentes cae dentro del radio (150 m por omisión). El instante de paso es la lectura más cercana a la parada.
  - El intervalo es la diferencia entre pasos consecutivos de distintos buses.
- **Consecuencias y costo:**
  - El instante tiene un error del orden del espaciado entre lecturas. En la foto real, ese espaciado es de 30 s o de 300 s según el bus.
  - Si un bus no transmite cerca de la parada, se pierde su paso (LIM: huecos del GPS).
  - La alternativa 3 sería más precisa, pero exige procesar el trazado del Anexo 2, que no trae coordenadas.
- **Diagrama:** 05 Flujo de datos.

## D-04 Definición del indicador y la tolerancia
- **Contexto:** la frecuencia programada viene en buses por hora, por servicio, tipo de día y franja (hoja `Frec(14Nov al 31Dic)` de `20-Consolidado-Parametros`).
- **Alternativas:**
  1. Promedio de los intervalos comparado con el programado.
  2. Porcentaje de intervalos dentro del intervalo programado ± tolerancia.
  3. Solo la cota superior (intervalo ≤ programado × 1,2), que mide la espera y no el amontonamiento.
- **Decisión:** la alternativa 2, aislada en una sola función.
  - Intervalo programado = 60 / buses por hora, en minutos. Tolerancia = 20 % por omisión.
  - Un intervalo cumple si |intervalo − programado| ≤ 0,2 × programado.
  - Con menos de 3 intervalos en la franja, la respuesta es "datos insuficientes", sin porcentaje.
- **Consecuencias y costo:**
  - El promedio escondería el amontonamiento (dos buses juntos y luego un hueco); el porcentaje lo castiga.
  - No es la puntualidad oficial del DTPM (LIM).
- **Revisión (2026-12-12): el programado sale del Anexo 3, por media hora.**
  - La hoja `Frec` nombra las franjas pero no trae sus horas. El instructivo del DTPM (Rex 2408/2022) dice que cada período es una agrupación de medias horas que puede variar por servicio.
  - El Anexo 3 del PO de cada unidad (U2 a U19) trae las salidas programadas por servicio, sentido, tipo de día y media hora. Cubre los 435 servicios del catálogo y viene en dos versiones de formato.
  - Cada intervalo se compara con 30 / salidas de la media hora en que el bus salió del terminal. Esa media hora es el paso por el punto de control menos el tiempo de viaje hasta la parada central (mitad de la distancia base dividida por la velocidad programada de esa media hora).
  - `programado_min` en la respuesta es el promedio de los programados de los intervalos evaluados. Los intervalos de medias horas sin salidas programadas no se evalúan.
  - El tipo de día sale de la fecha. Los feriados cuentan como laborales (LIM).
  - `?franja=` usa las franjas oficiales. Los Anexo 3 en formato antiguo (U2 a U5) traen en `N° Periodo` el nombre de la franja de cada media hora, y en los 290 servicio-sentido que lo traen los límites son idénticos (por ejemplo, PMA de 06:30 a 07:59). La tabla está en `analisis/herramientas.py` (`FRANJAS`) y en `corpus/metodo.md`.
  - Las respuestas se refieren al último día con lecturas cargadas, no a "hoy".
- **Diagrama:** 03 Componentes (herramienta `consultar_cumplimiento`).

## D-05 Patentes con hash
- **Contexto:** la patente identifica un vehículo y, a través de él, puede identificar al conductor. Solo se necesita para distinguir buses.
- **Alternativas:**
  1. Guardarla en claro y filtrarla al mostrar.
  2. Guardar `sha256(patente)[:10]` desde la ingesta.
  3. Descartarla del todo.
- **Decisión:** la alternativa 2, aplicada en el colector antes de escribir en disco.
- **Consecuencias y costo:**
  - La patente en claro nunca llega a `data/raw/`, a SQLite, a los logs ni a las respuestas.
  - Un hash sin sal puede revertirse por fuerza bruta sobre el espacio de patentes chilenas. Es un riesgo residual aceptado para un proyecto académico (matriz de riesgos).
  - Sin la patente (alternativa 3) no se podrían separar dos buses en la misma foto.
- **Diagrama:** 05 Flujo de datos y 06 Despliegue.

## D-06 Recuperación por palabras clave en vez de embeddings
- **Contexto:** el corpus son pocas notas técnicas propias (campos, alertas, indicador, método, unidades y limitaciones), con vocabulario fijo.
- **Alternativas:**
  1. Embeddings con un vector store.
  2. Un índice invertido de palabras clave, persistido.
- **Decisión:** la alternativa 2.
- **Consecuencias y costo:**
  - Se reconstruye sin red ni claves (D-10) y cada fuente se cita como `archivo#seccion`.
  - No reconoce sinónimos (LIM-14). En el Gate 2, la recuperación logró precision@3 0,333 y recall@3 0,95.
  - Medición propia (14-12, `scripts/evaluar_recuperacion.py`, 15 preguntas etiquetadas): precision@1 0,867, recall@1 0,8, precision@3 0,533 y recall@3 0,867. Fallan las preguntas con sinónimos ("mapa" por posiciones, "código TS" por catálogo). Una prueba de regresión exige que precision@1 y recall@3 no bajen de 0,85.
  - Tras pasar el corpus a viñetas y tablas y sumar el Anexo 3 (15-12): precision@1 0,867, recall@1 0,8, precision@3 0,511 y recall@3 0,933.
  - Para no responder fuera del dominio, una sección necesita al menos 2 palabras en común con la pregunta, y una palabra del título cuenta doble. Así, "¿Qué tiempo hace hoy?" no recupera nada y "¿Qué alertas existen?" sí.
  - Costo medido de la alternativa 1 en la práctica RAG del programa (`gemini-embedding-001` y Chroma, 5 preguntas registradas): 1,0 a 1,1 s de embedding y búsqueda por pregunta, una segunda clave (`GEMINI_API_KEY`) y un índice que se rehace al cambiar de modelo.
  - El índice tiene 11 secciones y las cifras de cada respuesta salen de la base SQLite, no del corpus: la recuperación solo aporta la definición y la cita.
  - Se reconsidera si recall@3 baja de 0,9 (`scripts/evaluar_recuperacion.py` falla en REC-1) o si el corpus pasa a texto libre de terceros.
  - RF-09 queda fuera de alcance.
- **Diagrama:** 03 Componentes.

## D-07 Modelo simulado por defecto y DeepSeek como modelo real, sin caer a otro
- **Contexto:** las pruebas y la demo tienen que ser deterministas y gratuitas, y el modelo real cuesta dinero y depende de la red.
- **Alternativas:**
  1. Solo el modelo real.
  2. El simulado por omisión y el real con `MODELO=real`, con caída automática al simulado si el real falla.
  3. El simulado por omisión y el real con `MODELO=real`, sin caída: falta la clave → 503 `modelo_no_disponible`.
- **Decisión:** la alternativa 3.
  - El real es `deepseek/deepseek-v4.1-flash` vía OpenRouter (US$0,0342 por millón de tokens de entrada y US$0,1368 de salida).
  - Los dos implementan la misma interfaz.
- **Revisión (2026-12-14):** la app, Docker y la demo usan `MODELO=real` (`.env.example` y compose).
  - El código y las pruebas mantienen el simulado por omisión: así `pytest` nunca llama a OpenRouter (`tests/conftest.py` lo impide).
  - Primera corrida real sobre la base real (2026-12-14), con 10 preguntas y 2 inyecciones:
    - 10 de 10 interpretaciones correctas;
    - US$0,0004 en total;
    - entre 0,8 y 4,3 s por consulta;
    - las inyecciones no llegaron al modelo.
- **Consecuencias y costo:**
  - Una caída silenciosa haría creer que se midió el modelo real cuando no fue así. El 503 lo hace visible.
  - El Gate 2 midió ~US$0,0001 por consulta con un modelo de precio parecido, como referencia.
- **Diagrama:** 03 Componentes y 04 Secuencia.

## D-08 Formato de errores
- **Contexto:** el cliente, `casos.py` y la interfaz necesitan distinguir los errores sin leer texto libre.
- **Alternativas:**
  1. Los errores por omisión de FastAPI (`{"detail": ...}`).
  2. Una forma única `{"codigo","mensaje"}`, más `campos` en los 422.
- **Decisión:** la alternativa 2, con los handlers de `errores.py` (Bloque 36).
  - Los códigos son estables: `entrada_invalida`, `no_encontrado`, `metodo_no_permitido`, `modelo_no_disponible`, `fuente_no_disponible` y `error_interno`.
  - El mensaje nunca repite lo que envió el usuario.
  - El 404 de un servicio inexistente es idéntico para cualquier código.
- **Consecuencias y costo:**
  - Hay que sobrescribir los handlers de validación y de HTTP.
  - El 404 uniforme evita revelar qué códigos existen.
- **Diagrama:** 04 Secuencia.

## D-09 Contrato por capa
- **Contexto:** las cinco capas pueden fallar cada una por su lado, y el modelo real puede devolver cualquier cosa.
- **Alternativas:**
  1. Una sola función que hace todo.
  2. Un módulo por capa, con entradas y salidas tipadas (Pydantic) y probadas por separado.
- **Decisión:** la alternativa 2. El interpretador devuelve `{servicio, sentido, franja, metrica}` validado. Si no valida, la respuesta es "No encuentro esa informacion".
- **Consecuencias y costo:**
  - Hay más archivos, pero cada capa se prueba sin red.
  - Cambiar de modelo no toca las otras capas.
- **Diagrama:** 03 Componentes.

## D-10 SQLite y un índice reconstruible con un comando
- **Contexto:** el perfil Data / DevOps pide que el estado se pueda regenerar desde cero, y el volumen es chico: unas 780 rutas, 877 filas de frecuencia y 53.022 paradas.
- **Alternativas:**
  1. Postgres en un tercer contenedor.
  2. SQLite en un archivo más un índice persistido, con `python -m ingesta.reconstruir [--fuente fixtures|dtpm]`, idempotente.
- **Decisión:** la alternativa 2. La reconstrucción borra y recrea; correrla dos veces deja los mismos conteos y la misma huella del índice.
- **Consecuencias y costo:**
  - No hay que administrar un servidor ni un volumen de base.
  - No sirve para escrituras concurrentes: solo escribe la ingesta y la API solo lee.
- **Diagrama:** 02 Contenedores y 05 Flujo de datos.
