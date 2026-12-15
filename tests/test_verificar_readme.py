import verificar_readme as v

TEXTO = v.README.read_text(encoding="utf-8")


def test_el_readme_del_proyecto_cumple_las_reglas_baratas():
    for regla in (v.secciones_presentes, v.variables, v.comandos_validos, v.rutas_validas, v.puertos,
                  v.rutas_de_la_api, v.sin_secretos, v.version_de_python):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_una_seccion_que_falta_se_nombra():
    ok, evidencia = v.secciones_presentes(TEXTO.replace("## Estructura", "## Carpetas"))
    assert not ok and "Estructura" in evidencia


def test_un_comando_a_un_script_que_no_existe_falla():
    ok, evidencia = v.comandos_validos(TEXTO + "\n```bash\npython scripts/no_existe.py\n```\n")
    assert not ok and "scripts/no_existe.py" in evidencia


def test_una_ruta_citada_que_no_existe_falla():
    ok, evidencia = v.rutas_validas(TEXTO + "\nVer `docs/no_existe.md`.\n")
    assert not ok and "docs/no_existe.md" in evidencia


def test_un_puerto_que_compose_no_publica_falla():
    ok, evidencia = v.puertos(TEXTO.replace("API en :8000", "API en :9000"))
    assert not ok and "9000" in evidencia


def test_una_ruta_de_la_api_inventada_falla():
    ok, evidencia = v.rutas_de_la_api(TEXTO + "\n| `GET /pedidos` | inventada |\n")
    assert not ok and "GET /pedidos" in evidencia


def test_una_clave_en_el_readme_falla_sin_mostrarla():
    clave = "sk-or-v1-" + "cd34" * 12
    ok, evidencia = v.sin_secretos(TEXTO + "\n" + clave + "\n")
    assert not ok and "clave" in evidencia and clave not in evidencia


def test_una_version_de_python_distinta_a_la_imagen_falla():
    assert not v.version_de_python(TEXTO.replace("python3.14", "python3.11"))[0]


def test_sin_comando_de_pruebas_falla_sin_ejecutar_nada():
    assert not v.pruebas_ejecutan("README sin pruebas")[0]
