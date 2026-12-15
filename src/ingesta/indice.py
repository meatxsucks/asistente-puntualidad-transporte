"""Indice invertido de palabras clave sobre corpus/*.md (D-06).

Cada seccion '## Titulo' de cada archivo es un documento con id 'archivo.md#titulo'.
El indice se guarda como JSON ordenado, asi que su huella sha256[:12] solo cambia si cambia el corpus.
"""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

VACIAS = {
    "the", "and", "una", "uno", "unos", "unas", "los", "las", "del", "con", "por", "para",
    "que", "como", "mas", "sus", "esta", "este", "estos", "estas", "son", "hay", "cada",
    "entre", "sin", "sobre", "cuando", "donde", "tiene", "ser", "fue", "pero", "ese", "esa",
}


def tokens(texto):
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return [t for t in re.findall(r"[a-z0-9_]{3,}", sin_tildes) if t not in VACIAS]


def slug(titulo):
    return "-".join(tokens(titulo)) or "inicio"


def construir(carpeta):
    secciones, indice = {}, {}
    for archivo in sorted(Path(carpeta).glob("*.md")):
        for bloque in re.split(r"(?m)^## ", archivo.read_text(encoding="utf-8"))[1:]:
            titulo, _, cuerpo = bloque.partition("\n")
            doc = f"{archivo.name}#{slug(titulo)}"
            secciones[doc] = titulo.strip()
            for t in tokens(titulo + " " + cuerpo):
                indice.setdefault(t, {}).setdefault(doc, 0)
                indice[t][doc] += 1
    return {"secciones": secciones, "indice": indice}


def guardar(indice, ruta):
    """Escribe el JSON ordenado y devuelve su huella sha256[:12]."""
    texto = json.dumps(indice, ensure_ascii=False, sort_keys=True, indent=1)
    Path(ruta).write_text(texto, encoding="utf-8")
    return hashlib.sha256(texto.encode()).hexdigest()[:12]
