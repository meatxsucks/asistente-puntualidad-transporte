"""Normalizacion de codigos de servicio.

Las fuentes escriben el mismo servicio de formas distintas:
- posiciones: servicio "T203c1" y codigo_b "T203 C1 00R";
- catalogo: CODIGO_RUTA "T203 C1 00R" y CODIGO_MTT "203c";
- programa de operacion: Codigo TS 506 (entero) o "203c", sentido "Ida"/"Ret".
"""
import re

RUTA = re.compile(r"^(?P<servicio>T\w*?)(?P<variante>\d\d)(?P<sentido>[IR])$")
SENTIDOS = {"I": "I", "R": "R", "IDA": "I", "RET": "R", "REGRESO": "R"}


def normalizar(codigo):
    """Quita espacios y pasa a mayusculas: 'T203 c1' -> 'T203C1'. None queda None."""
    if codigo is None:
        return None
    if isinstance(codigo, float) and codigo.is_integer():
        codigo = int(codigo)
    return re.sub(r"\s+", "", str(codigo)).upper() or None


def separar_ruta(codigo_ruta):
    """'T203 C1 00R' -> ('T203C1', '00', 'R'). Devuelve None si no tiene forma de ruta."""
    m = RUTA.match(normalizar(codigo_ruta) or "")
    if not m:
        return None
    return m.group("servicio"), m.group("variante"), m.group("sentido")


def sentido(valor):
    """'Ida' / 'I' / 'Ret' / 'R' -> 'I' o 'R'. None si no se reconoce."""
    return SENTIDOS.get(normalizar(valor) or "")
