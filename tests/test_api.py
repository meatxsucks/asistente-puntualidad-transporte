import pytest
from fastapi.testclient import TestClient

from ingesta.reconstruir import reconstruir
from servicio.main import app


@pytest.fixture(scope="module")
def cliente(tmp_path_factory):
    db = tmp_path_factory.mktemp("api") / "p.db"
    reconstruir("fixtures", db, db.with_suffix(".json"), 5)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DB_PATH", str(db))
        yield TestClient(app)


def test_salud(cliente):
    cuerpo = cliente.get("/salud").json()
    assert cuerpo["estado"] == "ok" and cuerpo["base"] == "lista" and len(cuerpo["prompt"]) == 12


def test_cumplimiento_506_pma(cliente):  # CA-04
    r = cliente.get("/servicios/506/cumplimiento", params={"franja": "PMA"})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["sentidos"]["I"]["porcentaje"] == 66.7
    assert cuerpo["sentidos"]["R"]["estado"] == "datos_insuficientes"  # CA-06
    assert cuerpo["fuentes"]


def test_servicio_inexistente_404_identico(cliente):  # CA-05
    a = cliente.get("/servicios/XYZ999/cumplimiento", params={"franja": "PMA"})
    b = cliente.get("/servicios/Q1/alertas")
    assert a.status_code == b.status_code == 404
    assert a.json() == b.json() == {"codigo": "no_encontrado", "mensaje": "No existe el recurso pedido."}


def test_franja_desconocida_422(cliente):
    r = cliente.get("/servicios/506/cumplimiento", params={"franja": "HORA PUNTA"})
    assert r.status_code == 422 and r.json()["codigo"] == "entrada_invalida" and "HORA" not in r.text


def test_codigo_mal_formado_422(cliente):
    r = cliente.get("/servicios/506';DROP/alertas")
    assert r.status_code in (404, 422) and "DROP" not in r.text


def test_metodo_y_ruta_inexistentes(cliente):
    assert cliente.post("/salud").json()["codigo"] == "metodo_no_permitido"
    assert cliente.get("/no-existe").json()["codigo"] == "no_encontrado"


def test_sin_base_responde_503(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "no_existe.db"))
    c = TestClient(app)
    r = c.get("/servicios/506/alertas")
    assert r.status_code == 503 and r.json()["codigo"] == "fuente_no_disponible"
    assert c.get("/salud").json()["base"] == "sin construir"


def test_servicios_para_interfaz(cliente):
    cuerpo = cliente.get("/servicios").json()
    assert cuerpo["dia"] == "2026-12-03" and "506" in cuerpo["servicios"]
    pma = next(f for f in cuerpo["franjas"] if f["nombre"] == "PMA")
    assert pma["minutos_datos"] > 0 and pma["desde"] == "06:30"
    assert next(f for f in cuerpo["franjas"] if f["nombre"] == "PTA1")["minutos_datos"] == 0


def test_linea_de_tiempo(cliente):
    cuerpo = cliente.get("/servicios/506/linea", params={"franja": "PMA"}).json()
    ida = cuerpo["sentidos"]["I"]
    assert ida["porcentaje"] == 66.7  # el mismo indicador que /cumplimiento
    assert len(ida["pasos"]) == len(ida["tramos"]) + 1 and ida["tramos"][0]["programado_min"]
    assert "bus" not in str(ida)  # sin identificadores de bus
    assert cliente.get("/servicios/XYZ999/linea").status_code == 404
