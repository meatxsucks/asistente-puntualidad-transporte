"""Capa 4: agente con herramientas. Elige la herramienta segun la interpretacion y redacta solo con sus datos.

Devuelve (respuesta, fuentes, datos): `datos` es lo que la capa 5 usa para comprobar las cifras.
"""
from analisis import herramientas as h
from servicio import datos as db
from servicio import recuperacion

SIN_INFO = "No encuentro esa informacion"
SENTIDO = {"I": "ida", "R": "regreso"}


def _hora(iso):
    return iso[11:16]


def _intervalos(n):
    return f"{n} intervalo medido" if n == 1 else f"{n} intervalos medidos"


def _resumen(texto, maximo=400):
    """Primeras oraciones de la seccion, hasta ~maximo caracteres."""
    if len(texto) <= maximo:
        return texto
    corte = texto.rfind(". ", 0, maximo)
    return texto[:corte + 1] if corte > 0 else texto[:maximo]


def _cumplimiento_texto(r, sentido=None):
    partes = []
    for s, m in r["sentidos"].items():
        if sentido and s != sentido:
            continue
        if m.get("estado") == "ok":
            partes.append(f"de {SENTIDO[s]} cumple en {m['porcentaje']} % de {_intervalos(m['intervalos'])} "
                          f"({m['cumplen']} dentro de la tolerancia; programado cada {m['programado_min']} min)")
        elif m.get("estado") == "datos_insuficientes":
            partes.append(f"de {SENTIDO[s]}: datos insuficientes ({_intervalos(m['intervalos'])})")
        else:
            partes.append(f"de {SENTIDO[s]}: sin datos")
    rango = f"{r['franja'] or 'el dia'} del {r['dia']} ({_hora(r['desde'])} a {_hora(r['hasta'])})"
    return f"Servicio {r['servicio']}, {rango}: " + "; ".join(partes) + "."


def _alertas_texto(r):
    foto = r["foto"] or ""
    legible = f"{foto[:4]}-{foto[4:6]}-{foto[6:8]} {foto[8:10]}:{foto[10:12]}" if len(foto) >= 12 else "sin fecha"
    if not r["alertas"]:
        return f"Servicio {r['servicio']}: sin alertas en la ultima foto ({legible}).", legible
    detalle = "; ".join(f"{a['cantidad']} {a['tipo']} ({a['descripcion'] or 'sin descripcion'})"
                        f"{' de ' + SENTIDO[a['sentido']] if a['sentido'] in SENTIDO else ''}" for a in r["alertas"])
    return f"Servicio {r['servicio']}, ultima foto de alertas ({legible}): {detalle}.", legible


def responder(interpretacion, pregunta):
    i = interpretacion
    if i.metrica == "metodo":
        citas = recuperacion.buscar(pregunta, k=1)
        texto = _resumen(recuperacion.texto_seccion(citas[0])) if citas else ""
        return (texto, citas, texto) if texto else (SIN_INFO, [], None)
    if not i.servicios:
        return SIN_INFO, [], None
    with db.conectar() as con:
        try:
            if i.metrica == "alertas":
                r = h.listar_alertas(con, i.servicios[0])
                if r.get("codigo") == "no_encontrado":
                    return SIN_INFO, [], None
                texto, legible = _alertas_texto(r)
                return texto, r["fuentes"], {**r, "foto_legible": legible}
            if i.metrica == "comparar":
                r = h.comparar_servicios(con, i.servicios, i.franja)
                if any(c.get("codigo") == "no_encontrado" for c in r["comparacion"]):
                    return SIN_INFO, [], None
                return " ".join(_cumplimiento_texto(c, i.sentido) for c in r["comparacion"]), r["fuentes"], r
            r = h.consultar_cumplimiento(con, i.servicios[0], i.franja)
        except ValueError:  # franja que no existe para el tipo de dia de los datos
            return SIN_INFO, [], None
    if r.get("codigo") == "no_encontrado":
        return SIN_INFO, [], None
    return _cumplimiento_texto(r, i.sentido), r["fuentes"], r
