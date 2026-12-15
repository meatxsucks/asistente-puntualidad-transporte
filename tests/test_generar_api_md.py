import generar_api_md as g
from servicio.main import app

RUTAS = {r.path: r for r in app.routes if getattr(r, "methods", None)
         and not r.path.startswith(("/docs", "/openapi", "/redoc"))}


def test_cada_ruta_de_la_api_tiene_un_ejemplo():
    assert g.sin_ejemplos(RUTAS) == []


def test_una_ruta_sin_ejemplo_se_nombra(monkeypatch):
    monkeypatch.setattr(g, "EJEMPLOS", [e for e in g.EJEMPLOS if "/alertas" not in e["ruta"]])
    assert g.sin_ejemplos(RUTAS) == ["/servicios/{codigo}/alertas"]


def test_un_ejemplo_se_documenta_bajo_su_plantilla():
    assert g.plantilla("/servicios/201/linea?franja=NOC", RUTAS) == "/servicios/{codigo}/linea"


def test_las_listas_largas_se_recortan_y_el_trace_id_se_enmascara():
    recortado = g.recortar({"lista": list(range(10)), "trace_id": "0123456789abcdef"})
    assert recortado == {"lista": [0, 1, 2, "… 7 más"], "trace_id": "…"}
