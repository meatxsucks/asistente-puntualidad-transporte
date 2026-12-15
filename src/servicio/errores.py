"""Formato unico de errores (D-08): {"codigo", "mensaje"} y "campos" en los 422. Adaptado del Bloque 36/38.

El mensaje nunca repite lo que envio el usuario.
"""
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("servicio")
CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}
MENSAJES = {404: "No existe el recurso pedido.", 405: "Metodo no permitido en esta ruta."}


class ErrorServicio(Exception):
    """Error con codigo estable: fuente_no_disponible, modelo_no_disponible, entrada_invalida..."""

    def __init__(self, estado, codigo, mensaje):
        super().__init__(mensaje)
        self.estado, self.codigo, self.mensaje = estado, codigo, mensaje


def error(estado, codigo, mensaje, **extra):
    return JSONResponse(status_code=estado, content={"codigo": codigo, "mensaje": mensaje, **extra})


async def entrada_invalida(request, exc):
    campos = [{"campo": ".".join(p for p in e["loc"][1:] if isinstance(p, str)) or "cuerpo", "problema": e["msg"]}
              for e in exc.errors()]
    return error(422, "entrada_invalida", "La peticion no cumple el formato esperado.", campos=campos)


async def error_http(request, exc):
    return error(exc.status_code, CODIGOS.get(exc.status_code, f"http_{exc.status_code}"),
                 MENSAJES.get(exc.status_code, "Error en la peticion."))


async def error_servicio(request, exc):
    return error(exc.estado, exc.codigo, exc.mensaje)


async def error_interno(request, exc):
    log.error("error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error(500, "error_interno", "Ocurrio un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(ErrorServicio, error_servicio)
    app.add_exception_handler(Exception, error_interno)
