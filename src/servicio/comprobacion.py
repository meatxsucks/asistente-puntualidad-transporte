"""Capa 5: comprobacion de salida (RNF-04). Toda cifra de la respuesta debe estar en los datos de las herramientas."""
import json
import re

NUMERO = re.compile(r"\d+(?:[.,]\d+)?")


def _numeros(texto):
    return {float(n.replace(",", ".")) for n in NUMERO.findall(texto)}


def cifras_respaldadas(respuesta, datos):
    if datos is None:
        return not NUMERO.search(respuesta)
    fuente = datos if isinstance(datos, str) else json.dumps(datos, ensure_ascii=False)
    return _numeros(respuesta) <= _numeros(fuente)
