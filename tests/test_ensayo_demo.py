import ensayo_demo as e

PASO = e.PASOS[1]  # respuesta con su fuente
BUENA = '{"respuesta":"Servicio 506 ...","fuentes":["metodo.md#indicador-cumplimiento"]}'


def test_un_paso_con_la_respuesta_esperada_pasa():
    assert e.evaluar(PASO, 200, BUENA, 0.3)[0]


def test_un_estado_distinto_falla():
    ok, evidencia = e.evaluar(PASO, 503, BUENA, 0.3)
    assert not ok and "estado 503" in evidencia


def test_un_texto_ausente_falla():
    ok, evidencia = e.evaluar(PASO, 200, '{"respuesta":"Servicio 506"}', 0.3)
    assert not ok and "metodo.md#indicador-cumplimiento" in evidencia


def test_una_respuesta_lenta_falla():
    assert not e.evaluar(PASO, 200, BUENA, 2.5)[0]


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, _, _ = e.ensayar({"con_modelo": None, "sin_modelo": None})
    assert len(resultados) == len(e.PASOS)
    assert not any(ok for _, _, ok, _ in resultados)


def test_hablar_mas_de_la_cuenta_no_cabe():
    assert not e.tiempo(habla=70, servicio=0.0)[0]
    assert e.tiempo(habla=40, servicio=0.0)[0]


def test_los_pasos_son_siete_con_id_unico_y_el_ultimo_sin_modelo():
    assert [p["id"] for p in e.PASOS] == [f"PASO-{n}" for n in range(1, 8)]
    assert e.PASOS[-1]["servidor"] == "sin_modelo" and e.PASOS[-1]["estado"] == 503


def test_la_huella_ignora_el_trace_id():
    a = [[200, e.TRAZA.sub('"trace_id":"…"', '{"trace_id":"aaaa1111"}')]]
    b = [[200, e.TRAZA.sub('"trace_id":"…"', '{"trace_id":"bbbb2222"}')]]
    assert e.huella(a) == e.huella(b)
