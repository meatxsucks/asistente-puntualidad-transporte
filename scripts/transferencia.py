"""Prueba de transferencia: lo que encontro quien siguio el README, como datos.

Uso:
    python scripts/transferencia.py --escribir   # genera docs/transferencia.md
Cada observacion termina resuelta (con el archivo y el texto que lo prueban) o declarada (con su LIM-NN).
Aqui se anota lo que paso, no lo que se quiso decir.
"""
import sys
from collections import Counter
from pathlib import Path

DOCUMENTO = Path("docs/transferencia.md")
LECTOR = ("El autor, siguiendo solo el README en sesiones del 11 al 15-12-2026, y la prueba en frío "
          "automatizada (`scripts/probar_en_frio.py`). Sin otra persona disponible.")
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

OBSERVACIONES = [
    {"id": "T-01", "seccion": "Docker (API + interfaz)", "momento": "abrir la interfaz",
     "que_paso": "http://localhost:8080 mostró otra interfaz: otro stack de Docker ocupaba los puertos 8000 y 8080.",
     "causa": "entorno", "arreglo": "Nota en el README: `docker ps` muestra qué contenedor usa el puerto.",
     "estado": "resuelta", "verificacion": ("README.md", "docker ps")},
    {"id": "T-02", "seccion": "Docker (API + interfaz)", "momento": "levantar el stack",
     "que_paso": "La API no arrancaba: PermissionError al importar el paquete desde la carpeta de OneDrive.",
     "causa": "entorno", "arreglo": "La imagen da lectura a todos sus archivos (FD-08).",
     "estado": "resuelta", "verificacion": ("Dockerfile", "chmod -R a+rX /app")},
    {"id": "T-03", "seccion": "Recolectar fotos reales", "momento": "primera recolección",
     "que_paso": "El DTPM respondió 401 con credenciales correctas.",
     "causa": "producto", "arreglo": "El lector del .env conserva el valor completo después de un # (FD-05).",
     "estado": "resuelta", "verificacion": ("src/ingesta/colector.py", 'split(" #")')},
    {"id": "T-04", "seccion": "Construir la base", "momento": "reconstruir dentro de OneDrive",
     "que_paso": "SQLite dio un disk I/O error durante una sincronización de OneDrive.",
     "causa": "entorno", "arreglo": "Se declara; reconstruir es idempotente y basta con repetirlo.",
     "estado": "declarada", "limitacion": "LIM-17"},
    {"id": "T-05", "seccion": "Docker (API + interfaz)", "momento": "elegir una franja en la interfaz",
     "que_paso": "La franja FPTA mostró 1 bus y ningún porcentaje; se esperaba una cifra.",
     "causa": "expectativa", "arreglo": "La franja tenía 15 minutos con datos: la interfaz lo dice y no calcula.",
     "estado": "declarada", "limitacion": "LIM-01"},
    {"id": "T-06", "seccion": "API", "momento": "preguntar con otras palabras",
     "que_paso": "\"¿Cómo saben dónde está cada bus en el mapa?\" respondió \"No encuentro esa informacion\".",
     "causa": "producto", "arreglo": "La recuperación por palabras clave no reconoce el sinónimo \"mapa\".",
     "estado": "declarada", "limitacion": "LIM-14"},
]


def documento():
    lineas = ["# Prueba de transferencia", "", "Generado por `scripts/transferencia.py`. No se edita a mano.", "",
              f"- Lector: {LECTOR}", f"- Observaciones: {len(OBSERVACIONES)}", "",
              "| ID | Sección del README | Momento | Qué pasó | Causa | Arreglo | Estado |",
              "|---|---|---|---|---|---|---|"]
    for o in OBSERVACIONES:
        estado = o["estado"] + (f" ({o['limitacion']})" if o["estado"] == "declarada" else "")
        lineas.append(f"| {o['id']} | {o['seccion']} | {o['momento']} | {o['que_paso']} | {o['causa']} | "
                      f"{o['arreglo']} | {estado} |")
    lineas += ["", "## Fricción por sección del README", "", "| Sección | Observaciones |", "|---|---|"]
    lineas += [f"| {s} | {n} |" for s, n in Counter(o["seccion"] for o in OBSERVACIONES).most_common()]
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    if "--escribir" in sys.argv:
        DOCUMENTO.write_text(documento(), encoding="utf-8")
        print(f"escrito {DOCUMENTO}: {len(OBSERVACIONES)} observaciones")
