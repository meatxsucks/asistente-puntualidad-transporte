# Prueba de transferencia

Generado por `scripts/transferencia.py`. No se edita a mano.

- Lector: El autor, siguiendo solo el README en sesiones del 11 al 15-12-2026, y la prueba en frío automatizada (`scripts/probar_en_frio.py`). Sin otra persona disponible.
- Observaciones: 6

| ID | Sección del README | Momento | Qué pasó | Causa | Arreglo | Estado |
|---|---|---|---|---|---|---|
| T-01 | Docker (API + interfaz) | abrir la interfaz | http://localhost:8080 mostró otra interfaz: otro stack de Docker ocupaba los puertos 8000 y 8080. | entorno | Nota en el README: `docker ps` muestra qué contenedor usa el puerto. | resuelta |
| T-02 | Docker (API + interfaz) | levantar el stack | La API no arrancaba: PermissionError al importar el paquete desde la carpeta de OneDrive. | entorno | La imagen da lectura a todos sus archivos (FD-08). | resuelta |
| T-03 | Recolectar fotos reales | primera recolección | El DTPM respondió 401 con credenciales correctas. | producto | El lector del .env conserva el valor completo después de un # (FD-05). | resuelta |
| T-04 | Construir la base | reconstruir dentro de OneDrive | SQLite dio un disk I/O error durante una sincronización de OneDrive. | entorno | Se declara; reconstruir es idempotente y basta con repetirlo. | declarada (LIM-17) |
| T-05 | Docker (API + interfaz) | elegir una franja en la interfaz | La franja FPTA mostró 1 bus y ningún porcentaje; se esperaba una cifra. | expectativa | La franja tenía 15 minutos con datos: la interfaz lo dice y no calcula. | declarada (LIM-01) |
| T-06 | API | preguntar con otras palabras | "¿Cómo saben dónde está cada bus en el mapa?" respondió "No encuentro esa informacion". | producto | La recuperación por palabras clave no reconoce el sinónimo "mapa". | declarada (LIM-14) |

## Fricción por sección del README

| Sección | Observaciones |
|---|---|
| Docker (API + interfaz) | 3 |
| Recolectar fotos reales | 1 |
| Construir la base | 1 |
| API | 1 |
