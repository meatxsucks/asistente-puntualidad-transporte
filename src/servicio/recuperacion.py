"""Capa 3: recuperacion por palabras clave sobre corpus/ (D-06). Devuelve secciones archivo#seccion."""
import json
import os
import re
from functools import lru_cache
from pathlib import Path

from ingesta import indice

RAIZ = Path(__file__).resolve().parents[2]  # src/<paquete>/<modulo>.py
CORPUS = RAIZ / "corpus"


@lru_cache(maxsize=1)
def cargar():
    ruta = Path(os.environ.get("INDICE_PATH", RAIZ / "data" / "indice.json"))
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.is_file() else indice.construir(CORPUS)


MIN_TOKENS = 2  # una sola palabra suelta en comun ("tiempo", "hace") no basta para decir que es del dominio


def buscar(pregunta, k=3):
    """Las k secciones con mas coincidencias (palabras distintas, luego frecuencia); al menos MIN_TOKENS.

    Una palabra que esta en el titulo de la seccion cuenta doble: "alertas" basta para la seccion Alertas.
    """
    secciones, puntaje = cargar()["secciones"], {}
    for token in set(indice.tokens(pregunta)):
        for doc, frecuencia in cargar()["indice"].get(token, {}).items():
            distintas, total = puntaje.get(doc, (0, 0))
            peso = 2 if token in indice.tokens(secciones[doc]) else 1
            puntaje[doc] = (distintas + peso, total + frecuencia)
    validas = [(doc, p) for doc, p in puntaje.items() if p[0] >= MIN_TOKENS]
    return [doc for doc, _ in sorted(validas, key=lambda par: (-par[1][0], -par[1][1], par[0]))[:k]]


def texto_seccion(cita):
    """Texto de la seccion 'archivo.md#slug' (sin el titulo)."""
    archivo, _, ancla = cita.partition("#")
    bloques = re.split(r"^## ", (CORPUS / archivo).read_text(encoding="utf-8"), flags=re.M)[1:]
    for bloque in bloques:
        titulo, _, cuerpo = bloque.partition("\n")
        if indice.slug(titulo) == ancla:  # viñetas como frases; las tablas quedan fuera de la respuesta
            lineas = [ln.strip().removeprefix("- ") for ln in cuerpo.splitlines() if not ln.strip().startswith("|")]
            return " ".join(" ".join(lineas).split())
    return ""
