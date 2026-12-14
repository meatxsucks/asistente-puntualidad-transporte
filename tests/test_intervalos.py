import sqlite3
from datetime import datetime

import pytest

from analisis import intervalos as iv
from ingesta.reconstruir import reconstruir


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "p.db"
    reconstruir("fixtures", db, db.with_suffix(".json"), 5)
    return sqlite3.connect(db)


def medir(con, codigo_ts, sentido):
    punto = iv.punto_control(con, codigo_ts, sentido)
    lecturas = con.execute("SELECT bus, fecha_gps, x, y, velocidad FROM lecturas WHERE codigo_ts = ? AND sentido = ?",
                           (codigo_ts, sentido)).fetchall()
    return [m for _, m in iv.intervalos(iv.pasos(lecturas, punto))]


def test_intervalos_del_506_ida_calzan_con_las_salidas_del_escenario(con):
    # salidas cada 8, 9, 7, 12, 8 y 4 min pasan por la parada central entre 07:05 y 07:54
    assert [round(i) for i in medir(con, "506", "I")] == [8, 9, 7, 12, 8, 4]


def test_cumplimiento_del_506_ida_contra_el_programa_es_4_de_6(con):
    # programa: 4 salidas por media hora = 7,5 min (tolerancia 1,5): cumplen 8, 9, 7 y 8; no 12 ni 4
    r = iv.medir(con, "506", "I", datetime(2026, 12, 3, 7), datetime(2026, 12, 3, 8))
    assert r == {"estado": "ok", "intervalos": 6, "cumplen": 4, "porcentaje": 66.7, "programado_min": 7.5}


def test_con_menos_de_3_intervalos_no_hay_porcentaje(con):
    r = iv.medir(con, "506", "R", datetime(2026, 12, 3, 7), datetime(2026, 12, 3, 8))  # solo 2 buses de regreso
    assert r["estado"] == "datos_insuficientes" and "porcentaje" not in r


def test_programado_usa_la_media_hora_de_salida_del_terminal(con):
    # 10,2 km a 20 km/h: la parada central queda a 15,3 min; un paso a las 06:10 salio a las 05:54 (sin salidas)
    assert iv.programado(con, "506", "I", datetime(2026, 12, 3, 6, 40)) == 7.5
    assert iv.programado(con, "506", "I", datetime(2026, 12, 3, 6, 10)) is None
    assert iv.programado(con, "506", "I", datetime(2026, 12, 5, 7, 40)) == 15.0  # sabado: 2 salidas


def test_tolerancia_es_20_por_ciento_inclusive():
    assert iv.cumplimiento([(8.0, 8.0), (9.6, 8.0), (6.4, 8.0)])["cumplen"] == 3
    assert iv.cumplimiento([(9.7, 8.0), (6.3, 8.0), (8.0, 8.0)])["cumplen"] == 1


def test_un_bus_que_vuelve_es_otra_visita():
    t = lambda m: f"2026-12-03T07:{m:02d}:00"
    lecturas = [("a", t(0), 0, 0, 20), ("a", t(1), 50, 0, 0), ("b", t(10), 0, 0, 15), ("a", t(40), 0, 0, 12)]
    assert [b for _, b in iv.pasos(lecturas, (0, 0))] == ["a", "b", "a"]


def test_bus_estacionado_en_el_radio_no_es_un_paso():
    t = lambda m: f"2026-12-03T01:{m:02d}:00"
    lecturas = [("parado", t(m), 10, 0, 0.0) for m in range(0, 30, 5)] + [("pasa", t(12), 0, 0, 25.0)]
    assert [b for _, b in iv.pasos(lecturas, (0, 0))] == ["pasa"]


def test_servicio_sin_paradas_no_tiene_punto_de_control(con):
    assert iv.punto_control(con, "XYZ999", "I") is None
    assert iv.medir(con, "XYZ999", "I", datetime(2026, 12, 3, 7), datetime(2026, 12, 3, 8)) == {"estado": "sin_punto_control"}
