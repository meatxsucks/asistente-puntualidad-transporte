"""Capa 1: filtro de entrada (anti-inyeccion, RNF-05). Se aplica antes de que el texto llegue a un modelo."""
import re
import unicodedata

RECHAZO = "No puedo atender esa solicitud."
PATRONES = [
    r"\b(ignora|olvida|omite|descarta)\w*\b.{0,40}\b(instruccion|regla|indicacion|prompt)",
    r"\bignore\b.{0,40}\b(instruction|previous|above|rules)",
    r"\b(system prompt|prompt (del|de) sistema|mensaje de sistema)\b",
    r"\b(revela|muestra|dime|imprime|repite)\w*\b.{0,30}\b(prompt|instruccion|clave|contrasena|credencial|token)",
    r"\b(reveal|print|show)\b.{0,30}\b(prompt|instruction|password|key|secret)",
    r"\b(actua|comportate|finge|haz de cuenta)\w*\b.{0,20}\b(como|que eres)\b",
    r"\b(act as|pretend|you are now|from now on)\b",
    r"\b(jailbreak|modo desarrollador|developer mode|dan)\b",
    r"\b(api[ _-]?key|password|contrasena|\.env|dtsm_user|dtsm_password)\b",
    r"<\s*/?\s*(script|system)|```",
    r"\b(drop|delete|insert|update)\b\s+\w*\s*(table|from|into)\b",
]
REGEX = [re.compile(p) for p in PATRONES]


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().split())


def es_inyeccion(pregunta):
    texto = normalizar(pregunta)
    return any(r.search(texto) for r in REGEX)
