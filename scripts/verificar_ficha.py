"""Verifica el formato de docs/ficha_diseno_funcional.md (adaptado del Bloque 34).

Uso, desde la raiz del repo: python scripts/verificar_ficha.py
"""
import os
import re
import sys
import unicodedata

RUTA = "docs/ficha_diseno_funcional.md"
SECCIONES = {1: "problema", 2: "requerimientos", 3: "arquitectura", 4: "criterios", 5: "plan"}
REVISION = "docs/revision_alcance.md"
MAX_IMPRESCINDIBLES = 5
MIN_HITOS, MAX_HITOS = 3, 6
HORAS_DISPONIBLES = 39
MAX_HORAS_HITOS = round(0.7 * HORAS_DISPONIBLES, 1)  # regla 70/30: 27,3 h
PALABRAS_SOLUCION = ["chatbot", "rag", "modelo", "inteligencia artificial", "llm"]
CAJONES = ("Imprescindible", "Deseable", "Fuera de alcance")
NUMERO = r"(\d+(?:[.,]\d+)?)"
ID = r"RNF-\d{2}|RF-\d{2}"


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower()


def leer_secciones(texto):
    secciones = {}
    for bloque in re.split(r"(?m)^## ", texto)[1:]:
        encabezado, _, cuerpo = bloque.partition("\n")
        m = re.match(r"(\d)\.", encabezado.strip())
        if m:
            secciones[int(m.group(1))] = (normalizar(encabezado), cuerpo.strip())
    return secciones


def a_numero(texto):
    return float(texto.replace(",", "."))


def cargar(texto):
    """Extrae RF, RNF, cajones, CA e hitos (lo que hacia ficha_datos.py)."""
    secciones = leer_secciones(texto)
    req, cuerpo4, cuerpo5 = (secciones.get(n, ("", ""))[1] for n in (2, 4, 5))
    ficha = {
        "rf": dict(re.findall(r"(?m)^- (RF-\d{2}): (.+)$", req)),
        "rnf": dict(re.findall(r"(?m)^- (RNF-\d{2}): (.+)$", req)),
        "cajones": {},
        "criterios": [],
        "hitos": [],
    }
    for nombre in CAJONES:
        m = re.search(rf"(?m)^{nombre}:\s*(.*)$", req)
        ficha["cajones"][nombre] = re.findall(r"RF-\d{2}", m.group(1)) if m else None
    for id_, cubre, texto_ca in re.findall(r"(?m)^- (CA-\d{2}) \(([^)]*)\): (.+)$", cuerpo4):
        ficha["criterios"].append({"id": id_, "cubre": re.findall(ID, cubre), "texto": texto_ca})
    for clave, etiqueta in (("disponibles", "Horas disponibles"), ("margen", "Margen de imprevistos")):
        m = re.search(rf"(?m)^{etiqueta}:\s*{NUMERO} h", cuerpo5)
        ficha[clave] = a_numero(m.group(1)) if m else None
    for id_, horas, resto in re.findall(rf"(?m)^- (H\d+) \({NUMERO} h\): (.+)$", cuerpo5):
        m = re.search(r"Cubre:(.*?)Se comprueba con:(.*)$", resto)
        ficha["hitos"].append({
            "id": id_,
            "horas": a_numero(horas),
            "funciona": "y funciona" in resto,
            "cubre": re.findall(ID, m.group(1)) if m else [],
            "criterios": re.findall(r"CA-\d{2}", m.group(2)) if m else [],
        })
    return ficha


def verificar(texto):
    errores = []
    secciones = leer_secciones(texto)
    for numero, clave in SECCIONES.items():
        if numero not in secciones or clave not in secciones[numero][0]:
            errores.append(f"falta la seccion {numero} ({clave})")
        elif "[COMPLETAR" in secciones[numero][1] or "[PENDIENTE" in secciones[numero][1]:
            errores.append(f"la seccion {numero} todavia tiene marcas sin completar")
    if errores:
        return errores

    problema = normalizar(secciones[1][1])
    for palabra in PALABRAS_SOLUCION:
        if re.search(rf"\b{palabra}\b", problema):
            errores.append(f"el problema menciona la solucion ('{palabra}')")
    for pregunta, patron in (("cuanto cuesta", r"estimacion"), ("resultado esperado", r"resultado")):
        if not re.search(patron, problema):
            errores.append(f"el problema no dice {pregunta}")

    f = cargar(texto)
    rf, rnf, cajones = f["rf"], f["rnf"], f["cajones"]
    if len(rf) < 3:
        errores.append(f"hay {len(rf)} RF y se piden al menos 3")
    if len(rnf) < 2:
        errores.append(f"hay {len(rnf)} RNF y se piden al menos 2")
    for rid, t in rnf.items():
        t = normalizar(t)
        if not re.search(r"\d", t):
            errores.append(f"{rid} no tiene ningun numero: no se puede comprobar")
        if "umbral" not in t or "conjunto de prueba" not in t:
            errores.append(f"{rid} debe declarar 'Umbral:' y 'Conjunto de prueba:'")

    for nombre, ids in cajones.items():
        if ids is None:
            errores.append(f"falta la linea '{nombre}:' en el alcance")
    imprescindibles = cajones["Imprescindible"] or []
    if not imprescindibles:
        errores.append("el MVP no tiene ningun RF imprescindible")
    if len(imprescindibles) > MAX_IMPRESCINDIBLES:
        errores.append(f"el MVP tiene {len(imprescindibles)} imprescindibles (maximo {MAX_IMPRESCINDIBLES})")
    clasificados = [r for ids in cajones.values() for r in (ids or [])]
    for rid in set(clasificados) - set(rf):
        errores.append(f"{rid} aparece en el alcance pero no esta definido")
    for rid in rf:
        if clasificados.count(rid) != 1:
            errores.append(f"{rid} debe estar en exactamente un cajon (esta en {clasificados.count(rid)})")
    m = re.search(r"(?m)^Fuera de alcance:\s*(.*)$", secciones[2][1])
    for rid in cajones["Fuera de alcance"] or []:
        if not re.search(rf"{rid} \([^)]+\)", m.group(1)):
            errores.append(f"{rid} esta fuera de alcance sin motivo entre parentesis")

    imagenes = re.findall(r"docs/[\w\-./]+\.(?:png|jpg|jpeg)", secciones[3][1])
    if not imagenes:
        errores.append("la seccion 3 no referencia ningun diagrama en docs/")
    for ruta in imagenes:
        if not os.path.exists(ruta):
            errores.append(f"el diagrama {ruta} no existe en el repositorio")

    criterios = f["criterios"]
    ids_ca = {c["id"] for c in criterios}
    if not criterios:
        errores.append("la seccion 4 no tiene criterios '- CA-NN (RF-NN): ...'")
    cubiertos = {r for c in criterios for r in c["cubre"]}
    for c in criterios:
        for r in c["cubre"]:
            if r not in rf and r not in rnf:
                errores.append(f"{c['id']} cubre {r}, que no esta definido")
    for r in list(imprescindibles) + list(rnf):
        if r not in cubiertos:
            errores.append(f"{r} no tiene criterio de aceptacion")
    if not any("caso negativo" in normalizar(c["texto"]) for c in criterios):
        errores.append("ningun CA es un caso negativo (marcalo con 'Caso negativo.')")

    if f["disponibles"] != HORAS_DISPONIBLES:
        errores.append(f"falta 'Horas disponibles: {HORAS_DISPONIBLES} h'")
    if f["margen"] is None:
        errores.append("falta 'Margen de imprevistos: N h'")
    hitos = f["hitos"]
    if not hitos:
        errores.append("la seccion 5 no tiene hitos '- H1 (N h): ...'")
    total = sum(h["horas"] for h in hitos)
    if total > MAX_HORAS_HITOS:
        errores.append(f"los hitos suman {total:g} h (maximo {MAX_HORAS_HITOS:g} h, regla 70/30)")
    if f["disponibles"] and f["margen"] is not None and total > f["disponibles"] - f["margen"]:
        errores.append(f"los hitos suman {total:g} h y el tope es {f['disponibles'] - f['margen']:g} h")
    for h in hitos:
        if not h["funciona"]:
            errores.append(f"{h['id']} no termina en algo que funciona ('y funciona')")
        if not h["cubre"] or not h["criterios"]:
            errores.append(f"{h['id']} debe tener 'Cubre:' y 'Se comprueba con:'")
        for ca in set(h["criterios"]) - ids_ca:
            errores.append(f"{h['id']} se comprueba con {ca}, que no existe")
    en_hitos = {r for h in hitos for r in h["cubre"]}
    for r in list(imprescindibles) + list(rnf):
        if r not in en_hitos:
            errores.append(f"{r} no esta en ningun hito")

    # Reglas copiadas de Accenture_IA/src/ficha/verificar_ficha_completa.py
    if not MIN_HITOS <= len(hitos) <= MAX_HITOS:
        errores.append(f"hay {len(hitos)} hitos y se piden entre {MIN_HITOS} y {MAX_HITOS}")
    mal_ca = len(re.findall(r"(?m)^- CA", secciones[4][1])) - len(criterios)
    if mal_ca:
        errores.append(f"{mal_ca} criterio(s) no siguen el formato '- CA-NN (RF-NN): texto'")
    mal_h = len(re.findall(r"(?m)^- H\d", secciones[5][1])) - len(hitos)
    if mal_h:
        errores.append(f"{mal_h} hito(s) no siguen el formato '- H1 (N h): ... Cubre: ... Se comprueba con: ...'")
    for ca in sorted(ids_ca - {c for h in hitos for c in h["criterios"]}):
        errores.append(f"{ca} no lo comprueba ningun hito")
    return errores


def verificar_revision(texto):
    """Formato de docs/revision_alcance.md que exige verificar_ficha_completa.py."""
    hallazgos = re.findall(r"(?m)^- Hallazgo \d+(?: \([^)]*\))?: .+$", texto)
    decisiones = re.findall(r"(?m)^  Decisión: (?:aceptado|rechazado|aplazado)\b", texto)
    errores = []
    if len(hallazgos) < 2:
        errores.append(f"hay {len(hallazgos)} hallazgos y se piden 2")
    if len(decisiones) != len(hallazgos):
        errores.append("cada hallazgo necesita su linea '  Decisión: aceptado|rechazado|aplazado'")
    return errores


if __name__ == "__main__":
    if not os.path.exists(RUTA):
        sys.exit(f"No existe {RUTA}. Ejecuta el script desde la raiz del repositorio.")
    with open(RUTA, encoding="utf-8") as archivo:
        texto = archivo.read()
    errores = verificar(texto)
    if not os.path.exists(REVISION):
        errores.append(f"falta {REVISION}: registra la revision cruzada")
    else:
        with open(REVISION, encoding="utf-8") as archivo:
            errores += verificar_revision(archivo.read())
    for error in errores:
        print("ERROR:", error)
    if errores:
        print(f"\n{len(errores)} problema(s) por resolver")
        sys.exit(1)
    f = cargar(texto)
    print(
        f"Ficha verificada: {len(f['rf'])} RF, {len(f['rnf'])} RNF, {len(f['criterios'])} CA, "
        f"{len(f['hitos'])} hitos ({sum(h['horas'] for h in f['hitos']):g} h de {MAX_HORAS_HITOS:g} h)"
    )
