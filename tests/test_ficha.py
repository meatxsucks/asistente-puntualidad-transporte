from pathlib import Path

import verificar_ficha as vf

FICHA = Path(vf.RUTA).read_text(encoding="utf-8")


def test_ficha_real_pasa():
    assert vf.verificar(FICHA) == []


def test_detecta_palabra_de_solucion_en_el_problema():
    rota = FICHA.replace("Quién tiene el problema:", "Un chatbot. Quién tiene el problema:")
    assert any("chatbot" in e for e in vf.verificar(rota))


def test_detecta_rf_en_dos_cajones():
    rota = FICHA.replace("Deseable: RF-06,", "Deseable: RF-01, RF-06,")
    assert any("RF-01 debe estar en exactamente un cajon" in e for e in vf.verificar(rota))


def test_detecta_hitos_sobre_el_70_por_ciento():
    rota = FICHA.replace("- H6 (4 h):", "- H6 (6 h):")
    assert any("suman 28 h" in e for e in vf.verificar(rota))


def test_detecta_rnf_sin_criterio():
    rota = FICHA.replace("- CA-14 (RNF-06):", "- CA-14 (RF-04):")
    assert any("RNF-06 no tiene criterio" in e for e in vf.verificar(rota))


def test_detecta_ca_que_ningun_hito_comprueba():
    rota = FICHA.replace("Se comprueba con: CA-11.", "Se comprueba con: CA-09.")
    assert any("CA-11 no lo comprueba ningun hito" in e for e in vf.verificar(rota))


def test_revision_real_pasa():
    assert vf.verificar_revision(Path(vf.REVISION).read_text(encoding="utf-8")) == []


def test_revision_detecta_hallazgo_sin_decision():
    rota = Path(vf.REVISION).read_text(encoding="utf-8").replace("  Decisión: rechazado.", "Rechazado.")
    assert vf.verificar_revision(rota) != []


def test_detecta_falta_de_caso_negativo():
    rota = FICHA.replace("Caso negativo.", "Caso.")
    assert any("caso negativo" in e for e in vf.verificar(rota))
