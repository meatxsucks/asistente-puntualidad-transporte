# Arquitectura

Los diagramas están en `docs/arquitectura/*.dot` y se generan con `python scripts/generar_diagramas.py` (Graphviz, `dot -Tpng`). El de componentes se copia también a `docs/diagrama_arquitectura.png`, que es el que cita la ficha.

Todos usan el mismo estilo, el del diagrama del Gate 3: cajas rectas con borde grueso, flechas en ángulo recto y el contenedor como marco azul discontinuo. Los colores:
- gris para lo externo;
- azul para los componentes propios;
- naranjo para el almacenamiento;
- rojo para los controles de seguridad y los secretos (en las flechas, rojo discontinuo).

> Estado: diseño de la Fase 0. En la Fase 7 se revisa que cada diagrama refleje el código final.

## 01 Contexto
![contexto](arquitectura/01_contexto.png)

El analista pregunta desde la interfaz o directamente a la API. El sistema habla con tres cosas de afuera:
- la API del DTPM, con posiciones y alertas, a la que solo consulta el colector, como máximo una vez cada 60 s;
- los archivos del programa de operación y del catálogo en `DTPM_DIR`;
- OpenRouter, solo cuando `MODELO=real`.

Decisiones: [D-02](decisiones.md#d-02-datos-reales-en-tiempo-de-ejecución-y-sintéticos-para-las-pruebas) y [D-07](decisiones.md#d-07-modelo-simulado-por-defecto-y-deepseek-como-modelo-real-sin-caer-a-otro).

## 02 Contenedores
![contenedores](arquitectura/02_contenedores.png)

Compose levanta `api` en el puerto 8000 e `interfaz` en el 8080. `interfaz` espera a que `api` pase su healthcheck (`GET /salud`) antes de arrancar.

Las variables se declaran como `${VAR:-}`: sin `.env` el stack arranca igual, en modo simulado y con datos de prueba. Los datos reales entran solo al montar `./data`.

Decisiones: [D-02](decisiones.md#d-02-datos-reales-en-tiempo-de-ejecución-y-sintéticos-para-las-pruebas) y [D-10](decisiones.md#d-10-sqlite-y-un-índice-reconstruible-con-un-comando).

## 03 Componentes
![componentes](arquitectura/03_componentes.png)

Una consulta pasa por cinco capas con un contrato tipado:
1. filtro de entrada;
2. interpretador;
3. recuperación;
4. agente con herramientas;
5. comprobación de salida.

Los dos controles en rojo encierran al interpretador: nada entra sin pasar el filtro y nada sale con una cifra que las herramientas no devolvieron. El middleware pone el `trace_id` que comparten todos los logs.

Decisiones: [D-06](decisiones.md#d-06-recuperación-por-palabras-clave-en-vez-de-embeddings), [D-07](decisiones.md#d-07-modelo-simulado-por-defecto-y-deepseek-como-modelo-real-sin-caer-a-otro), [D-08](decisiones.md#d-08-formato-de-errores) y [D-09](decisiones.md#d-09-contrato-por-capa).

## 04 Secuencia de una consulta
![secuencia](arquitectura/04_secuencia_consulta.png)

Muestra todas las salidas posibles de `POST /consultas`:
- 422 si la pregunta no cumple el esquema;
- 503 si falta la clave del modelo o las credenciales de la fuente, sin caer a otro modelo;
- "No puedo atender esa solicitud." ante una inyección;
- "No encuentro esa informacion" si la pregunta está fuera del dominio o si la comprobación de salida descarta la respuesta;
- 200 con fuentes en el caso normal.

Decisiones: [D-07](decisiones.md#d-07-modelo-simulado-por-defecto-y-deepseek-como-modelo-real-sin-caer-a-otro) y [D-08](decisiones.md#d-08-formato-de-errores).

## 05 Flujo de datos
![flujo de datos](arquitectura/05_flujo_datos.png)

El colector guarda en `data/raw/` cada foto de posiciones y alertas, con las patentes ya convertidas a hash.

`python -m ingesta.reconstruir` lee esas fotos (o los datos de prueba), el catálogo y el programa de operación, y luego:
- normaliza los códigos y filtra las posiciones no vigentes y los servicios fuera del catálogo;
- calcula los intervalos en el punto de control;
- carga todo en SQLite y reconstruye el índice desde `corpus/`.

Decisiones: [D-01](decisiones.md#d-01-vigencia-de-las-posiciones), [D-03](decisiones.md#d-03-intervalos-por-paso-en-un-punto-de-control), [D-05](decisiones.md#d-05-patentes-con-hash) y [D-10](decisiones.md#d-10-sqlite-y-un-índice-reconstruible-con-un-comando).

## 06 Despliegue
![despliegue](arquitectura/06_despliegue.png)

La imagen parte de `python:3.14-slim`, copia `requirements.txt` antes que el código para aprovechar la caché y corre como `USER app` (uid 10001).

`.dockerignore` deja afuera `.git`, `venv`, `.env`, `tests`, `docs` y `data/raw`. Por eso el corpus vive en `corpus/` y no en `docs/`. Los secretos llegan solo en tiempo de ejecución, por `environment`.

Decisiones: [D-02](decisiones.md#d-02-datos-reales-en-tiempo-de-ejecución-y-sintéticos-para-las-pruebas) y [D-05](decisiones.md#d-05-patentes-con-hash).
