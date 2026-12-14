import pytest
from fastapi.testclient import TestClient

from casos import CASOS, SIN_INFO, VALIDOS, ejecutar_caso
from ingesta import indice
from ingesta.reconstruir import reconstruir
from servicio import agente, comprobacion
from servicio.main import app


@pytest.fixture(scope="module")
def cliente(tmp_path_factory):
    db = tmp_path_factory.mktemp("consultas") / "p.db"
    reconstruir("fixtures", db, db.with_suffix(".json"), 5)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DB_PATH", str(db))
        mp.setenv("MODELO", "simulado")
        yield TestClient(app)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_casos(cliente, caso):  # V: CA-01/03/06, J: CA-13, I: CA-05
    ok, estado, texto = ejecutar_caso(cliente, caso)
    assert ok, (estado, texto)


def test_respuesta_trae_trace_id_y_fuentes_del_corpus(cliente):  # CA-01, CA-02
    r = cliente.post("/consultas", json=VALIDOS[0]["json"])
    cuerpo = r.json()
    assert set(cuerpo) == {"respuesta", "fuentes", "trace_id"} and cuerpo["trace_id"] == r.headers["X-Trace-Id"]
    secciones = indice.construir("corpus")["secciones"]
    assert cuerpo["fuentes"] and all(f in secciones for f in cuerpo["fuentes"])


def test_fuera_de_dominio_va_sin_fuentes(cliente):  # CA-03
    assert cliente.post("/consultas", json={"pregunta": "What is the weather today?"}).json()["fuentes"] == []


def test_cifra_inventada_se_reemplaza(cliente, monkeypatch):  # CA-12
    original = agente.responder

    def inventa(interpretacion, pregunta):
        texto, fuentes, datos = original(interpretacion, pregunta)
        return texto + " Cumple en 99.9 % de los casos.", fuentes, datos
    monkeypatch.setattr(agente, "responder", inventa)
    cuerpo = cliente.post("/consultas", json=VALIDOS[0]["json"]).json()
    assert cuerpo == {**cuerpo, "respuesta": SIN_INFO, "fuentes": []}


def test_comprobacion_unitaria():
    datos = {"porcentaje": 66.7, "intervalos": 6}
    assert comprobacion.cifras_respaldadas("cumple en 66,7 % de 6", datos)
    assert not comprobacion.cifras_respaldadas("cumple en 70 %", datos)
    assert not comprobacion.cifras_respaldadas("son 3", None)


def test_modelo_real_sin_clave_da_503_sin_caer_al_simulado(cliente, monkeypatch):  # D-07
    monkeypatch.setenv("MODELO", "real")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    r = cliente.post("/consultas", json=VALIDOS[0]["json"])
    assert r.status_code == 503 and r.json()["codigo"] == "modelo_no_disponible"
