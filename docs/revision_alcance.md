# Registro de Revisión Cruzada de Alcance

> **Proyecto evaluado:** asistente-puntualidad-transporte (Gate 3)  
> **Autor del proyecto:** Matías Cruz  
> **Revisor:** Matías Cruz (autorrevisión)  
> **Fecha de revisión:** 2026-12-09  
> **Unidad:** U3.1 - Diseño funcional del proyecto (Bloque 34)  
> **Base de la revisión:** pauta de cinco criterios y salida de `python verificar_ficha.py`

---

## 1. Pauta de Evaluación Rápida (Lista de Cotejo)

| Criterio Evaluado | Cumple (Sí/No) | Observación del Revisor |
| :--- | :---: | :--- |
| 1. El problema describe un dolor operativo real sin nombrar la solución. | **Sí** | Unas 20 horas de analista por semana (estimación) cruzando planillas a mano; resultado esperado: menos de un minuto por consulta. |
| 2. Cada RF es observable, cada RNF lleva métrica, umbral y conjunto de prueba, y el MVP tiene cinco imprescindibles o menos. | **Sí** | 10 RF y 6 RNF; 5 imprescindibles (RF-01 a RF-05). RF-09 y RF-10 están fuera de alcance, con su motivo. |
| 3. Las decisiones de arquitectura están justificadas y el diagrama coincide con el texto. | **Sí** | La sección 3 cita D-02, D-03, D-05 a D-10, y `docs/diagrama_arquitectura.png` muestra las mismas 5 capas. |
| 4. Cada imprescindible y cada RNF tiene un criterio concreto, y hay al menos un caso negativo. | **Sí** | 14 criterios, ninguno faltante; casos negativos en CA-03, CA-05 y CA-06. |
| 5. Los hitos terminan en algo ejecutable y la suma de horas respeta el tope. | **Sí** | 6 hitos que suman 26 h, bajo el tope de 27,3 h (regla 70/30 sobre 39 h), más 5 h de margen; todos los CA los comprueba algún hito. |

---

## 2. Acierto Principal Destacado por el Revisor

> **Acierto:**  
> CA-06 obliga a responder "datos insuficientes" cuando hay menos de 3 intervalos, en vez de publicar un porcentaje sin respaldo estadístico. Evita, desde el diseño, la cifra engañosa que el problema quiere eliminar.

---

## 3. Hallazgos Constructivos y Resoluciones del Autor

### Hallazgo 1: RF-09 (embeddings) contradice la decisión de recuperación

- Hallazgo 1 (criterio 3): RF-09, recuperación con embeddings, estaba como deseable, pero D-06 decide usar palabras clave.
  Decisión: aceptado. Cambio: RF-09 pasa a "Fuera de alcance" con el motivo citado, y la comparación queda en D-06 como alternativa descartada.

* **Qué vi:** un deseable que contradice una decisión ya tomada.
* **Por qué importa:** consume horas sin acercar ningún CA. Además, los embeddings necesitan red o un modelo local, y eso rompe la reconstrucción sin red (D-10).
* **Qué propongo:** sacarlo del alcance y dejar registrada la razón.

---

### Hallazgo 2: RF-03 no decía qué pasa cuando hay pocos datos

- Hallazgo 2 (criterio 4): el endpoint de cumplimiento siempre devolvía un porcentaje, aunque hubiera 1 o 2 intervalos.
  Decisión: aceptado. Cambio: con menos de 3 intervalos se responde "datos insuficientes", sin porcentaje. Se agregó el caso negativo CA-06 y la regla quedó en D-04.

* **Qué vi:** con 1 intervalo el porcentaje solo puede valer 0 % o 100 %.
* **Por qué importa:** una cifra con muy pocos datos es la forma más fácil de inducir a error al analista.
* **Qué propongo:** un umbral mínimo de intervalos y un criterio negativo que lo compruebe.

---

### Hallazgo 3: subir la interfaz web (RF-08) a imprescindible

- Hallazgo 3 (criterio 5): la demo se ve mejor con una página que con Swagger, y el compose ya trae el servicio `interfaz`.
  Decisión: rechazado. Motivo: sumaría un sexto imprescindible (el máximo es 5) y un hito de unas 4 h, lo que dejaría los hitos en 30 h, sobre el tope de 27,3 h.

* **Qué vi:** RF-08 es deseable, pero la demo de 2 minutos se apoya en la interfaz.
* **Por qué importa:** la comisión ve la demo y no el código.
* **Qué propongo:** se mantiene como deseable. El contenedor `interfaz` del Bloque 38 es una sola página que reenvía la pregunta a la API, y entra en la Fase 6 si sobra margen.
