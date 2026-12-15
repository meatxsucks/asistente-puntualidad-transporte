# Informe del Gate 3

Generado por `scripts/verificar_gate3.py --escribir`.

- Fecha: 2026-12-15
- Modo: con Docker
- Huella de la evidencia: 61de0415fbda
- Puntaje: 100.0 de 100 (umbral 60)
- Nota: 7.0 (escala 1 a 7; 60 puntos dan 4,0)
- Resultado: APRUEBA (puntaje de al menos 60 y nada que falle)

## Criterios

| ID | Criterio | Peso | Puntos | Evidencia |
|---|---|---|---|---|
| C1 | Problema, requerimientos y arquitectura | 10 | 10.0 | ficha 1/1 |
| C2 | Funcionamiento end-to-end | 25 | 25.0 | frio 6/6, demo 8/8, stack 7/7, registro 5/5 |
| C3 | Integracion IA, orquestacion y RAG | 15 | 15.0 | recuperacion 1/1, ia 59/59 |
| C4 | Backend FastAPI y Docker | 15 | 15.0 | servicio 9/9, api_md 1/1, stack 7/7 |
| C5 | QA, pruebas y evaluacion de calidad | 10 | 10.0 | pytest 175/175 |
| C6 | Seguridad, riesgos y trazabilidad | 10 | 10.0 | secretos 5/5, registro 5/5 |
| C7 | Documentacion tecnica | 5 | 5.0 | readme 9/9, transferencia 5/5, api_md 1/1 |
| C8 | Demo y defensa tecnica | 10 | 10.0 | guion 9/9, demo 8/8, respaldo 8/8 |

## No compensables

| ID | Criterio | Estado |
|---|---|---|
| NC-1 | La solucion se ejecuta de punta a punta en el entorno contenerizado | cumple |
| NC-2 | El servicio expone endpoints funcionales y validados | cumple |
| NC-3 | La demo se ejecuta en vivo sobre la solucion construida, no sobre material grabado | lo confirma el evaluador |
| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | cumple |

## Lo que confirma el evaluador

| ID | Qué confirma |
|---|---|
| NC-3 | Que la demostracion corra en vivo, en la defensa. |
| NC-4 | data/muestra/ versiona 1 hora real y publica del DTPM (11-12-2026) con patentes en hash (SEC-3, SEC-4); corpus/ solo tiene documentacion. Confirmar que la muestra es aceptable. |

## Entregables

| Entregable | Archivos |
|---|---|
| Codigo y contenedor | Dockerfile, compose.yaml, src/servicio/main.py, src/interfaz/main.py |
| README tecnico | README.md |
| Matrices de prueba y riesgo | docs/matriz_pruebas.md, docs/limitaciones_y_riesgos.md |
| Demo en vivo | scripts/ensayo_demo.py, docs/demo_respaldo.md |
| Presentacion ejecutiva | ../Vault/Notas/gate3-defensa/defensa.md |

## Lo que este informe no demuestra

- Que la presentacion se haya construido: solo se mide el guion.
- Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras por minuto y 8 s de teclado por paso.
- Las cifras del dia: el indicador se calcula con la base local, que cambia al cargar mas datos.
- Lo que solo confirma el evaluador (ver la seccion anterior).
- Lo que vive en los contenedores, si el modo fue sin Docker.
