import sqlite3
from datetime import date, datetime

import pytest

from analisis import herramientas as h
from ingesta import indice
from ingesta.reconstruir import reconstruir


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "p.db"
    reconstruir("fixtures", db, db.with_suffix(".json"), 5)
    return sqlite3.connect(db)


def test_cumplimiento_del_506_en_pma(con):
    r = h.consultar_cumplimiento(con, "506", "PMA")
    # PMA es 06:30-07:59, pero los datos de prueba empiezan a las 06:59: se informa solo lo que tiene lecturas
    assert r["dia"] == "2026-12-03" and r["desde"] == "2026-12-03T06:59" and r["hasta"] == "2026-12-03T07:59"
    assert r["sentidos"]["I"]["porcentaje"] == 66.7  # CA-04: el mismo valor que la prueba a mano
    assert r["sentidos"]["R"]["estado"] == "datos_insuficientes" and "porcentaje" not in r["sentidos"]["R"]  # CA-06


def test_las_fuentes_citadas_existen_en_el_corpus(con):
    secciones = indice.construir("corpus")["secciones"]
    assert all(f in secciones for f in h.consultar_cumplimiento(con, "506", "PMA")["fuentes"])
    assert all(f in secciones for f in h.listar_alertas(con, "506")["fuentes"])


def test_codigo_de_usuario_y_codigo_ts_dan_el_mismo_servicio(con):
    assert h.resolver_servicio(con, "b99") == h.resolver_servicio(con, "899") == ("899", "B99")


@pytest.mark.parametrize("codigo", ["XYZ999", "", "506'; DROP TABLE lecturas;--"])
def test_servicio_inexistente_da_siempre_el_mismo_cuerpo(con, codigo):
    assert h.consultar_cumplimiento(con, codigo, "PMA") == {"codigo": "no_encontrado"}  # CA-05
    assert h.listar_alertas(con, codigo) == {"codigo": "no_encontrado"}


def test_franjas_oficiales_por_tipo_de_dia():
    assert h.rango_franja("pma", date(2026, 12, 3)) == (datetime(2026, 12, 3, 6, 30), datetime(2026, 12, 3, 7, 59, 59))
    assert h.rango_franja("PRENOC2", date(2026, 12, 3))[1] == datetime(2026, 12, 3, 23, 59, 59)
    assert h.rango_franja("PMA SAB", date(2026, 12, 5))[1] == datetime(2026, 12, 5, 8, 59, 59)
    with pytest.raises(ValueError):
        h.rango_franja("PMA", date(2026, 12, 6))  # domingo no tiene PMA


def test_las_franjas_cubren_el_dia_sin_huecos():
    for franjas in h.FRANJAS.values():
        inicios = [i for _, i in franjas]
        assert inicios[0] == "00:00" and inicios == sorted(inicios) and len(set(inicios)) == len(inicios)


def test_alertas_sin_patentes(con):
    r = h.listar_alertas(con, "506")
    assert r["alertas"] == [{"tipo": "ALERTA-09", "descripcion": "Sin Transmisión", "sentido": "I", "cantidad": 1}]
    assert "bus" not in str(r) and "TEST" not in str(r)


def test_comparar_dos_servicios(con):
    r = h.comparar_servicios(con, ["506", "B99"], "PMA")
    assert [c["servicio"] for c in r["comparacion"]] == ["506", "B99"]
