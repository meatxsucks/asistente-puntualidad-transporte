"""Rubrica del Gate 3: criterios, pesos, exigencia, no compensables y entregables, como datos.

Pesos y exigencia del programa: ocho criterios que suman 100 y 60 % de exigencia (60 puntos = nota 4,0).
Los no compensables son la propuesta del programa para este Gate. Si cambian, se cambian aqui y el
verificador no se toca.
"""
import os
from pathlib import Path

UMBRAL = 60
# El guion de la defensa y la presentacion viven fuera del repo
DEFENSA = Path(os.environ.get("DEFENSA_DIR", "../Vault/Notas/gate3-defensa"))

CRITERIOS = [
    {"id": "C1", "nombre": "Problema, requerimientos y arquitectura", "peso": 10, "fuentes": ["ficha"]},
    {"id": "C2", "nombre": "Funcionamiento end-to-end", "peso": 25, "fuentes": ["frio", "demo", "stack", "registro"]},
    {"id": "C3", "nombre": "Integracion IA, orquestacion y RAG", "peso": 15, "fuentes": ["recuperacion", "ia"]},
    {"id": "C4", "nombre": "Backend FastAPI y Docker", "peso": 15, "fuentes": ["servicio", "api_md", "stack"]},
    {"id": "C5", "nombre": "QA, pruebas y evaluacion de calidad", "peso": 10, "fuentes": ["pytest"]},
    {"id": "C6", "nombre": "Seguridad, riesgos y trazabilidad", "peso": 10, "fuentes": ["secretos", "registro"]},
    {"id": "C7", "nombre": "Documentacion tecnica", "peso": 5, "fuentes": ["readme", "transferencia", "api_md"]},
    {"id": "C8", "nombre": "Demo y defensa tecnica", "peso": 10, "fuentes": ["guion", "demo", "respaldo"]},
]

NO_COMPENSABLES = [
    {"id": "NC-1", "nombre": "La solucion se ejecuta de punta a punta en el entorno contenerizado",
     "fuentes": ["frio", "demo", "stack"]},
    {"id": "NC-2", "nombre": "El servicio expone endpoints funcionales y validados", "fuentes": ["servicio"]},
    {"id": "NC-3", "nombre": "La demo se ejecuta en vivo sobre la solucion construida, no sobre material grabado",
     "fuentes": [], "evaluador": "Que la demostracion corra en vivo, en la defensa."},
    {"id": "NC-4", "nombre": "Sin credenciales ni datos reales en el repositorio ni en el corpus",
     "fuentes": ["secretos"],
     "evaluador": "data/muestra/ versiona 1 hora real y publica del DTPM (11-12-2026) con patentes en hash "
                  "(SEC-3, SEC-4); corpus/ solo tiene documentacion. Confirmar que la muestra es aceptable."},
]

ENTREGABLES = [
    ("Codigo y contenedor", ["Dockerfile", "compose.yaml", "src/servicio/main.py", "src/interfaz/main.py"]),
    ("README tecnico", ["README.md"]),
    ("Matrices de prueba y riesgo", ["docs/matriz_pruebas.md", "docs/limitaciones_y_riesgos.md"]),
    ("Demo en vivo", ["scripts/ensayo_demo.py", "docs/demo_respaldo.md"]),
    ("Presentacion ejecutiva", [str(DEFENSA / "defensa.md")]),
]
