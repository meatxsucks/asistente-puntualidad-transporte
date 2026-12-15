"""Calcula el puntaje del Gate 3 ejecutando los verificadores del proyecto.

Uso:
    python scripts/verificar_gate3.py                # sin Docker: provisional
    python scripts/verificar_gate3.py --con-docker   # incluye el stack (lo levanta y lo baja)
    python scripts/verificar_gate3.py --escribir     # guarda docs/gate3.md
Se ejecuta desde la raiz. No repite comprobaciones: corre las que existen y agrupa su resultado por criterio.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from rubrica_gate3 import CRITERIOS, DEFENSA, ENTREGABLES, NO_COMPENSABLES, UMBRAL

INFORME = Path("docs/gate3.md")
TOPE_DE_UNA_FUENTE = 600
PY = sys.executable
IA = ["tests/test_consultas.py", "tests/test_modelo_real.py", "tests/test_recuperacion.py",
      "tests/test_herramientas.py"]
# fuente -> (orden, requiere Docker)
FUENTES = {
    "ficha": ([PY, "scripts/verificar_ficha.py"], False),
    "frio": ([PY, "scripts/probar_en_frio.py"], False),
    "demo": ([PY, "scripts/ensayo_demo.py"], False),
    "respaldo": ([PY, "scripts/ensayo_demo.py", "--comprobar"], False),
    "recuperacion": ([PY, "scripts/evaluar_recuperacion.py"], False),
    "ia": ([PY, "-m", "pytest", "-q", *IA], False),
    "servicio": ([PY, "-m", "pytest", "-q", "tests/test_api.py"], False),
    "api_md": ([PY, "scripts/generar_api_md.py", "--comprobar"], False),
    "pytest": ([PY, "-m", "pytest", "-q"], False),
    "secretos": ([PY, "scripts/buscar_secretos.py"], False),
    "readme": ([PY, "scripts/verificar_readme.py"], False),
    "transferencia": ([PY, "scripts/verificar_transferencia.py"], False),
    "registro": ([PY, "scripts/verificar_registro.py"], False),
    "guion": ([PY, str(DEFENSA / "medir_guion.py")], False),
    "stack": ([PY, "scripts/verificar_stack.py"], True),
}
FUERA_DEL_REPO = {"guion": DEFENSA / "medir_guion.py"}
LIMITES_DEL_INFORME = [
    "Que la presentacion se haya construido: solo se mide el guion.",
    "Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras por minuto "
    "y 8 s de teclado por paso.",
    "Las cifras del dia: el indicador se calcula con la base local, que cambia al cargar mas datos.",
    "Lo que solo confirma el evaluador (ver la seccion anterior).",
    "Lo que vive en los contenedores, si el modo fue sin Docker.",
]
CUMPLIDAS = re.compile(r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos)")


def cifras_de_pytest(salida):
    cuentas = {c: sum(int(n) for n in re.findall(rf"(\d+) {c}", salida)) for c in ("passed", "failed", "error")}
    return cuentas["passed"], sum(cuentas.values())


def leer_cifras(salida, codigo, es_pytest=False):
    """(cumplidas, total) de lo que imprime un verificador."""
    if es_pytest:
        cumplidas, total = cifras_de_pytest(salida)
        if total:
            return cumplidas, total
    vistas = CUMPLIDAS.findall(salida)
    if vistas:
        cumplidas, total = map(int, vistas[-1])
        if codigo != 0 and cumplidas == total:
            total += 1  # algo fallo despues de la cuenta
        return cumplidas, total
    return (1, 1) if codigo == 0 else (0, 1)


def primera_causa(salida, codigo):
    lineas = salida.splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith(("FALLA", "FAILED")):
            causa = [linea.split(" ", 1)[1].strip()]
            for siguiente in lineas[i + 1:]:
                if not siguiente.startswith("      "):
                    break
                causa.append(siguiente.strip())
            return " ".join(causa)
    utiles = [l.strip() for l in lineas if l.strip()]
    return utiles[-1] if codigo != 0 and utiles else ""


def correr_fuente(nombre):
    orden, _ = FUENTES[nombre]
    entorno = {**os.environ, "PYTHONUTF8": "1"}
    try:
        r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno,
                           timeout=TOPE_DE_UNA_FUENTE)
    except subprocess.TimeoutExpired:
        return 0, 1, f"tardo mas de {TOPE_DE_UNA_FUENTE} s"
    salida = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if not l.startswith('{"ts"'))  # sin logs JSON
    cumplidas, total = leer_cifras(salida, r.returncode, "pytest" in orden)
    return cumplidas, total, primera_causa(salida, r.returncode) if cumplidas != total else ""


def puntuar(resultados):
    """[(criterio, puntos, evidencia)]: peso por la media de lo que cumple cada fuente."""
    filas = []
    for c in CRITERIOS:
        usadas = [f for f in c["fuentes"] if f in resultados]
        if not usadas:
            filas.append((c, 0.0, "sin evidencia"))
            continue
        fracciones = [resultados[f][0] / resultados[f][1] for f in usadas]
        evidencia = ", ".join(f"{f} {resultados[f][0]}/{resultados[f][1]}" for f in usadas)
        filas.append((c, c["peso"] * sum(fracciones) / len(fracciones), evidencia))
    return filas


def no_compensables_que_fallan(resultados):
    fallan = []
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue  # solo lo confirma el evaluador
        usadas = [f for f in nc["fuentes"] if f in resultados]
        rotas = [f for f in usadas if resultados[f][0] != resultados[f][1]]
        if not usadas:
            fallan.append((nc, "sin evidencia"))
        elif rotas:
            fallan.append((nc, "falla " + ", ".join(rotas)))
    return fallan


def decidir(puntaje, fallan, omitidas):
    if fallan:
        return "NO APRUEBA", "un criterio no compensable falla"
    if puntaje < UMBRAL:
        return "NO APRUEBA", f"el puntaje no llega a {UMBRAL}"
    if omitidas:
        return "PROVISIONAL", "faltan fuentes: " + ", ".join(omitidas)
    return "APRUEBA", f"puntaje de al menos {UMBRAL} y nada que falle"


def nota(puntaje):
    """Nota de 1,0 a 7,0 con 60 % de exigencia: UMBRAL puntos dan 4,0."""
    if puntaje < UMBRAL:
        return 1.0 + 3.0 * puntaje / UMBRAL
    return 4.0 + 3.0 * (puntaje - UMBRAL) / (100 - UMBRAL)


def confirma_el_evaluador():
    return [(nc["id"], nc["evaluador"]) for nc in NO_COMPENSABLES if "evaluador" in nc]


def entregables_que_faltan():
    faltan = []
    for nombre, archivos in ENTREGABLES:
        ausentes = [a for a in archivos if not Path(a).is_file()]
        if ausentes:
            faltan.append((nombre, ausentes))
    return faltan


def huella(resultados):
    return hashlib.sha256(json.dumps(resultados, sort_keys=True).encode()).hexdigest()[:12]


def informe(modo, resultados, filas, puntaje, fallan, veredicto):
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    lineas = ["# Informe del Gate 3", "", "Generado por `scripts/verificar_gate3.py --escribir`.", "",
              f"- Fecha: {datetime.date.today().isoformat()}", f"- Modo: {modo}",
              f"- Huella de la evidencia: {huella(resultados)}", f"- Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
              f"- Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos dan 4,0)",
              f"- Resultado: {veredicto[0]} ({veredicto[1]})", "",
              "## Criterios", "", "| ID | Criterio | Peso | Puntos | Evidencia |", "|---|---|---|---|---|"]
    lineas += [f"| {c['id']} | {c['nombre']} | {c['peso']} | {p:.1f} | {e} |" for c, p, e in filas]
    lineas += ["", "## No compensables", "", "| ID | Criterio | Estado |", "|---|---|---|"]
    for nc in NO_COMPENSABLES:
        estado = rotos.get(nc["id"], "cumple" if nc["fuentes"] else "lo confirma el evaluador")
        lineas.append(f"| {nc['id']} | {nc['nombre']} | {estado} |")
    lineas += ["", "## Lo que confirma el evaluador", "", "| ID | Qué confirma |", "|---|---|"]
    lineas += [f"| {i} | {q} |" for i, q in confirma_el_evaluador()]
    lineas += ["", "## Entregables", "", "| Entregable | Archivos |", "|---|---|"]
    lineas += [f"| {n} | {', '.join(a)} |" for n, a in ENTREGABLES]
    lineas += ["", "## Lo que este informe no demuestra", ""] + [f"- {l}" for l in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def imprimir(marca, nombre, detalle):
    print(textwrap.fill(f"{marca} {nombre} {detalle}", 90, subsequent_indent="      "))


def correr_todas(con_docker):
    resultados, omitidas = {}, []
    for nombre, (_, docker) in FUENTES.items():
        if docker and not con_docker:
            omitidas.append(nombre)
            imprimir("OMITE", nombre, "-> requiere Docker")
            continue
        if nombre in FUERA_DEL_REPO and not FUERA_DEL_REPO[nombre].is_file():
            omitidas.append(nombre)
            imprimir("OMITE", nombre, f"-> no existe {FUERA_DEL_REPO[nombre]} (fuera del repo)")
            continue
        cumplidas, total, causa = correr_fuente(nombre)
        resultados[nombre] = (cumplidas, total)
        imprimir("PASA " if cumplidas == total else "FALLA", nombre,
                 f"-> {cumplidas} de {total}" + (f": {causa}" if causa else ""))
    return resultados, omitidas


def main(argumentos):
    sys.stdout.reconfigure(errors="replace")
    con_docker = "--con-docker" in argumentos
    faltan = entregables_que_faltan()
    if faltan:
        for nombre, ausentes in faltan:
            imprimir("FALTA", nombre, "-> " + ", ".join(ausentes))
        print(f"\n{len(faltan)} de {len(ENTREGABLES)} entregables incompletos: no hay nada que evaluar")
        return 1
    resultados, omitidas = correr_todas(con_docker)
    filas = puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    print()
    for c, puntos, _ in filas:
        print(f"{c['id']} {c['nombre']:<42} {puntos:>4.1f} / {c['peso']}")
    print(f"\nPuntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})")
    print(f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos dan 4,0)")
    fallan = no_compensables_que_fallan(resultados)
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    for nc in NO_COMPENSABLES:
        if nc["fuentes"]:
            motivo = rotos.get(nc["id"])
            imprimir("FALLA" if motivo else "PASA ", nc["id"], nc["nombre"] + (f" -> {motivo}" if motivo else ""))
    for id_, que in confirma_el_evaluador():
        imprimir("EVALUA", id_, "-> " + que)
    veredicto = decidir(puntaje, fallan, omitidas)
    print()
    imprimir("Resultado:", veredicto[0], f"({veredicto[1]})")
    if "--escribir" in argumentos:
        INFORME.write_text(informe("con Docker" if con_docker else "sin Docker", resultados, filas, puntaje, fallan,
                                   veredicto), encoding="utf-8")
        print(f"escrito {INFORME}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(veredicto[0], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
