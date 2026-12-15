"""Acceso de solo lectura a data/puntualidad.db. Sin base, 503 fuente_no_disponible (no se inventan datos)."""
import os
import sqlite3
from pathlib import Path

from servicio.errores import ErrorServicio

RAIZ = Path(__file__).resolve().parents[2]  # src/<paquete>/<modulo>.py


def ruta_db():
    return Path(os.environ.get("DB_PATH", RAIZ / "data" / "puntualidad.db"))


def conectar():
    ruta = ruta_db()
    if not ruta.is_file():
        raise ErrorServicio(503, "fuente_no_disponible",
                            "La base de datos no esta construida: corre python -m ingesta.reconstruir.")
    return sqlite3.connect(f"file:{ruta}?mode=ro", uri=True, check_same_thread=False)
