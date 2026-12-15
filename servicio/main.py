"""API del asistente de puntualidad (Fase 4).

    uvicorn servicio.main:app --port 8000
"""
import os
import time
import uuid
from typing import Annotated

from fastapi import FastAPI, Path, Query, Request

from analisis import herramientas as h
from servicio import consulta, datos
from servicio.errores import ErrorServicio, registrar
from servicio.esquemas import Consulta, Respuesta
from ingesta.colector import cargar_env
from servicio.interpretador import SimuladoModelo
from servicio.modelo_real import HUELLA_PROMPT, RealModelo
from servicio.observabilidad import evento, trace_id

app = FastAPI(title="Asistente de puntualidad del transporte", version="0.4.0",
              description="Cumplimiento de la frecuencia programada de los buses de Santiago (DTPM).")
registrar(app)
cargar_env(datos.RAIZ / ".env")  # sin mostrar nada; no pisa variables ya definidas


@app.middleware("http")
async def con_trace_id(request: Request, siguiente):
    trace_id.set(uuid.uuid4().hex[:16])
    inicio = time.perf_counter()
    respuesta = await siguiente(request)
    respuesta.headers["X-Trace-Id"] = trace_id.get()
    ruta = request.scope.get("route")
    evento("peticion", metodo=request.method, ruta=getattr(ruta, "path", "no_encontrada"),
           estado=respuesta.status_code, latencia_ms=round((time.perf_counter() - inicio) * 1000, 1))
    return respuesta


def modelo():
    """MODELO=simulado (por omision) o real. Sin clave del real: 503, nunca se cae al simulado (D-07)."""
    if os.environ.get("MODELO", "simulado") == "simulado":
        return SimuladoModelo()
    clave = os.environ.get("OPENROUTER_API_KEY")
    if not clave:
        raise ErrorServicio(503, "modelo_no_disponible", "El modelo real no esta disponible.")
    return RealModelo(clave)

Codigo = Annotated[str, Path(pattern=r"^[A-Za-z0-9]{1,10}$", description="Codigo de usuario (506, B03) o TS.",
                             examples=["506"])]
NO_ENCONTRADO = ErrorServicio(404, "no_encontrado", "No existe el recurso pedido.")


def _o_404(resultado):
    if resultado.get("codigo") == "no_encontrado":
        raise NO_ENCONTRADO  # mismo cuerpo para cualquier codigo inexistente (CA-05)
    return resultado


@app.get("/salud", tags=["sistema"])
def salud():
    real = os.environ.get("MODELO", "simulado") == "real"
    return {"estado": "ok", "base": "lista" if datos.ruta_db().is_file() else "sin construir",
            "modelo": ("real" if os.environ.get("OPENROUTER_API_KEY") else "real sin clave") if real else "simulado",
            "prompt": HUELLA_PROMPT}


@app.get("/servicios/{codigo}/cumplimiento", tags=["servicios"])
def cumplimiento(codigo: Codigo, franja: Annotated[str | None, Query(max_length=20, examples=["PMA"])] = None):
    with datos.conectar() as con:
        try:
            return _o_404(h.consultar_cumplimiento(con, codigo, franja))
        except ValueError:
            raise ErrorServicio(422, "entrada_invalida", "Franja desconocida para el dia de los datos.") from None


@app.get("/servicios", tags=["servicios"])
def servicios():
    """Para la interfaz: dia de los datos, franjas con datos y servicios con mas buses."""
    with datos.conectar() as con:
        return h.catalogo_interfaz(con)


@app.get("/servicios/{codigo}/linea", tags=["servicios"])
def linea(codigo: Codigo, franja: Annotated[str | None, Query(max_length=20, examples=["PTA1"])] = None):
    """Para la interfaz: horas de paso por el punto de control e intervalos contra el programado."""
    with datos.conectar() as con:
        try:
            return _o_404(h.linea_de_tiempo(con, codigo, franja))
        except ValueError:
            raise ErrorServicio(422, "entrada_invalida", "Franja desconocida para el dia de los datos.") from None


@app.get("/servicios/{codigo}/alertas", tags=["servicios"])
def alertas(codigo: Codigo):
    with datos.conectar() as con:
        return _o_404(h.listar_alertas(con, codigo))


@app.post("/consultas", response_model=Respuesta, tags=["consultas"])
def consultar(entrada: Consulta):
    return Respuesta(**consulta.responder(entrada.pregunta, modelo()), trace_id=trace_id.get())
