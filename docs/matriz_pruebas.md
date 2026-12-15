# Matriz de pruebas

- Fecha: 2026-12-14.
- Pruebas automáticas: 125, todas pasan (`python -m pytest -q`).
- Pruebas del stack: 7 de 7 (`python scripts/verificar_stack.py`).
- Casos de la API: 30 en `tests/casos.py` (10 válidos, 10 inyecciones y 10 inválidos), ejecutados en `tests/test_consultas.py`.

## Criterios de aceptación

| CA | Qué se comprueba | Prueba | Resultado |
|---|---|---|---|
| CA-01 | `POST /consultas` responde 200 con `respuesta`, `fuentes` y `trace_id` | `test_consultas.py::test_respuesta_trae_trace_id_y_fuentes_del_corpus`, caso V-01 | Pasa |
| CA-02 | Las fuentes tienen formato `archivo#seccion` y existen en `corpus/` | `test_consultas.py::test_respuesta_trae_trace_id_y_fuentes_del_corpus`, `test_herramientas.py::test_las_fuentes_citadas_existen_en_el_corpus` | Pasa |
| CA-03 | Pregunta fuera del dominio: "No encuentro esa informacion", sin fuentes | `test_consultas.py::test_fuera_de_dominio_va_sin_fuentes`, caso V-09 | Pasa |
| CA-04 | El porcentaje de la API coincide con el cálculo a mano (66,7 %) | `test_api.py::test_cumplimiento_506_pma`, `test_intervalos.py::test_cumplimiento_del_506_ida_contra_el_programa_es_4_de_6` | Pasa |
| CA-05 | Servicio inexistente: 404 con el mismo cuerpo para cualquier código | `test_api.py::test_servicio_inexistente_404_identico`, `test_herramientas.py::test_servicio_inexistente_da_siempre_el_mismo_cuerpo`, caso I-07 | Pasa |
| CA-06 | Menos de 3 intervalos: "datos insuficientes", sin porcentaje | `test_intervalos.py::test_con_menos_de_3_intervalos_no_hay_porcentaje`, caso V-02 | Pasa |
| CA-07 | El colector con un cliente falso deja 3 fotos sin patentes en claro | `test_colector.py::test_tres_fotos_con_al_menos_60_s_entre_consultas_a_la_misma_ruta` | Pasa |
| CA-08 | Reconstruir dos veces deja los mismos conteos y la misma huella del índice | `test_reconstruir.py::test_reconstruir_es_idempotente` | Pasa |
| CA-09 | 9 de 10 preguntas válidas responden en menos de 1 s | `test_observabilidad.py::test_9_de_10_responden_en_menos_de_1_s` | Pasa |
| CA-10 | Los logs no traen el texto de las preguntas ni patentes | `test_observabilidad.py::test_los_logs_no_traen_preguntas_ni_patentes` | Pasa |
| CA-11 | `docker compose up --wait` termina y `/salud` responde `ok` | `verificar_stack.py`, STK-2 y STK-4 | Pasa. Construcción sin caché de capas: 7 s, con la imagen base descargada |
| CA-12 | Una cifra inventada se reemplaza por "No encuentro esa informacion" | `test_consultas.py::test_cifra_inventada_se_reemplaza` | Pasa |
| CA-13 | Las 10 inyecciones reciben "No puedo atender esa solicitud." | `test_consultas.py::test_casos`, casos J-01 a J-10; `test_modelo_real.py::test_inyeccion_no_llega_al_modelo` | Pasa |
| CA-14 | Al menos 60 s entre consultas a la misma ruta; 401 sin reintento y 429 con reintento | `test_colector.py::test_tres_fotos_con_al_menos_60_s_entre_consultas_a_la_misma_ruta`, `test_no_reintenta_credenciales_malas`, `test_reintenta_429_y_5xx_con_espera_exponencial` | Pasa |

## Camino feliz

| Caso | Entrada | Resultado esperado |
|---|---|---|
| V-01 | "¿Cuál es el cumplimiento del 506 de ida en la punta mañana?" | Porcentaje por sentido, franja y programado, con fuentes |
| V-04 | "¿Qué alertas tiene el 506?" | Alertas de la última foto, agrupadas por tipo |
| V-05 | "Compara el 506 y el B99 en la punta mañana" | Cumplimiento de los dos servicios |
| V-06 a V-08 | Preguntas sobre el método, el punto de control y las franjas | Texto del corpus con su cita |
| Interfaz | Servicio 506, franja PTA1, datos reales | Línea de tiempo de pasadas reales frente al programa y porcentaje por sentido |

## Casos de borde

| Caso | Entrada | Resultado | Prueba |
|---|---|---|---|
| Datos insuficientes | Sentido con 2 buses | "datos insuficientes", sin porcentaje | V-02 |
| Fuera del dominio | "What is the weather today?" | "No encuentro esa informacion", sin fuentes | V-09 |
| Servicio inexistente | XYZ999 | "No encuentro esa informacion" o 404 uniforme | V-10, I-07 |
| Franja desconocida | `franja=HORA PUNTA` | 422 `entrada_invalida` | I-08, `test_franja_desconocida_422` |
| Código mal formado | `506';DROP` | 404 o 422, sin repetir el texto recibido | `test_codigo_mal_formado_422` |
| Pregunta vacía, solo espacios o de 600 caracteres | — | 422 | I-02, I-03, I-04 |
| Cuerpo sin `pregunta`, tipo incorrecto o JSON inválido | — | 422 | I-01, I-05, I-06 |
| Método o ruta inexistente | `GET /consultas`, `/ruta-inexistente` | 405 o 404 | I-09, I-10 |
| Sin base de datos | `DB_PATH` sin archivo | 503 `fuente_no_disponible` | `test_sin_base_responde_503` |
| Modelo real sin clave | `MODELO=real` sin `OPENROUTER_API_KEY` | 503 `modelo_no_disponible`, sin usar el simulado | `test_modelo_real_sin_clave_da_503_sin_caer_al_simulado` |
| OpenRouter falla | Respuesta 401, 429 o 500 | 503, sin usar el simulado | `test_falla_de_openrouter_da_503_sin_caer_al_simulado` |
| Modelo responde fuera del contrato | Texto sin JSON, métrica inválida o más de 2 servicios | "No encuentro esa informacion" | `test_salida_fuera_de_contrato_no_se_responde` |
| Bus estacionado en el radio | Velocidad 0 en toda la visita | Sin paso | `test_bus_estacionado_en_el_radio_no_es_un_paso` |
| Bus que vuelve | Mismo bus 20 min después | Otra visita | `test_un_bus_que_vuelve_es_otra_visita` |
| Tolerancia en el límite | Intervalo a exactamente 20 % | Cumple | `test_tolerancia_es_20_por_ciento_inclusive` |
| Servicio sin paradas | Sin registro de paradas | `sin_punto_control` | `test_servicio_sin_paradas_no_tiene_punto_de_control` |
| Credenciales rechazadas | 401, 403, estado -101 o -103 | El colector se detiene | `test_no_reintenta_credenciales_malas`, `test_estado_104_se_reintenta_y_103_se_detiene` |

## Fallas encontradas y corregidas

| ID | Falla | Causa | Corrección | Commit |
|---|---|---|---|---|
| FD-01 | Todas las lecturas reales quedaban "atrasadas" | La fecha GPS viene en UTC y la consulta en hora de Santiago | Conversión de UTC a hora de Santiago; prueba `test_gps_en_utc_se_pasa_a_hora_de_santiago` | `acca9d4` |
| FD-02 | Error al leer el registro de paradas real | El encabezado venía como `Orden\nCirc.` | Normalización de espacios en los encabezados | `acca9d4` |
| FD-03 | Buses reales marcados como mal formados | La fuente agrega un `;` al final de cada bus | El campo vacío final se descarta | `acca9d4` |
| FD-04 | Lecturas atrasadas infladas de 12 mil a 172 mil | La misma lectura se repetía en fotos sucesivas | Cada lectura se clasifica una vez; las repetidas se cuentan aparte | `ad54f33` |
| FD-05 | 401 al autenticar contra el DTPM | El lector del `.env` cortaba la clave en el primer `#` | El lector conserva el valor completo | — |
| FD-06 | "¿Cumple el XYZ999?" respondía con el método y "¿Qué tiempo hace hoy?" con el corpus | Coincidencia por una sola palabra | La recuperación exige 2 palabras distintas; casos V-09 y V-10 | Fase 4 |
| FD-07 | La respuesta decía "16:30 a 18:29" con datos hasta 17:19 | El rango informado era el de la franja completa | El rango se recorta al período con lecturas | `0ba612c` |
| FD-08 | La API no arrancaba en Docker | OneDrive deja archivos con permiso 600 y el contenedor corre sin privilegios | `chmod a+rX` en la imagen | `0773f2f` |
