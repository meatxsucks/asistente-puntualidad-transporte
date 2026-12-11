import sqlite3

from ingesta.reconstruir import reconstruir


def test_reconstruir_es_idempotente(tmp_path):
    db, idx = tmp_path / "p.db", tmp_path / "i.json"
    primero = reconstruir("fixtures", db, idx, 5)
    segundo = reconstruir("fixtures", db, idx, 5)
    assert primero == segundo
    assert primero["lecturas"] > 0 and primero["indice_secciones"] > 0
    assert primero["lecturas_obsoletas"] > 0 and primero["lecturas_fuera_catalogo"] > 0
    assert primero["lecturas_obsoletas"] == 1  # el bus de 2019 repite la misma lectura en todas las fotos: cuenta una vez
    assert primero["lecturas_repetidas"] > 0


def test_la_base_no_contiene_patentes_en_claro(tmp_path):
    db = tmp_path / "p.db"
    reconstruir("fixtures", db, tmp_path / "i.json", 5)
    volcado = "\n".join(sqlite3.connect(db).iterdump())
    assert "TEST0" not in volcado and "TEST1" not in volcado


def test_solo_entran_lecturas_vigentes_de_servicios_del_catalogo(tmp_path):
    db = tmp_path / "p.db"
    reconstruir("fixtures", db, tmp_path / "i.json", 5)
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM lecturas WHERE fecha_gps < '2026-01-01'").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM lecturas WHERE servicio = 'TS01'").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM lecturas WHERE codigo_ts IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM alertas").fetchone()[0] == 2  # PST y MTT con el mismo id
