import verificar_registro as v
from registrar_ejecucion import FIN, INICIO, armar

MANUAL = "\n\n".join(f"## {s}\n\n" + "Texto observado en la ejecucion con detalle suficiente." for s in v.SECCIONES)
ZONA = "\n".join([INICIO, "- Commit del código: abc1234", "- Servicios: {'api': 'healthy', 'interfaz': 'healthy'}",
                  "- Casos: 23 de 23 cumplidos", "- Pruebas automáticas: 150 pasan, 0 fallan", FIN])
TEXTO = "# Registro\n\n" + ZONA + "\n\n" + MANUAL


def test_un_registro_completo_pasa():
    for regla in (v.estructura, v.manual_completo, v.cifras_coherentes, v.sin_secretos):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_una_seccion_manual_sin_completar_falla():
    ok, evidencia = v.manual_completo(TEXTO.replace("Texto observado en la ejecucion con detalle suficiente.",
                                                    "(completar)", 1))
    assert not ok and "Qué se observó" in evidencia


def test_casos_o_pruebas_que_fallan_no_son_coherentes():
    assert not v.cifras_coherentes(TEXTO.replace("23 de 23", "22 de 23"))[0]
    assert not v.cifras_coherentes(TEXTO.replace("0 fallan", "2 fallan"))[0]


def test_un_commit_de_codigo_posterior_deja_viejo_el_registro(monkeypatch):
    monkeypatch.setattr(v, "commit_del_codigo", lambda: "def5678")
    monkeypatch.setattr(v, "codigo_sin_guardar", lambda: "")
    ok, evidencia = v.commit_vigente(TEXTO)
    assert not ok and "abc1234 -> def5678" in evidencia
    monkeypatch.setattr(v, "commit_del_codigo", lambda: "abc1234")
    assert v.commit_vigente(TEXTO)[0]


def test_armar_regenera_la_zona_automatica_y_conserva_lo_manual():
    nuevo = armar(ZONA.replace("abc1234", "fff0000"), TEXTO)
    assert "fff0000" in nuevo and "abc1234" not in nuevo
    assert MANUAL in nuevo
