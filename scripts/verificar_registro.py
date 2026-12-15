"""Verifica que docs/registro_ejecucion.md este completo y corresponda al codigo actual.

Uso:
    python scripts/verificar_registro.py
Se ejecuta desde la raiz. Sin Docker: compara el registro con git.
"""
import re
import sys
import textwrap

import buscar_secretos
from registrar_ejecucion import FIN, INICIO, REGISTRO, codigo_sin_guardar, commit_del_codigo

SECCIONES = ("Qué se observó", "Qué no se probó", "Siguiente paso")
MINIMO_CARACTERES = 40


def seccion(texto, titulo):
    m = re.search(rf"^## {titulo}\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return m.group(1).strip() if m else None


def estructura(texto):
    faltan = [s for s in SECCIONES if seccion(texto, s) is None]
    if INICIO not in texto or FIN not in texto:
        faltan.append("zona AUTO")
    if faltan:
        return False, "faltan: " + ", ".join(faltan)
    return True, "zona automatica y 3 secciones manuales"


def manual_completo(texto):
    cortas = [s for s in SECCIONES if len(seccion(texto, s) or "") < MINIMO_CARACTERES
              or "(completar)" in (seccion(texto, s) or "")]
    if cortas:
        return False, "sin completar: " + ", ".join(cortas)
    return True, f"las 3 secciones manuales tienen al menos {MINIMO_CARACTERES} caracteres"


def commit_vigente(texto):
    m = re.search(r"Commit del código: (\w+)", texto)
    if not m:
        return False, "el registro no dice que commit se ejecuto"
    actual = commit_del_codigo()
    if m.group(1) != actual:
        return False, (f"el codigo cambio despues del commit registrado ({m.group(1)} -> {actual}): "
                       "levanta el stack y ejecuta python scripts/registrar_ejecucion.py")
    if codigo_sin_guardar():
        return False, "hay cambios de codigo sin commit despues del registro"
    return True, f"el registro corresponde al codigo actual ({actual})"


def cifras_coherentes(texto):
    casos = re.search(r"Casos: (\d+) de (\d+) cumplidos", texto)
    pruebas = re.search(r"Pruebas automáticas: (\d+) pasan, (\d+) fallan", texto)
    sanos = "Servicios: {'api': 'healthy', 'interfaz': 'healthy'}" in texto
    if not (casos and pruebas):
        return False, "faltan las cifras de casos o de pruebas"
    problemas = []
    if casos.group(1) != casos.group(2):
        problemas.append(f"casos {casos.group(1)} de {casos.group(2)}")
    if pruebas.group(2) != "0" or pruebas.group(1) == "0":
        problemas.append(f"pruebas {pruebas.group(1)} pasan y {pruebas.group(2)} fallan")
    if not sanos:
        problemas.append("los servicios no estaban sanos")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"casos {casos.group(1)} de {casos.group(2)}, {pruebas.group(1)} pruebas y servicios sanos"


def sin_secretos(texto):
    hallazgos = buscar_secretos.en_texto(texto)
    if hallazgos:
        return False, "; ".join(f"linea {n}: {tipo}" for n, tipo in hallazgos)
    return True, "ninguna clave ni valor de secreto"


def main():
    if not REGISTRO.exists():
        print(f"FALLA REG-1 estructura -> no existe {REGISTRO}\n\n0 de 5 comprobaciones cumplidas")
        return 1
    texto = REGISTRO.read_text(encoding="utf-8")
    comprobaciones = [
        ("REG-1", "estructura", estructura(texto)),
        ("REG-2", "parte manual", manual_completo(texto)),
        ("REG-3", "commit vigente", commit_vigente(texto)),
        ("REG-4", "cifras coherentes", cifras_coherentes(texto)),
        ("REG-5", "secretos", sin_secretos(texto)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 90,
                            subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
