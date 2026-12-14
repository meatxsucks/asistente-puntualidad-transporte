"""API del asistente de puntualidad (Fase 4).

    uvicorn servicio.main:app --port 8000
"""
from typing import Annotated

from fastapi import FastAPI, Path, Query

from analisis import herramientas as h
from servicio import datos
from servicio.errores import ErrorServicio, registrar

app = FastAPI(title="Asistente de puntualidad del transporte", version="0.4.0",
              description="Cumplimiento de la frecuencia programada de los buses de Santiago (DTPM).")
registrar(app)

Codigo = Annotated[str, Path(pattern=r"^[A-Za-z0-9]{1,10}$", description="Codigo de usuario (506, B03) o TS.",
                             examples=["506"])]
NO_ENCONTRADO = ErrorServicio(404, "no_encontrado", "No existe el recurso pedido.")


def _o_404(resultado):
    if resultado.get("codigo") == "no_encontrado":
        raise NO_ENCONTRADO  # mismo cuerpo para cualquier codigo inexistente (CA-05)
    return resultado


@app.get("/salud", tags=["sistema"])
def salud():
    return {"estado": "ok", "base": "lista" if datos.ruta_db().is_file() else "sin construir"}


@app.get("/servicios/{codigo}/cumplimiento", tags=["servicios"])
def cumplimiento(codigo: Codigo, franja: Annotated[str | None, Query(max_length=20, examples=["PMA"])] = None):
    with datos.conectar() as con:
        try:
            return _o_404(h.consultar_cumplimiento(con, codigo, franja))
        except ValueError:
            raise ErrorServicio(422, "entrada_invalida", "Franja desconocida para el dia de los datos.") from None


@app.get("/servicios/{codigo}/alertas", tags=["servicios"])
def alertas(codigo: Codigo):
    with datos.conectar() as con:
        return _o_404(h.listar_alertas(con, codigo))
