import pytest

from ingesta.codigos import normalizar, sentido, separar_ruta
from ingesta.geo import latlon_a_utm


@pytest.mark.parametrize("entrada, esperado", [
    ("T203 C1 00R", ("T203C1", "00", "R")),
    ("t203c1 00r", ("T203C1", "00", "R")),
    ("T506  00I", ("T506", "00", "I")),
    (" T801 00I ", ("T801", "00", "I")),
    ("TS01 00I", ("TS01", "00", "I")),
])
def test_separar_ruta_con_espacios_y_mayusculas(entrada, esperado):
    assert separar_ruta(entrada) == esperado


@pytest.mark.parametrize("entrada", ["506", "", None, "T506", "T506 00X"])
def test_separar_ruta_rechaza_lo_que_no_es_ruta(entrada):
    assert separar_ruta(entrada) is None


def test_normalizar_iguala_las_formas_del_mismo_servicio():
    assert normalizar("T203c1") == normalizar("T203 C1") == "T203C1"
    assert normalizar(506) == normalizar(506.0) == normalizar(" 506 ") == "506"


def test_sentido_acepta_programa_de_operacion_y_posiciones():
    assert [sentido(v) for v in ("Ida", "Ret", "I", "r", "X")] == ["I", "R", "I", "R", None]


def test_utm_meridiano_central_y_santiago():
    assert latlon_a_utm(0, -69) == pytest.approx((500000, 10000000))
    x, y = latlon_a_utm(-33.4378, -70.6505)  # Plaza de Armas
    assert 324000 < x < 361000 and 6250000 < y < 6320000  # rango real de x/y de las paradas
