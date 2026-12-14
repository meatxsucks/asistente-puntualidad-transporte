import json
import logging
import time

import pytest
from fastapi.testclient import TestClient

from casos import VALIDOS
from ingesta.reconstruir import reconstruir
from servicio.main import app
from servicio.observabilidad import JsonFormatter, log


class Captura(logging.Handler):
    def __init__(self):
        super().__init__()
        self.setFormatter(JsonFormatter())
        self.lineas = []

    def emit(self, record):
        self.lineas.append(self.format(record))


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    """Las 10 preguntas validas de casos.py con el modelo simulado: (latencias en s, lineas de log)."""
    db = tmp_path_factory.mktemp("obs") / "p.db"
    reconstruir("fixtures", db, db.with_suffix(".json"), 5)
    captura = Captura()
    log.addHandler(captura)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DB_PATH", str(db))
        mp.setenv("MODELO", "simulado")
        cliente = TestClient(app)
        latencias = []
        for caso in VALIDOS:
            inicio = time.perf_counter()
            assert cliente.post("/consultas", json=caso["json"]).status_code == 200
            latencias.append(time.perf_counter() - inicio)
    log.removeHandler(captura)
    return latencias, captura.lineas


def test_9_de_10_responden_en_menos_de_1_s(corrida):  # CA-09
    assert sum(t < 1 for t in corrida[0]) >= 9


def test_los_logs_no_traen_preguntas_ni_patentes(corrida):  # CA-10
    texto = "\n".join(corrida[1])
    for caso in VALIDOS:
        assert caso["json"]["pregunta"] not in texto
    assert "TEST0" not in texto and "TEST1" not in texto
    assert "punta mañana" not in texto and "weather" not in texto


def test_cada_consulta_deja_sus_etapas_con_el_mismo_trace_id(corrida):
    eventos = [json.loads(linea) for linea in corrida[1]]
    por_traza = {}
    for e in eventos:
        por_traza.setdefault(e["trace_id"], []).append(e["evento"])
    assert len(por_traza) == len(VALIDOS)
    assert all(etapas[0] == "filtro" and etapas[-1] == "peticion" for etapas in por_traza.values())
    assert all("latencia_ms" in e for e in eventos)
