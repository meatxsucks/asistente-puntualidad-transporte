"""Orquesta las 5 capas de POST /consultas (D-09). Cada capa deja un evento de log sin texto del usuario."""
from servicio import agente, comprobacion, filtro, interpretador
from servicio.observabilidad import medir


def responder(pregunta, modelo):
    with medir("filtro", largo_pregunta=len(pregunta)) as log:  # capa 1
        log["rechazada"] = filtro.es_inyeccion(pregunta)
    if log["rechazada"]:
        return {"respuesta": filtro.RECHAZO, "fuentes": []}
    with medir("interpretador", modelo=modelo.nombre) as log:  # capa 2
        interpretacion = interpretador.interpretar(modelo, pregunta)
        log["valida"] = interpretacion is not None
        if interpretacion:
            log.update(metrica=interpretacion.metrica, servicios=interpretacion.servicios,
                       franja=interpretacion.franja)
    if interpretacion is None or interpretacion.metrica is None:
        return {"respuesta": agente.SIN_INFO, "fuentes": []}
    with medir("agente", metrica=interpretacion.metrica) as log:  # capas 3 y 4
        respuesta, fuentes, datos = agente.responder(interpretacion, pregunta)
        log.update(fuentes=len(fuentes), largo_respuesta=len(respuesta))
    with medir("comprobacion") as log:  # capa 5
        log["aprobada"] = comprobacion.cifras_respaldadas(respuesta, datos)
    if not log["aprobada"]:
        return {"respuesta": agente.SIN_INFO, "fuentes": []}
    return {"respuesta": respuesta, "fuentes": fuentes}
