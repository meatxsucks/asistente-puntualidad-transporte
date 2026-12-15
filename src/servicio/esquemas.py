"""Contratos de la API y entre capas (D-09)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    pregunta: str = Field(min_length=3, max_length=500, description="Pregunta, entre 3 y 500 caracteres.",
                          examples=["¿Cuál es el cumplimiento del 506 de ida en la punta mañana?"])


class Respuesta(BaseModel):
    respuesta: str
    fuentes: list[str] = Field(description="Secciones del corpus (archivo#seccion); vacia si no hay respuesta.")
    trace_id: str


class Interpretacion(BaseModel):
    """Salida del interpretador (capa 2). Si el modelo devuelve otra cosa, no valida y no se responde."""
    model_config = ConfigDict(extra="forbid")
    servicios: list[str] = Field(default_factory=list, max_length=2)
    sentido: Literal["I", "R"] | None = None
    franja: str | None = None
    metrica: Literal["cumplimiento", "alertas", "comparar", "metodo"] | None = None
