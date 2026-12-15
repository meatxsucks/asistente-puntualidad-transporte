"""Logs JSON por etapa con trace_id (RNF-02). Adaptado de Accenture_IA/src/observabilidad/logging_rag.py.

Solo largos, conteos, codigos de servicio, latencias, tokens y costo: nunca el texto de la pregunta,
documentos, respuestas crudas del modelo ni patentes.
"""
import json
import logging
import sys
import time
from contextlib import contextmanager
from contextvars import ContextVar

trace_id = ContextVar("trace_id", default="-")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"), "nivel": record.levelname,
                           "trace_id": trace_id.get(), "evento": record.getMessage(),
                           **getattr(record, "campos", {})}, ensure_ascii=False)


log = logging.getLogger("servicio")
log.setLevel(logging.INFO)
_salida = logging.StreamHandler(sys.stdout)
_salida.setFormatter(JsonFormatter())
log.handlers = [_salida]
log.propagate = False


def evento(nombre, **campos):
    log.info(nombre, extra={"campos": campos})


@contextmanager
def medir(nombre, **campos):
    """Registra la etapa con su latencia; el bloque puede agregar campos al dict que recibe."""
    inicio = time.perf_counter()
    extra = dict(campos)
    try:
        yield extra
    finally:
        evento(nombre, latencia_ms=round((time.perf_counter() - inicio) * 1000, 1), **extra)
