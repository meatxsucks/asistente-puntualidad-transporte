import transferencia as t
import verificar_transferencia as v


def test_la_transferencia_del_proyecto_cumple():
    for regla in (v.estructura, v.secciones_del_readme, v.resueltas_comprobadas, v.declaradas_existen):
        ok, evidencia = regla(t.OBSERVACIONES)
        assert ok, evidencia


def test_sin_observaciones_no_pasa_en_vacio():
    assert not v.estructura([])[0]


def test_una_resuelta_cuyo_arreglo_no_esta_en_el_archivo_falla():
    obs = [{**t.OBSERVACIONES[0], "verificacion": ("README.md", "texto que no existe en el README")}]
    ok, evidencia = v.resueltas_comprobadas(obs)
    assert not ok and "T-01" in evidencia


def test_una_declarada_con_limitacion_inexistente_falla():
    obs = [{**t.OBSERVACIONES[3], "limitacion": "LIM-99"}]
    ok, evidencia = v.declaradas_existen(obs)
    assert not ok and "LIM-99" in evidencia


def test_una_causa_fuera_de_la_lista_falla():
    assert not v.estructura([{**t.OBSERVACIONES[0], "causa": "mala suerte"}])[0]
