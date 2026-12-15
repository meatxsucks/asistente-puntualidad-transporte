import io
import json
import urllib.error

import pytest

from ingesta import colector


def respuestas(*salidas):
    """Falso urlopen: cada llamada devuelve la siguiente salida (dict -> 200, int -> HTTPError)."""
    llamadas = []

    def abrir(peticion, timeout):
        llamadas.append(peticion)
        s = salidas[len(llamadas) - 1]
        if isinstance(s, int):
            raise urllib.error.HTTPError(peticion.full_url, s, "x", {}, None)
        return io.BytesIO(json.dumps(s).encode())
    return abrir, llamadas


@pytest.mark.parametrize("codigo", [401, 403])
def test_no_reintenta_credenciales_malas(codigo):
    abrir, llamadas = respuestas(codigo)
    with pytest.raises(colector.ErrorDefinitivo):
        colector.pedir("posiciones", "u", "c", abrir, dormir=lambda s: None)
    assert len(llamadas) == 1


def test_reintenta_429_y_5xx_con_espera_exponencial():
    abrir, llamadas = respuestas(429, 503, {"fecha_consulta": "20261211100000", "posiciones": []})
    esperas = []
    datos = colector.pedir("posiciones", "u", "c", abrir, dormir=esperas.append)
    assert datos["posiciones"] == [] and esperas == [15, 30]


def test_estado_104_se_reintenta_y_103_se_detiene():
    abrir, _ = respuestas({"estado": -104}, {"estado": 1, "registros": []})
    assert colector.pedir("alertas", "u", "c", abrir, dormir=lambda s: None)["estado"] == 1
    abrir, _ = respuestas({"estado": -103})
    with pytest.raises(colector.ErrorDefinitivo):
        colector.pedir("alertas", "u", "c", abrir, dormir=lambda s: None)


def test_se_rinde_tras_los_reintentos():
    abrir, llamadas = respuestas(*[500] * (colector.REINTENTOS + 1))
    assert colector.pedir("posiciones", "u", "c", abrir, dormir=lambda s: None) is None
    assert len(llamadas) == colector.REINTENTOS + 1


def test_credenciales_van_en_la_cabecera_y_no_en_la_url():
    abrir, llamadas = respuestas({"fecha_consulta": "20261211100000", "posiciones": []})
    colector.pedir("posiciones", "usuario", "secreto", abrir)
    assert "secreto" not in llamadas[0].full_url and llamadas[0].get_header("Authorization").startswith("Basic ")


def test_guarda_fotos_sin_patentes_en_claro(tmp_path):
    lectura = "03-12-2026 10:00:00;TEST01;-33.44;-70.65;0.0;2.0;9.0;T506;I;T506 00I;T506 00I;03-12-2026 10:00:00;"
    fuente = {
        "posiciones": {"fecha_consulta": "20261211100000", "posiciones": [lectura * 2, " ;  ;" + ";" * 10]},
        "alertas": {"estado": 1, "registros": [{"origen": "PST", "id": 1, "patente": "TEST02"}, {"origen": "MTT", "id": 2}]},
    }
    conteo = colector.recolectar(0, "u", "c", tmp_path, pedir=lambda ruta, u, c: fuente[ruta], dormir=lambda s: None)
    assert conteo == {"posiciones": 1, "alertas": 1}
    texto = "".join(p.read_text() for p in tmp_path.glob("*.json"))
    assert "TEST" not in texto and not list(tmp_path.glob("*.tmp"))
    foto = json.loads((tmp_path / "posiciones_20261211100000.json").read_text())
    assert foto["posiciones"][1] == " ;  ;" + ";" * 10  # patente vacia queda vacia


def test_tres_fotos_con_al_menos_60_s_entre_consultas_a_la_misma_ruta(tmp_path):  # CA-07, CA-14
    t = [0.0]
    horas = {"posiciones": [], "alertas": []}

    def pedir(ruta, u, c):
        horas[ruta].append(t[0])
        t[0] += 2  # la API tarda 2 s en responder
        n = len(horas[ruta])
        if ruta == "posiciones":
            return {"fecha_consulta": f"2026121110{n:02d}00", "posiciones": ["03-12-2026 10:00:00;TEST01;" + ";" * 10]}
        return {"estado": 1, "registros": [{"origen": "PST", "id": n, "patente": "TEST02"}]}

    def dormir(s):
        t[0] += s

    conteo = colector.recolectar(3, "u", "c", tmp_path, pedir=pedir, dormir=dormir, reloj=lambda: t[0])
    assert conteo["posiciones"] == 3 and len(list(tmp_path.glob("posiciones_*.json"))) == 3
    for ruta, h in horas.items():
        assert all(b - a >= 60 for a, b in zip(h, h[1:])), (ruta, h)
    assert "TEST" not in "".join(p.read_text() for p in tmp_path.glob("*.json"))
