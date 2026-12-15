# Limitaciones y riesgos

## Limitaciones

### Datos
- **LIM-01** La base real cubre dos horas: 11-12-2026 de 00:33 a 01:32 (noche) y 14-12-2026 de 16:20 a 17:19 (punta tarde). Un día laboral completo está en recolección (15-12-2026).
- **LIM-02** La recolección es manual: el colector corre los minutos indicados al lanzarlo.
- **LIM-03** Una foto por minuto pesa unos 7 MB en JSON: 410 MB por hora y unos 10 GB por día.
- **LIM-04** Las alertas se informan desde la última foto.
- **LIM-05** Las patentes se guardan como `sha256[:10]` sin sal: con el universo de patentes chilenas, el hash se revierte por fuerza bruta. Son patentes de buses de flota.

### Método
- **LIM-06** Cada servicio y sentido se mide en un solo punto: la parada central de la variante base.
- **LIM-07** Un paso exige una lectura a 150 m o menos de la parada. Con lecturas cada 300 s, un bus puede cruzar el radio entre dos lecturas y quedar sin paso.
- **LIM-08** En la punta tarde del 14-12 se midieron 0,83 pasos por cada paso programado (mediana de 59 servicio-sentido).
- **LIM-09** La media hora de salida se estima con la mitad de la distancia base y la velocidad programada.
- **LIM-10** Los feriados se clasifican como día laboral.
- **LIM-11** El indicador es propio del proyecto: ±20 % sobre el intervalo programado por media hora.

### Resultado observado
- En la punta tarde del 14-12 cumplen 43 de 286 intervalos (15 %).
- El coeficiente de variación de los intervalos es 0,78 (mediana): los buses pasan agrupados, con intervalos muy cortos seguidos de huecos largos.
- Con una hora de datos, ese resultado describe esa hora; el día completo permite compararlo entre franjas.

### Asistente
- **LIM-12** El modelo simulado reconoce patrones fijos de servicio, sentido y franja.
- **LIM-13** El modelo real responde en 0,8 a 4,3 s y cuesta unos US$0,00004 por pregunta.
- **LIM-14** La recuperación usa palabras clave: 1 de 15 preguntas etiquetadas queda sin la sección esperada entre las 3 primeras, por usar un sinónimo ("mapa").
- **LIM-15** La interfaz y la API corren en local, sin autenticación de usuarios.

### Infraestructura
- **LIM-16** SQLite en un archivo; `reconstruir` regenera la base completa.
- **LIM-17** Dentro de OneDrive, SQLite dio un `disk I/O error` transitorio durante una sincronización.

## Matriz de riesgos

Puntaje = probabilidad × impacto, de 1 a 5 cada uno. Crítico: 15 o más. Alto: 9 a 14. Medio: 4 a 8. Bajo: menos de 4.

- **Inherente:** antes de mitigar. **Residual:** después de mitigar.
- **Estado:** `verificada` (una prueba lo comprueba), `parcial` (hay mitigación y queda riesgo), `aceptada` (sin mitigación en esta versión).
- Ordenada por residual, de mayor a menor.

| ID | Riesgo | P | I | Inherente | Mitigación | Evidencia | Estado | P res. | I res. | Residual |
|---|---|---|---|---|---|---|---|---|---|---|
| R-01 | Cambia el formato de la API o de los archivos del DTPM | 3 | 4 | 12 Alto | Parsers con conteo de descartes por motivo; pruebas con datos sucios que imitan el formato real | `test_parsers.py`, FD-01 a FD-03 | parcial | 3 | 3 | 9 Alto |
| R-02 | Pasos perdidos sesgan el indicador | 3 | 4 | 12 Alto | Conteo de pasos medidos frente a programados; línea de tiempo en la interfaz; mínimo de 3 intervalos | `test_intervalos.py`, CA-06, LIM-07 | parcial | 3 | 3 | 9 Alto |
| R-04 | Inyección de prompt | 3 | 3 | 9 Alto | Filtro de entrada (capa 1), salida del modelo validada con Pydantic, comprobación de cifras (capa 5) | J-01 a J-10, CA-13 | parcial | 2 | 3 | 6 Medio |
| R-03 | Credenciales del DTPM rechazadas o IP no enrolada | 2 | 5 | 10 Alto | El colector se detiene ante 401, 403, -101 y -103; credenciales en `.env`; muestra versionada para operar sin credenciales | `test_colector.py::test_no_reintenta_credenciales_malas`, CA-14 | verificada | 2 | 2 | 4 Medio |
| R-05 | Respuesta con una cifra inventada | 2 | 4 | 8 Medio | Toda cifra de la respuesta debe estar en los datos de las herramientas | CA-12 | verificada | 1 | 4 | 4 Medio |
| R-06 | OpenRouter no disponible o con costo inesperado | 2 | 3 | 6 Medio | 503 `modelo_no_disponible`; tokens y costo por consulta en los logs | `test_modelo_real.py::test_falla_de_openrouter_da_503_sin_caer_al_simulado` | verificada | 2 | 2 | 4 Medio |
| R-08 | OneDrive bloquea o altera la base o los permisos | 2 | 3 | 6 Medio | Base en volumen Docker; `reconstruir` idempotente; `chmod` en la imagen | CA-08, FD-08, LIM-17 | parcial | 2 | 2 | 4 Medio |
| R-09 | Exposición de patentes | 1 | 5 | 5 Medio | Hash antes de escribir a disco; pruebas que buscan patentes en fotos, base y logs | CA-07, CA-10, LIM-05 | parcial | 1 | 3 | 3 Bajo |
| R-07 | La recolección llena el disco | 2 | 3 | 6 Medio | `RAW_DIR` fuera de OneDrive; 10 GB por día medidos | LIM-03 | verificada | 1 | 3 | 3 Bajo |
