"""Registra una ejecucion del stack en docs/registro_ejecucion.md, con el commit del codigo que se ejecuto.

Uso, con el stack arriba (docker compose up -d --build --wait):
    python scripts/registrar_ejecucion.py
La zona entre marcas AUTO se regenera; las secciones manuales se conservan.
"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import verificar_stack as stack

REGISTRO = Path("docs/registro_ejecucion.md")
INICIO, FIN = "<!-- AUTO:INICIO -->", "<!-- AUTO:FIN -->"
# Todo lo que entra a la imagen o se ejecuta; docs/ queda fuera para que el registro no se invalide a si mismo
CODIGO = ["src", "scripts", "tests", "corpus", "prompts", "Dockerfile", "compose.yaml", "pyproject.toml",
          "requirements.txt", "requirements-dev.txt", ".dockerignore"]
PARTE_MANUAL = """## Qué se observó

(completar)

## Qué no se probó

(completar)

## Siguiente paso

(completar)
"""


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def commit_del_codigo():
    return git("log", "-1", "--format=%h", "--", *CODIGO)


def codigo_sin_guardar():
    return git("status", "--porcelain", "--", *CODIGO)


def imagenes():
    salida = subprocess.run(["docker", "compose", "images", "--format", "json"], capture_output=True, text=True).stdout
    filas = json.loads(salida or "[]")
    return ", ".join(f"{f['ContainerName'].split('-')[-2]} {f['Size']}" for f in filas) or "sin imagenes"


def pruebas():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True)
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    pasan = int(next(iter(re.findall(r"(\d+) passed", ultima)), 0))
    fallan = int(next(iter(re.findall(r"(\d+) failed", ultima)), 0))
    return pasan, fallan


def zona_automatica():
    _, sanos = stack.servicios_sanos()
    _, salud = stack.api_responde()
    ok_interfaz, _ = stack.interfaz_llega_a_api()
    _, casos = stack.casos_pasan()
    pasan, fallan = pruebas()
    return "\n".join([
        INICIO, "",
        f"- Fecha: {datetime.now():%Y-%m-%d %H:%M}",
        f"- Commit del código: {commit_del_codigo()}",
        f"- Imágenes: {imagenes()}",
        f"- {sanos[0].upper()}{sanos[1:]}",
        f"- Salud: {salud.split('-> ', 1)[1]}",
        f"- Interfaz hacia la API: {'responde con fuentes' if ok_interfaz else 'falla'}",
        f"- Casos: {casos.split(' casos')[0]} cumplidos",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan",
        "", FIN])


def armar(zona, previo):
    if INICIO in previo and FIN in previo:
        antes, resto = previo.split(INICIO, 1)
        return antes + zona + resto.split(FIN, 1)[1]
    return "# Registro de ejecución\n\nGenerado por `scripts/registrar_ejecucion.py` con el stack arriba.\n\n" \
        + zona + "\n\n" + PARTE_MANUAL


def main():
    if codigo_sin_guardar():
        print("hay cambios de codigo sin commit: guardalos antes de registrar")
        return 1
    if not stack.servicios_sanos()[0]:
        print("el stack no esta arriba: docker compose up -d --build --wait")
        return 1
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    REGISTRO.write_text(armar(zona_automatica(), previo), encoding="utf-8")
    print(f"escrito {REGISTRO} con el commit {commit_del_codigo()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
