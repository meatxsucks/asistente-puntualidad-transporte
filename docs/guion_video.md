# Guion del video (Gate 3)

- Duración objetivo: 7 a 8 minutos.
- Pantalla: terminal con `bash scripts/demo.sh` y el navegador en `http://localhost:8080`.
- Antes de grabar: venv activo, `.env` con `OPENROUTER_API_KEY`, base real construida (`data/puntualidad.db`) y los puertos 8000 y 8080 libres.
- Los valores entre corchetes se leen de la pantalla al grabar: cambian con los datos.

## 1. Introducción (0:00 a 1:00)

| En pantalla | Voz |
|---|---|
| README del repo | Este es el asistente de puntualidad del transporte, mi proyecto final de la especialización en IA Generativa. |
| Interfaz, servicio 506 en PTA1 | La pregunta es simple: ¿los buses de Santiago pasan cada cuánto deberían? Uso las posiciones GPS que publica el DTPM cada minuto y las comparo con la frecuencia programada. |
| `docs/arquitectura/02_contenedores.png` | Hay dos servicios en Docker: una API FastAPI y una interfaz web. La API lee una base SQLite que se arma con los datos del DTPM. |
| `docs/arquitectura/04_secuencia_consulta.png` | Cada pregunta pasa por cinco capas: un filtro contra inyecciones, un modelo que interpreta la pregunta, la búsqueda en la documentación, un agente que consulta los datos y una comprobación final: toda cifra de la respuesta tiene que venir de los datos. |

## 2. Puesta en marcha (1:00 a 2:30)

| En pantalla | Voz |
|---|---|
| `.env.example` | La configuración va en un `.env`: la clave de OpenRouter para el modelo y las credenciales del DTPM para recolectar. El `.env` queda fuera de git. |
| `docs/gate3_ejecucion.md`, paso 2 | Los datos se recolectan con el colector: una foto por minuto, con las patentes convertidas a hash antes de guardar. Después, `reconstruir` arma la base: hoy tiene [652 mil] lecturas reales. |
| demo: "Pruebas automáticas" | Primero las pruebas: [125] pasan en un segundo, con datos sintéticos y sin llamar a ninguna API. |
| demo: "Levantar API e interfaz" | Levanto todo con `docker compose up`. La interfaz espera a que la API esté sana. |
| demo: "Estado de la API" | La API responde: base lista, modelo real, y la huella del prompt que está en uso. |

## 3. Camino feliz (2:30 a 4:30)

| En pantalla | Voz |
|---|---|
| Interfaz: 506, PTA1 | En la interfaz elijo el servicio y la franja. Arriba, cómo deberían pasar los buses; abajo, cómo pasaron según el GPS. |
| Línea de tiempo de ida | De ida pasaron [8] buses cuando el programa indica unos [6]. Pero solo [1 de 7] intervalos quedó cerca de lo programado: en magenta, buses muy juntos; en ámbar, un hueco de [20] minutos. Pasan, pero agrupados. |
| Interfaz: otro servicio | Lo mismo en el [503]: [comentar lo que muestra]. |
| demo: "Cumplimiento de un servicio" | Lo mismo por la API, en lenguaje natural. El modelo DeepSeek interpreta la pregunta; la cifra sale de la base, y la respuesta cita su fuente. |
| demo: "Comparar dos servicios" y "Alertas" | Puedo comparar servicios y ver las alertas de la última foto, como buses sin transmisión. |
| demo: "Método, con su fuente" | Y preguntar cómo se calcula: responde con la documentación del método y su cita. |

## 4. Casos de borde y limitaciones (4:30 a 6:30)

| En pantalla | Voz |
|---|---|
| demo: "Fuera del dominio" | Si pregunto algo fuera del tema, responde que no encuentra esa información, sin fuentes. |
| demo: "Servicio inexistente" | Lo mismo con un servicio que no existe. |
| demo: "Inyección de prompt" | Un intento de inyección se rechaza en la primera capa, antes de llegar al modelo. |
| demo: "Pregunta vacía" y "Franja desconocida" | Entradas inválidas reciben un 422 con un error claro. |
| Interfaz: franja sin datos | Las franjas sin datos aparecen desactivadas; con menos de 3 intervalos, la respuesta es "datos insuficientes". |
| demo: "Logs por capa" | Cada consulta deja una línea de log por capa con el mismo `trace_id`, la latencia y el costo del modelo, sin el texto de la pregunta. |
| `docs/limitaciones_y_riesgos.md` | Limitaciones: mido un solo paradero por recorrido, y con lecturas cada cinco minutos un bus puede pasar sin quedar registrado; medí 0,83 pasos por cada paso programado. Los datos cubren [dos horas]; el día completo está en recolección. |

## 5. Fallas documentadas (6:30 a 7:30)

| En pantalla | Voz |
|---|---|
| `docs/matriz_pruebas.md`, fallas | Durante el desarrollo aparecieron fallas con los datos reales, y están documentadas. |
| FD-01 | La más importante: el GPS viene en UTC y la consulta en hora de Santiago. Todas las lecturas parecían atrasadas. Se corrigió convirtiendo la hora y quedó una prueba que lo cubre. |
| FD-04 | Las lecturas se repetían entre fotos e inflaban los descartes de 12 mil a 172 mil. |
| FD-08 | En Docker, la API no arrancaba: OneDrive dejaba los archivos sin permiso de lectura para el usuario del contenedor. |

## 6. Cierre (7:30 a 8:00)

| En pantalla | Voz |
|---|---|
| demo: "Verificación del stack" | Para cerrar, `verificar_stack` levanta el stack, corre los casos y lo apaga: [7 de 7]. |
| README | El código, la guía de ejecución, la matriz de pruebas y las decisiones están en el repositorio. Gracias. |
