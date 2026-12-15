"""Busca credenciales y patentes en claro en lo que esta versionado en git.

Uso:
    python scripts/buscar_secretos.py
Se ejecuta desde la raiz del repositorio. Nunca imprime un valor: solo archivo, linea y tipo.
"""
import gzip
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

VARIABLES = ("DTSM_USER", "DTSM_PASSWORD", "OPENROUTER_API_KEY", "GEMINI_API_KEY")
CLAVES = [
    re.compile(r"sk-or-v1-[0-9a-f]{20,}"),  # OpenRouter
    re.compile(r"AIza[0-9A-Za-z_-]{30,}"),  # Google
    re.compile(r"\bBasic [A-Za-z0-9+/]{16,}={0,2}"),  # cabecera HTTP Basic armada
]
# VAR=valor con valor real; VAR= vacio y VAR=${VAR} son plantillas
ASIGNACION = re.compile(rf"\b(?:{'|'.join(VARIABLES)})\s*=\s*['\"]?(?![$'\"\s])[^\s'\"#]{{4,}}")
PATENTE = re.compile(r"\b(?:[A-Z]{4}\d{2}|[A-Z]{2}\d{4})\b")  # formatos chilenos, sin espacio
HASH = re.compile(r"^[0-9a-f]{10}$")
BINARIOS = (".gz", ".png", ".xlsx", ".db")
LOCALES = (".env", "data/raw/", "data/*.db", "data/indice.json")


def versionados():
    salida = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout
    return [Path(r) for r in salida.splitlines()]


def en_texto(texto):
    """[(linea, tipo)] de las claves y asignaciones de secretos de un texto."""
    hallazgos = []
    for n, linea in enumerate(texto.splitlines(), start=1):
        if any(p.search(linea) for p in CLAVES):
            hallazgos.append((n, "clave"))
        if ASIGNACION.search(linea):
            hallazgos.append((n, "valor de secreto"))
    return hallazgos


def env_fuera(archivos):
    ignorado = ".env" in Path(".gitignore").read_text(encoding="utf-8").split()
    if Path(".env") in archivos or not ignorado:
        return False, ".env esta versionado o falta en .gitignore"
    return True, ".env en .gitignore y fuera de git"


def sin_claves(archivos):
    problemas, revisados = [], 0
    for ruta in archivos:
        if ruta.suffix in BINARIOS or not ruta.is_file():
            continue
        revisados += 1
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        problemas += [f"{ruta}:{n} {tipo}" for n, tipo in en_texto(texto)]
    if not revisados:
        return False, "no hay archivos de texto que revisar"
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{revisados} archivos de texto sin claves ni valores de secreto"


def fotos(archivos, tipo):
    return [r for r in archivos if r.name.startswith(tipo) and r.suffix == ".gz"]


def patentes_de_posiciones(archivos):
    total = malas = 0
    for ruta in fotos(archivos, "posiciones"):
        for bus in json.load(gzip.open(ruta)).get("posiciones", []):
            for i, valor in enumerate(bus.split(";")):
                if i % 12 == 1 and valor.strip():  # campo 2 de cada lectura de 12 campos
                    total += 1
                    malas += not HASH.match(valor)
    if not total:
        return False, "no hay patentes de posiciones que revisar"
    if malas:
        return False, f"{malas} de {total} patentes de posiciones sin hash"
    return True, f"{total} patentes de posiciones, todas en hash"


def patentes_de_alertas(archivos):
    total = malas = en_claro = 0
    for ruta in fotos(archivos, "alertas"):
        for registro in json.load(gzip.open(ruta)).get("registros", []):
            for campo, valor in registro.items():
                if not isinstance(valor, str):
                    continue
                if campo == "patente":
                    total += 1
                    malas += bool(valor) and not HASH.match(valor)
                elif PATENTE.search(valor):
                    en_claro += 1
    if not total:
        return False, "no hay alertas que revisar"
    if malas or en_claro:
        return False, f"{malas} patentes sin hash y {en_claro} textos con forma de patente"
    return True, f"{total} alertas, patentes en hash y ningun texto con forma de patente"


def datos_locales_fuera(archivos):
    ignorados = Path(".gitignore").read_text(encoding="utf-8").split()
    faltan = [d for d in LOCALES if d not in ignorados]
    dentro = [str(r) for r in archivos if str(r).startswith("data/raw/") or r.suffix == ".db"]
    if faltan or dentro:
        return False, f"fuera de .gitignore: {faltan}; versionados: {dentro[:3]}"
    return True, "fotos del colector, base e indice fuera de git"


def main():
    archivos = versionados()
    comprobaciones = [
        ("SEC-1", ".env fuera de git", env_fuera(archivos)),
        ("SEC-2", "sin claves", sin_claves(archivos)),
        ("SEC-3", "patentes de posiciones", patentes_de_posiciones(archivos)),
        ("SEC-4", "patentes de alertas", patentes_de_alertas(archivos)),
        ("SEC-5", "datos locales fuera de git", datos_locales_fuera(archivos)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 90, subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
