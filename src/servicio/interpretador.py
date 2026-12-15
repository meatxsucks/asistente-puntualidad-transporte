"""Capa 2: interpretador. Pasa la pregunta a {servicios, sentido, franja, metrica} validado (D-09).

SimuladoModelo es determinista y sin red (D-07); RealModelo (Fase 5) implementa la misma interfaz.
"""
import re

from servicio.esquemas import Interpretacion
from servicio.filtro import normalizar

FRANJAS_TEXTO = [  # (patron en la pregunta normalizada, franja laboral del Anexo 3)
    (r"punta (de la )?manana|hora punta manana", "PMA"),
    (r"punta (de la )?tarde|hora punta tarde", "PTA1"),
    (r"medio ?dia|mediodia|almuerzo", "PMD"),
    (r"\bnoche\b|nocturn", "NOC"),
    (r"madrugada", "TNOC"),
]
FRANJA_EXPLICITA = re.compile(r"\b(prenoc[12]|noc|tnoc|pma|tpma|fpma|pmd|fpta|pta[12]|fpnoc)\b")
CODIGO = re.compile(r"\b(?:servicio|recorrido|bus|micro|linea|el|del|al|y|vs)\s+([a-z]{0,3}\d{1,4}[a-z]?)\b")
SENTIDOS = [(r"\bida\b", "I"), (r"\b(regreso|vuelta|retorno)\b", "R")]


class SimuladoModelo:
    nombre = "simulado"

    def interpretar(self, pregunta):
        t = normalizar(pregunta)
        servicios = list(dict.fromkeys(c.upper() for c in CODIGO.findall(t)))[:2]
        sentido = next((s for p, s in SENTIDOS if re.search(p, t)), None)
        explicita = FRANJA_EXPLICITA.search(t)
        franja = explicita.group(1).upper() if explicita else next((f for p, f in FRANJAS_TEXTO if re.search(p, t)), None)
        if len(servicios) == 2 or re.search(r"\bcompar|\bvs\b|versus", t):
            metrica = "comparar" if len(servicios) == 2 else None
        elif servicios and re.search(r"alerta|incidenc|sin transmision", t):
            metrica = "alertas"
        elif servicios:
            metrica = "cumplimiento"
        else:
            metrica = "metodo"  # sin servicio: se intenta responder con el corpus
        return {"servicios": servicios, "sentido": sentido, "franja": franja, "metrica": metrica}


def interpretar(modelo, pregunta):
    """Valida la salida del modelo; None si no cumple el contrato."""
    try:
        return Interpretacion.model_validate(modelo.interpretar(pregunta))
    except ValueError:
        return None
