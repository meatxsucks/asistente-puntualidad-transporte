import gzip
import json
from pathlib import Path

import buscar_secretos as b

CLAVE = "sk-or-v1-" + "ab12" * 12  # se arma aqui para que este archivo no contenga una clave


def test_detecta_una_clave_y_dice_la_linea_sin_el_valor():
    assert b.en_texto(f"hola\nOPENROUTER = {CLAVE}\n") == [(2, "clave")]


def test_detecta_un_valor_de_secreto_asignado():
    assert b.en_texto("DTSM_PASSWORD" + "=valor_real_1") == [(1, "valor de secreto")]


def test_plantillas_vacias_y_referencias_no_son_secretos():
    texto = "DTSM_USER" + "=\nOPENROUTER_API_KEY" + "=${OPENROUTER_API_KEY}\nos.environ.get('DTSM_PASSWORD')"
    assert b.en_texto(texto) == []


def test_un_archivo_versionado_con_clave_falla(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("notas.md").write_text(f"x\n{CLAVE}\n")
    ok, evidencia = b.sin_claves([Path("notas.md")])
    assert not ok
    assert "notas.md:2 clave" in evidencia and CLAVE not in evidencia


def test_sin_archivos_no_pasa_en_vacio():
    assert not b.sin_claves([])[0]
    assert not b.patentes_de_posiciones([])[0]


def _foto(ruta, datos):
    with gzip.open(ruta, "wt") as f:
        json.dump(datos, f)


def test_una_patente_sin_hash_en_posiciones_falla(tmp_path):
    ruta = tmp_path / "posiciones_1.json.gz"
    lectura = ["2026-12-14 16:30:00", "ABCD12"] + ["0"] * 10
    _foto(ruta, {"posiciones": [";".join(lectura)]})
    ok, evidencia = b.patentes_de_posiciones([ruta])
    assert not ok and "1 de 1" in evidencia


def test_una_patente_en_el_texto_de_una_alerta_falla(tmp_path):
    ruta = tmp_path / "alertas_1.json.gz"
    _foto(ruta, {"registros": [{"patente": "0123456789", "textoalerta": "bus ABCD12 detenido"}]})
    ok, evidencia = b.patentes_de_alertas([ruta])
    assert not ok and "1 textos" in evidencia


def test_fuera_de_ruta_con_numero_no_es_patente(tmp_path):
    ruta = tmp_path / "alertas_1.json.gz"
    _foto(ruta, {"registros": [{"patente": "0123456789", "textoalerta": "FUERA DE RUTA 12"}]})
    assert b.patentes_de_alertas([ruta])[0]
