"""Verifica el stack de Docker de punta a punta (STK-1..7, formato del Bloque 38). Uso: python scripts/verificar_stack.py"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))  # casos.py

import httpx2

from casos import INVALIDOS, INYECCIONES, SIN_INFO, ejecutar_caso, _pregunta

# Los VALIDOS de casos.py suponen los datos de prueba; el stack corre con datos reales, asi que aqui se verifica
# lo que no depende de las cifras del dia: que el servicio responda con fuentes, el metodo y lo que no existe.
REALES = [
    {"id": "R-01", **_pregunta("¿Cuál es el cumplimiento del 506 de ida en la punta tarde?"), "estado": 200, "contiene": "Servicio 506"},
    {"id": "R-02", **_pregunta("¿Cómo se calcula el indicador de cumplimiento?"), "estado": 200, "contiene": "metodo.md#indicador-cumplimiento"},
    {"id": "R-03", **_pregunta("¿Cumple el XYZ999 en la punta tarde?"), "estado": 200, "contiene": SIN_INFO},
]
CASOS = REALES + INYECCIONES + INVALIDOS

API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
PREGUNTA = "¿Cuál es el cumplimiento del 506 de ida en la punta tarde?"


def compose(*args):
    r = subprocess.run(
        ["docker", "compose", *args], capture_output=True, text=True
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def configuracion_valida():
    codigo, texto = compose("config", "--quiet")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "compose.yaml es valido"


def arranca():
    codigo, texto = compose(
        "up", "-d", "--build", "--wait", "--wait-timeout", "300"
    )
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "docker compose up --wait termino sin errores"


def servicios_sanos():
    _, texto = compose("ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln]
    estados = {f["Service"]: f["Health"] or f["State"] for f in filas}
    ok = bool(estados) and set(estados.values()) == {"healthy"}
    return ok, f"servicios: {estados}"


def api_responde():
    r = httpx2.get(API + "/salud", timeout=5)
    return r.status_code == 200, f"GET {API}/salud -> {r.json()}"


def interfaz_llega_a_api():
    r = httpx2.get(
        INTERFAZ + "/preguntar", params={"texto": PREGUNTA}, timeout=30
    )
    ok = r.status_code == 200 and "fuentes" in r.json()
    return ok, f"estado {r.status_code}: {r.text[:60]}"


def casos_pasan():
    with httpx2.Client(base_url=API, timeout=30) as cliente:
        resultados = [ejecutar_caso(cliente, c) for c in CASOS]
    bien = sum(1 for ok, _, _ in resultados if ok)
    return bien == len(CASOS), f"{bien} de {len(CASOS)} casos en la API"


def baja_limpia():
    compose("down")
    _, restantes = compose("ps", "-q")
    return restantes == "", "no queda ningun contenedor del proyecto"


COMPROBACIONES = [
    ("STK-1", "compose.yaml valido", configuracion_valida),
    ("STK-2", "los servicios arrancan", arranca),
    ("STK-3", "todos los servicios sanos", servicios_sanos),
    ("STK-4", "la API responde", api_responde),
    ("STK-5", "la interfaz llega a la API", interfaz_llega_a_api),
    ("STK-6", "la tabla de casos pasa", casos_pasan),
    ("STK-7", "se apaga sin dejar restos", baja_limpia),
]


def ejecutar():
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i <= 1 and not ok:
                break
    finally:
        compose("down")
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)