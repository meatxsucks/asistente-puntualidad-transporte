# Defensa: preguntas probables y respuestas

## Problema y valor
- **¿Qué problema resuelve?** Mide si los buses de Santiago pasan con la frecuencia programada y lo explica en lenguaje natural, con la fuente de cada respuesta.
- **¿Qué muestra con datos reales?** En la punta tarde del 14-12 pasan 0,83 buses por cada uno programado, pero agrupados: cumplen 43 de 286 intervalos (15 %), con un coeficiente de variación de 0,78.
- **¿Por qué ±20 %?** Es el umbral del indicador del proyecto (D-04): con 7,5 minutos programados, cumplen los intervalos de 6 a 9 minutos.

## Datos
- **¿De dónde salen?** De la API de posiciones y alertas del DTPM (una foto por minuto) y de los archivos del programa de operación: catálogo, frecuencias, paradas y Anexo 3. Detalle de campos en `corpus/fuentes.md`.
- **¿Cómo se protege la privacidad?** Las patentes se guardan como sha256 de 10 caracteres antes de escribir a disco; los logs llevan largos, conteos y códigos. Hay pruebas que buscan patentes en fotos, base y logs.
- **¿Qué calidad tienen?** De unos 14.000 buses por foto, la mayoría son lecturas obsoletas, atrasadas o de servicios no comerciales. Cada descarte se cuenta por motivo en `conteos_foto` (D-01).
- **¿Cuánto pesan?** 410 MB por hora y unos 10 GB por día en JSON; 1,7 GB por día comprimidos.

## Arquitectura
- **¿Por qué 5 capas?** Cada una tiene un contrato propio (D-09): filtro, interpretador, recuperación, agente y comprobación de salida. El modelo solo interpreta la pregunta; las cifras salen de las herramientas.
- **¿Por qué palabras clave y no embeddings?** El corpus tiene 11 secciones. El índice invertido es determinista, gratis y medible: precision@1 0,867 y recall@3 0,933 (D-06).
- **¿Por qué SQLite?** Un archivo que `reconstruir` regenera con un comando, siempre con el mismo resultado (D-10).
- **¿Qué pasa si falla el modelo?** Responde 503 `modelo_no_disponible`, sin usar el simulado (D-07).

## IA y seguridad
- **¿Qué modelo usa?** DeepSeek `deepseek/deepseek-v4.1-flash` vía OpenRouter. Interpretó 10 de 10 preguntas reales por US$0,0004 en total.
- **¿Cómo se evita que invente cifras?** La capa 5 exige que cada número de la respuesta esté en los datos; si no, responde "No encuentro esa informacion" (CA-12).
- **¿Y las inyecciones?** El filtro de la capa 1 las rechaza antes del modelo; la salida del modelo se valida con Pydantic y solo acepta 4 métricas (CA-13).
- **¿Cómo se versiona el prompt?** Por su huella sha256 de 12 caracteres, visible en `/salud` y en cada log del modelo.

## Pruebas y operación
- **¿Cómo se prueba sin red ni costo?** 125 pruebas con datos sintéticos de semilla fija y el modelo simulado; `conftest.py` bloquea OpenRouter.
- **¿Cómo se verifica el despliegue?** `verificar_stack.py`: compose válido, arranque, salud, interfaz hacia la API, 23 casos y apagado limpio (7 de 7).
- **¿Qué se observa?** Una línea JSON por capa con `trace_id`, latencia, tokens y costo.

## Limitaciones y siguientes pasos
- Un solo punto de control por servicio y sentido; con lecturas cada 300 s se pierden pasos.
- Datos de dos horas; un día laboral completo en recolección.
- Siguientes pasos:
  - recolección programada;
  - más de un punto de control por recorrido;
  - comparar con la medición oficial de regularidad;
  - desplegar en la nube con almacenamiento de objetos para las fotos.
