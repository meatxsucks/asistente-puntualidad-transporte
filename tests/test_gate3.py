from pathlib import Path

import verificar_gate3 as g
from rubrica_gate3 import CRITERIOS, NO_COMPENSABLES


def perfectos():
    return {f: (5, 5) for f in g.FUENTES}


def test_los_pesos_suman_100():
    assert sum(c["peso"] for c in CRITERIOS) == 100


def test_toda_fuente_de_la_rubrica_tiene_orden_y_viceversa():
    usadas = {f for c in CRITERIOS + NO_COMPENSABLES for f in c["fuentes"]}
    assert usadas == set(g.FUENTES)


def test_cada_orden_apunta_a_un_archivo_que_existe():
    for nombre, (orden, _) in g.FUENTES.items():
        if nombre in g.FUERA_DEL_REPO:
            continue  # vive fuera del repo; si falta, se omite
        assert all(Path(p).exists() for p in orden[1:] if p.endswith(".py")), nombre


def test_todo_perfecto_da_100_y_aprueba():
    filas = g.puntuar(perfectos())
    assert sum(p for _, p, _ in filas) == 100
    assert g.decidir(100, g.no_compensables_que_fallan(perfectos()), [])[0] == "APRUEBA"


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 5 * (0.5 + 1 + 1) / 3
    assert por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {f: v for f, v in perfectos().items() if f != "ficha"}
    assert {c["id"]: p for c, p, _ in g.puntuar(resultados)}["C1"] == 0


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_sin_docker_el_resultado_es_provisional():
    assert g.decidir(100, [], ["stack"])[0] == "PROVISIONAL"


def test_lo_que_confirma_el_evaluador_no_lo_decide_un_programa():
    resultados = perfectos()
    del resultados["secretos"]
    fallan = g.no_compensables_que_fallan(resultados)
    assert "sin evidencia" in fallan[0][1]
    assert "NC-3" not in [nc["id"] for nc, _ in fallan]
    assert [i for i, _ in g.confirma_el_evaluador()] == ["NC-3", "NC-4"]


def test_la_nota_usa_60_por_ciento_de_exigencia():
    assert g.nota(60) == 4.0 and g.nota(100) == 7.0 and g.nota(0) == 1.0


def test_leer_cifras_entiende_cada_formato():
    assert g.leer_cifras("x\n7 de 7 comprobaciones cumplidas", 0) == (7, 7)
    assert g.leer_cifras("7 de 7 comprobaciones cumplidas", 1) == (7, 8)
    assert g.leer_cifras("150 passed, 2 failed in 1s", 1, es_pytest=True) == (150, 152)
    assert g.leer_cifras("Ficha verificada", 0) == (1, 1)
