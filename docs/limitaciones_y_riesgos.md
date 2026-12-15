# Limitaciones y riesgos

## Limitaciones

### Datos
- La base real cubre dos horas: 11-12-2026 de 00:33 a 01:32 (noche) y 14-12-2026 de 16:20 a 17:19 (punta tarde). Un día laboral completo está en recolección (15-12-2026).
- La recolección es manual: el colector corre los minutos indicados al lanzarlo.
- Una foto por minuto pesa unos 7 MB en JSON: 410 MB por hora y unos 10 GB por día.
- Las alertas se informan desde la última foto.

### Método
- Cada servicio y sentido se mide en un solo punto: la parada central de la variante base.
- Un paso exige una lectura a 150 m o menos de la parada. Con lecturas cada 300 s, un bus puede cruzar el radio entre dos lecturas y quedar sin paso.
- En la punta tarde del 14-12 se midieron 0,83 pasos por cada paso programado (mediana de 59 servicio-sentido).
- La media hora de salida se estima con la mitad de la distancia base y la velocidad programada.
- Los feriados se clasifican como día laboral.
- El indicador es propio del proyecto: ±20 % sobre el intervalo programado por media hora.

### Resultado observado
- En la punta tarde del 14-12 cumplen 43 de 286 intervalos (15 %).
- El coeficiente de variación de los intervalos es 0,78 (mediana): los buses pasan agrupados, con intervalos muy cortos seguidos de huecos largos.
- Con una hora de datos, ese resultado describe esa hora; el día completo permite compararlo entre franjas.

### Asistente
- El modelo simulado reconoce patrones fijos de servicio, sentido y franja.
- El modelo real responde en 0,8 a 4,3 s y cuesta unos US$0,00004 por pregunta.
- La recuperación usa palabras clave: 2 de 15 preguntas etiquetadas quedan sin la sección esperada entre las 3 primeras, por usar sinónimos ("mapa", "código de usuario y código TS").
- La interfaz y la API corren en local, sin autenticación de usuarios.

### Infraestructura
- SQLite en un archivo; `reconstruir` regenera la base completa.
- Dentro de OneDrive, SQLite dio un `disk I/O error` transitorio durante una sincronización.

## Matriz de riesgos

Puntaje = probabilidad × impacto, de 1 a 5 cada uno. Crítico: 15 o más. Alto: 9 a 14. Medio: 4 a 8. Bajo: menos de 4.

| ID | Riesgo | P | I | Puntaje | Categoría | Mitigación |
|---|---|---|---|---|---|---|
| R-01 | Cambia el formato de la API o de los archivos del DTPM | 3 | 4 | 12 | Alto | Parsers con conteo de descartes por motivo; pruebas con datos sucios que imitan el formato real |
| R-02 | Pasos perdidos sesgan el indicador | 3 | 4 | 12 | Alto | Conteo de pasos medidos frente a programados; línea de tiempo en la interfaz; mínimo de 3 intervalos |
| R-03 | Inyección de prompt | 3 | 3 | 9 | Alto | Filtro de entrada (capa 1), salida del modelo validada con Pydantic, comprobación de cifras (capa 5) |
| R-04 | Credenciales del DTPM rechazadas o IP no enrolada | 2 | 5 | 10 | Alto | El colector se detiene ante 401, 403, -101 y -103; credenciales en `.env` |
| R-05 | Respuesta con una cifra inventada | 2 | 4 | 8 | Medio | Toda cifra de la respuesta debe estar en los datos de las herramientas |
| R-06 | OpenRouter no disponible o con costo inesperado | 2 | 3 | 6 | Medio | 503 `modelo_no_disponible`; tokens y costo por consulta en los logs |
| R-07 | La recolección llena el disco | 2 | 3 | 6 | Medio | `RAW_DIR` fuera de OneDrive; 10 GB por día medidos |
| R-08 | OneDrive bloquea o altera la base o los permisos | 2 | 3 | 6 | Medio | Base en volumen Docker; `reconstruir` idempotente; `chmod` en la imagen |
| R-09 | Exposición de patentes | 1 | 5 | 5 | Medio | Hash antes de escribir a disco; pruebas que buscan patentes en fotos, base y logs |
