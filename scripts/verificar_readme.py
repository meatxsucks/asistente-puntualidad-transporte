"""Verifica que el README este completo y que lo que cita exista en el proyecto.

Uso:
    python scripts/verificar_readme.py
Se ejecuta desde la raiz del repositorio.
"""
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import buscar_secretos

README = Path("README.md")
SECCIONES = ("Puesta en marcha", "Construir la base", "API", "Docker", "Pruebas", "Variables de entorno",
             "Estructura", "Datos")
# Rutas locales que el README nombra y que no estan en git por diseño
LOCALES = {".env", "data/raw", "data/raw/", "data/puntualidad.db", "data/indice.json", "probar_dtpm.ipynb", "./data"}
EXTENSIONES = (".py", ".md", ".yaml", ".txt", ".png", ".toml", ".sh", ".example")
RUTA_API = re.compile(r"`(GET|POST) (/[^`?\s]*)")


def secciones(texto):
    """{titulo de segundo nivel: cuerpo}."""
    partes = re.split(r"^## +(.+)$", texto, flags=re.M)
    return {partes[i].strip(): partes[i + 1] for i in range(1, len(partes), 2)}


def bloques_de_codigo(texto):
    return [l.split("#")[0].strip() for b in re.findall(r"```bash\n(.*?)```", texto, re.S) for l in b.splitlines()]


def secciones_presentes(texto):
    titulos = list(secciones(texto))
    faltan = [s for s in SECCIONES if not any(t.startswith(s) for t in titulos)]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    return True, f"{len(SECCIONES)} secciones requeridas presentes"


def variables(texto):
    tabla = next((c for t, c in secciones(texto).items() if t.startswith("Variables")), "")
    citadas = set(re.findall(r"^\| `([A-Z_]+)`(?:, `([A-Z_]+)`)?", tabla, re.M))
    citadas = {v for par in citadas for v in par if v}
    ejemplo = set(re.findall(r"^([A-Z_]+)=", Path(".env.example").read_text(encoding="utf-8"), re.M))
    codigo = "\n".join(p.read_text(encoding="utf-8") for p in
                       [*Path("src").rglob("*.py"), *Path("scripts").glob("*.py"), Path("compose.yaml")])
    problemas = [f"{v} de .env.example no esta en el README" for v in sorted(ejemplo - citadas)]
    problemas += [f"{v} no se usa en el codigo" for v in sorted(citadas) if v not in codigo]
    if not citadas:
        return False, "el README no tiene tabla de variables"
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(citadas)} variables, todas en .env.example o en el codigo"


def comandos_validos(texto):
    problemas, revisados = [], 0
    for linea in bloques_de_codigo(texto):
        for m in re.finditer(r"(?:python|bash) (scripts/\S+)", linea):
            revisados += 1
            if not Path(m.group(1)).is_file():
                problemas.append(f"no existe {m.group(1)}")
        for m in re.finditer(r"python -m ([a-z_]+)\.([a-z_]+)", linea):
            revisados += 1
            if not Path("src", m.group(1), m.group(2) + ".py").is_file():
                problemas.append(f"no existe el modulo {m.group(1)}.{m.group(2)}")
        for m in re.finditer(r"uvicorn ([a-z_]+)\.([a-z_]+):app", linea):
            revisados += 1
            if not Path("src", m.group(1), m.group(2) + ".py").is_file():
                problemas.append(f"no existe la app {m.group(1)}.{m.group(2)}")
    if not revisados:
        return False, "el README no trae comandos que revisar"
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{revisados} comandos apuntan a archivos que existen"


def candidatos(texto):
    citas = set(re.findall(r"`([^`\s{}]+)`", texto)) | set(re.findall(r"\]\(([^)#]+)\)", texto))
    raices = {p.name for p in Path(".").iterdir()}  # "deepseek/..." es un modelo, no una ruta
    return sorted(c for c in citas if not c.startswith(("/", "~", "http"))
                  and (c.lstrip("./").split("/")[0] in raices or c.endswith(EXTENSIONES)))


def rutas_validas(texto):
    faltan = []
    for c in candidatos(texto):
        if c in LOCALES:
            continue
        existe = Path(c).exists() or ("/" not in c and (any(Path("src").rglob(c)) or Path("scripts", c).exists()))
        if not existe:
            faltan.append(c)
    if faltan:
        return False, "no existe " + ", ".join(faltan)
    return True, f"{len(candidatos(texto))} rutas citadas existen o son locales declaradas"


def puertos(texto):
    compose = Path("compose.yaml").read_text(encoding="utf-8")
    reales = set(re.findall(r'"(\d+):\d+"', compose))
    docker = next((c for t, c in secciones(texto).items() if t.startswith("Docker")), "")
    citados = set(re.findall(r":(\d{4})\b", docker))
    if not citados:
        return False, "la seccion Docker no cita puertos"
    ajenos = sorted(citados - reales)
    if ajenos:
        return False, "compose.yaml no publica " + ", ".join(ajenos)
    return True, "puertos de Docker en compose.yaml: " + ", ".join(sorted(citados))


def rutas_de_la_api(texto):
    for v in ("OPENROUTER_API_KEY", "DTSM_USER", "DTSM_PASSWORD"):
        os.environ[v] = ""  # definidas y vacias: la app no toma valores del .env al importarse
    from servicio.main import app

    reales = {(m, r.path) for r in app.routes for m in getattr(r, "methods", ())}
    citadas = set(RUTA_API.findall(texto))
    if not citadas:
        return False, "el README no cita rutas de la API"
    faltan = sorted(f"{m} {r}" for m, r in citadas if (m, r) not in reales)
    if faltan:
        return False, "la API no tiene " + ", ".join(faltan)
    return True, f"{len(citadas)} rutas de la API existen"


def sin_secretos(texto):
    hallazgos = buscar_secretos.en_texto(texto)
    if hallazgos:
        return False, "; ".join(f"linea {n}: {tipo}" for n, tipo in hallazgos)
    return True, "ninguna clave ni valor de secreto"


def version_de_python(texto):
    imagen = re.search(r"FROM python:(\d+\.\d+)", Path("Dockerfile").read_text(encoding="utf-8")).group(1)
    citadas = set(re.findall(r"python(\d+\.\d+)", texto))
    if imagen not in citadas:
        return False, f"la imagen usa {imagen}; el README dice {', '.join(sorted(citadas)) or 'ninguna'}"
    return True, f"el README y la imagen coinciden: Python {imagen}"


def pruebas_ejecutan(texto):
    if "python -m pytest -q" not in texto:
        return False, "el README no dice como ejecutar las pruebas"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x"], capture_output=True, text=True)
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    if r.returncode != 0:
        return False, f"pytest termina con {r.returncode}: {ultima}"
    return True, f"el comando de pruebas del README termina bien: {ultima}"


def main():
    texto = README.read_text(encoding="utf-8")
    comprobaciones = [
        ("README-1", "secciones", secciones_presentes(texto)),
        ("README-2", "variables", variables(texto)),
        ("README-3", "comandos", comandos_validos(texto)),
        ("README-4", "rutas", rutas_validas(texto)),
        ("README-5", "puertos", puertos(texto)),
        ("README-6", "rutas de la API", rutas_de_la_api(texto)),
        ("README-7", "secretos", sin_secretos(texto)),
        ("README-8", "version de Python", version_de_python(texto)),
        ("README-9", "pruebas", pruebas_ejecutan(texto)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 90,
                            subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
