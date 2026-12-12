import json
from pathlib import Path

from ingesta import carga, parsers

FIX = Path("tests/fixtures")
FOTO = json.loads(sorted((FIX / "raw").glob("posiciones_*.json"))[0].read_text())


def test_posiciones_acepta_1_a_4_lecturas_y_cuenta_lo_descartado():
    filas, conteos = parsers.parse_posiciones(FOTO)
    assert conteos["lecturas"] == len(filas)
    assert conteos["buses_mal_formados"] == 1  # el de 11 campos
    assert conteos["lecturas_invalidas"] == 1  # TEST94: segunda lectura sin fecha
    assert sum(f["bus"] == parsers.hash_patente("TEST93") for f in filas) == 1  # bus con 1 sola lectura


def test_gps_en_utc_se_pasa_a_hora_de_santiago():
    def foto(gps):
        return {"fecha_consulta": "20261203070030",
                "posiciones": [f"{gps};TEST01;-33.44;-70.65;0.0;2.0;9.0;T506;I;T506 00I;T506 00I;{gps}"]}
    verano = parsers.parse_posiciones(foto("03-12-2026 10:00:00"))[0][0]
    invierno = parsers.parse_posiciones(foto("15-06-2026 11:00:00"))[0][0]
    assert verano["fecha_gps"] == "2026-12-03T07:00:00"  # UTC-3
    assert invierno["fecha_gps"] == "2026-06-15T07:00:00"  # UTC-4


def test_sentido_vacio_queda_sin_sentido():
    filas, _ = parsers.parse_posiciones(FOTO)
    sin_sentido = [f for f in filas if f["bus"] == parsers.hash_patente("TEST93")]
    assert sin_sentido[0]["sentido"] is None and sin_sentido[0]["servicio"] == "T506"


def test_posiciones_nunca_guarda_la_patente_en_claro():
    filas, _ = parsers.parse_posiciones(FOTO)
    assert all(len(f["bus"]) == 10 and "TEST" not in f["bus"] for f in filas)
    assert parsers.hash_patente(parsers.hash_patente("TEST01")) == parsers.hash_patente("TEST01")


def test_posiciones_normaliza_codigo_en_minuscula_y_con_espacios():
    fotos = [json.loads(p.read_text()) for p in sorted((FIX / "raw").glob("posiciones_*.json"))]
    filas = [f for foto in fotos for f in parsers.parse_posiciones(foto)[0]]
    sucio = parsers.hash_patente("TEST05")  # usa 't506  00i'
    assert {(f["servicio"], f["sentido"]) for f in filas if f["bus"] == sucio} == {("T506", "I")}


def test_vigencia_separa_obsoletas_atrasadas_y_fuera_de_catalogo():
    base = {"fecha_consulta": "2026-12-03T07:00:00", "servicio": "T506"}
    catalogo = {"T506": "506"}
    assert carga.clasificar({**base, "fecha_gps": "2026-12-03T06:58:00"}, catalogo, 5) == "valida"
    assert carga.clasificar({**base, "fecha_gps": "2026-12-03T06:50:00"}, catalogo, 5) == "atrasada"
    assert carga.clasificar({**base, "fecha_gps": "2019-05-01T10:00:00"}, catalogo, 5) == "obsoleta"
    assert carga.clasificar({**base, "fecha_gps": "2026-12-03T07:00:00", "servicio": "TS01"}, catalogo, 5) == "fuera_catalogo"


def test_velocidad_cero_es_valida():
    filas, _ = parsers.parse_posiciones(FOTO)
    assert any(f["velocidad"] == 0 for f in filas)  # TEST03 detenido; no se descarta


def test_alertas_marca_alerta_09_y_conserva_texto_truncado():
    datos = json.loads((FIX / "raw" / "alertas_20261203071000.json").read_text())
    filas, conteos = parsers.parse_alertas(datos, "20261203071000")
    a09 = next(f for f in filas if f["sin_transmision"])
    assert conteos["alertas"] == 2 and a09["limite"] == 180 and a09["texto"].endswith("( 61")
    assert a09["fecha_generacion"] == "2026-12-03T07:10:00"  # ISO UTC -> hora de Santiago
    mtt = next(f for f in filas if f["origen"] == "MTT")  # mismo id que la PST: la clave es origen + id
    assert mtt["id"] == a09["id"] and mtt["limite"] is None and mtt["texto"] == ""
    assert all("TEST" not in (f["bus"] or "") for f in filas)
    assert parsers.parse_alertas({"estado": 0})[1]["respuestas_con_error"] == 1


def test_catalogo_recupera_las_dos_filas_sucias():
    filas, conteos = parsers.parse_catalogo((FIX / "catalogo.csv").read_text(encoding="latin-1"))
    rutas = {f["ruta"]: f for f in filas}
    assert rutas["T21000I"]["codigo_ts"] == "210"  # comillas rotas
    assert rutas["T21100I"]["codigo_ts"] == "211" and conteos["filas_corregidas"] == 1  # MTT cruzado
    assert rutas["T203C100I"]["servicio"] == "T203C1"
    assert rutas["T99900I"]["tipo"] == "NO DECO"


def test_frecuencias_pasa_buses_hora_a_minutos_y_salta_celdas_raras():
    filas, conteos = parsers.parse_frecuencias(FIX / "frecuencias.xlsx")
    pma = next(f for f in filas if (f["codigo_ts"], f["sentido"], f["franja"]) == ("506", "I", "PMA"))
    assert pma["intervalo_min"] == 8.0 and pma["tipo_dia"] == "Laboral"
    assert conteos["celdas_no_numericas"] == 1 and conteos["filas_sin_servicio"] >= 1
    assert all(f["buses_hora"] > 0 for f in filas)
    assert {f["tipo_dia"] for f in filas} == {"Laboral", "Sábado", "Domingo"}


def test_paradas_solo_variante_base_y_con_coordenadas():
    filas, conteos = parsers.parse_paradas(FIX / "paradas.xlsx")
    assert conteos["variantes_no_base"] == 1 and conteos["sin_coordenadas"] == 2
    assert len([f for f in filas if (f["codigo_ts"], f["sentido"]) == ("506", "I")]) == 8
    assert all(324000 < f["x"] < 361000 for f in filas)


def test_programa_lee_salidas_por_media_hora():
    filas, conteos = parsers.parse_programa([FIX / "programa.xlsx"])
    mh = {(f["codigo_ts"], f["sentido"], f["tipo_dia"], f["media_hora"]): f["salidas"] for f in filas}
    assert mh[("506", "I", "Laboral", "07:00")] == 4 and mh[("506", "I", "Domingo", "07:00")] == 2
    assert ("506", "I", "Laboral", "03:00") not in mh and conteos["medias_horas_sin_salidas"] > 0


def test_programa_acepta_el_formato_antiguo_del_anexo_3(tmp_path):
    import openpyxl
    from datetime import time
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Parámetros"
    for _ in range(6):
        ws.append(["x"])
    ws.append(["Unidad de Negocio", "Código TS Servicio", "Código Usuario Servicio", "Sentido", "Tipo día", "N° Periodo",
               "MH", "Velocidad (Km/hra)", "Distancia Base (Km)", "Distancia Total (POB+POI) (Km)", "N° Salidas"])
    ws.append([2, 201, 201, "Ret", "Laboral", "3", time(7, 30), 18, 12, 12, 5])
    wb.save(tmp_path / "a3.xlsx")
    filas, _ = parsers.parse_programa([tmp_path / "a3.xlsx"])
    assert filas == [{"codigo_ts": "201", "sentido": "R", "tipo_dia": "Laboral", "media_hora": "07:30", "salidas": 5,
                      "velocidad_kmh": 18.0, "distancia_km": 12.0}]
