"""Sigue el README en un clon limpio, sin tu entorno ni tus claves.

Uso:
    python scripts/probar_en_frio.py
Se ejecuta desde la raiz del repositorio. Solo ve lo que esta en git: guarda los cambios antes.
Instala con los comandos de "Puesta en marcha", corre las pruebas, arma la base con la muestra versionada,
arranca la API con el comando de la seccion API y hace una consulta.
"""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.request
from pathlib import Path

PUERTO = 8102
PREGUNTA = "¿Cuál es el cumplimiento del 201 de ida en la franja PRENOC1?"  # la muestra es del 11-12 de madrugada
CLAVES = ("OPENROUTER_API_KEY", "GEMINI_API_KEY", "DTSM_USER", "DTSM_PASSWORD", "DTPM_DIR", "RAW_DIR")


def comandos(texto, seccion):
    cuerpo = re.search(rf"^## {seccion}.*?\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    bloque = re.search(r"```bash\n(.*?)```", cuerpo.group(1), re.S) if cuerpo else None
    lineas = [l.split("  #")[0].strip() for l in bloque.group(1).splitlines()] if bloque else []
    return [l for l in lineas if l and not l.startswith("#")]


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(orden, shell=True, cwd=carpeta, env=entorno, capture_output=True, text=True, timeout=600)
    salida = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode, salida[-1] if salida else ""


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


def pedir(ruta, cuerpo=None):
    pedido = urllib.request.Request(f"http://127.0.0.1:{PUERTO}{ruta}", method="POST" if cuerpo else "GET",
                                    data=json.dumps(cuerpo).encode() if cuerpo else None,
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=10) as r:
        return json.loads(r.read())


def esperar_salud():
    for _ in range(40):
        try:
            return pedir("/salud")
        except OSError:
            time.sleep(0.5)
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append((id_, nombre, ok, evidencia))
    return ok


def recorrido(resultados, tmp):
    raiz = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
    clon = Path(tmp) / "proyecto"
    r = subprocess.run(["git", "clone", "--quiet", raiz, str(clon)], capture_output=True, text=True)
    archivos = subprocess.run(["git", "ls-files"], cwd=clon, capture_output=True, text=True).stdout.split()
    if not paso(resultados, "FRIO-1", "clon limpio", r.returncode == 0 and bool(archivos),
                f"{len(archivos)} archivos llegan desde git"):
        return
    readme = clon / "README.md"
    texto = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    entorno = {k: v for k, v in os.environ.items() if k not in CLAVES and k not in ("VIRTUAL_ENV", "PYTHONPATH")}
    entorno["PATH"] = f"{clon / 'venv' / 'bin'}{os.pathsep}{entorno['PATH']}"
    entorno["MODELO"] = "simulado"  # quien clona no tiene la clave del modelo
    instalacion = [l for l in comandos(texto, "Puesta en marcha") if not l.startswith("source")]
    if not instalacion:
        paso(resultados, "FRIO-2", "instalacion", False, "el README no trae comandos de instalacion")
        return
    for orden in instalacion:
        codigo, ultima = ejecutar(orden, clon, entorno)
        if codigo != 0:
            paso(resultados, "FRIO-2", "instalacion", False, f"{orden!r} termina con {codigo}: {ultima}")
            return
    paso(resultados, "FRIO-2", "instalacion", True, f"{len(instalacion)} comandos del README terminaron bien")
    codigo, ultima = ejecutar("python -m pytest -q", clon, entorno)
    paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)
    base = [l for l in comandos(texto, "Construir la base") if "--fuente muestra" in l]
    if not base:
        paso(resultados, "FRIO-4", "base", False, "el README no dice como armar la base con la muestra")
        return
    codigo, ultima = ejecutar(base[0], clon, entorno)
    if not paso(resultados, "FRIO-4", "base", codigo == 0, f"{base[0]!r} termina con {codigo}"):
        return
    arranque = [l for l in comandos(texto, "API") if l.startswith("uvicorn")]
    if not arranque:
        paso(resultados, "FRIO-5", "arranque", False, "el README no dice como arrancar la API")
        return
    if not puerto_libre():
        paso(resultados, "FRIO-5", "arranque", False, f"el puerto {PUERTO} esta ocupado")
        return
    orden = re.sub(r"--port \d+", f"--port {PUERTO}", arranque[0])
    servidor = subprocess.Popen("exec " + orden, shell=True, cwd=clon, env=entorno,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        salud = esperar_salud()
        if not paso(resultados, "FRIO-5", "arranque", bool(salud) and salud.get("base") == "lista",
                    f"/salud responde {salud}" if salud else "la API no respondio en 20 s"):
            return
        r = pedir("/consultas", {"pregunta": PREGUNTA})
        paso(resultados, "FRIO-6", "consulta", "metodo.md#indicador-cumplimiento" in r.get("fuentes", []),
             r.get("respuesta", "")[:80])
    finally:
        servidor.terminate()
        servidor.wait()


def main():
    resultados = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        recorrido(resultados, tmp)
    for id_, nombre, ok, evidencia in resultados:
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 90,
                            subsequent_indent="      "))
    cumplidas = sum(r[2] for r in resultados)
    print(f"\n{cumplidas} de 6 comprobaciones cumplidas")
    return 0 if cumplidas == 6 else 1


if __name__ == "__main__":
    sys.exit(main())
