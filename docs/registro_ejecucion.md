# Registro de ejecución

Generado por `scripts/registrar_ejecucion.py` con el stack arriba.

<!-- AUTO:INICIO -->

- Fecha: 2026-12-15 09:36
- Commit del código: 8439fd5
- Imágenes: interfaz 59415047, api 97547076
- Servicios: {'api': 'healthy', 'interfaz': 'healthy'}
- Salud: {'estado': 'ok', 'base': 'lista', 'modelo': 'real', 'prompt': '0ef1eea6c73b'}
- Interfaz hacia la API: responde con fuentes
- Casos: 23 de 23 cumplidos
- Pruebas automáticas: 175 pasan, 0 fallan

<!-- AUTO:FIN -->

## Qué se observó

- La construcción usó la caché de las capas: 1,3 s.
- La API quedó sana a los 6,3 s y la interfaz a los 11,2 s, después de la API.
- `/salud` informa `modelo: real`: los 23 casos corrieron contra DeepSeek vía OpenRouter.
- Los puertos 8000 y 8080 los ocupaba otro stack de Docker y hubo que detenerlo antes (T-01).

## Qué no se probó

- Base con una hora de datos: 14-12-2026 de 16:20 a 17:19. Solo la franja PTA1 tiene intervalos suficientes; FPTA tiene 15 minutos y responde datos insuficientes (LIM-01).
- Una máquina: macOS con Docker Desktop. La prueba en frío corre fuera de Docker.
- El tiempo de la demo es una estimación de `ensayo_demo.py`, sin cronometrar a una persona.

## Siguiente paso

- Al terminar el colector (15-12-2026, 23:57): reconstruir con `RAW_DIR=~/dtpm_raw`, regenerar el índice y el respaldo de la demo, y volver a registrar esta ejecución.
- Grabar el video con la base que quede registrada aquí.
