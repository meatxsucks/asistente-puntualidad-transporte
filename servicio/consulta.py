"""Orquesta las 5 capas de POST /consultas (D-09)."""
from servicio import agente, comprobacion, filtro, interpretador


def responder(pregunta, modelo):
    if filtro.es_inyeccion(pregunta):  # capa 1
        return {"respuesta": filtro.RECHAZO, "fuentes": []}
    interpretacion = interpretador.interpretar(modelo, pregunta)  # capa 2
    if interpretacion is None or interpretacion.metrica is None:
        return {"respuesta": agente.SIN_INFO, "fuentes": []}
    respuesta, fuentes, datos = agente.responder(interpretacion, pregunta)  # capas 3 y 4
    if not comprobacion.cifras_respaldadas(respuesta, datos):  # capa 5
        return {"respuesta": agente.SIN_INFO, "fuentes": []}
    return {"respuesta": respuesta, "fuentes": fuentes}
