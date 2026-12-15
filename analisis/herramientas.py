"""Herramientas que usa el agente (capa 4) y la API: devuelven datos y las secciones del corpus que los respaldan."""
import unicodedata
from datetime import date, datetime, time, timedelta

from analisis import intervalos as iv
from ingesta.indice import slug

NO_ENCONTRADO = {"codigo": "no_encontrado"}

# Anexo 3 del PO (formato con 'N° Periodo'): mismas medias horas en los 290 servicio-sentido que lo traen.
FRANJAS = {
    "Laboral": [("PRENOC1", "00:00"), ("NOC", "01:00"), ("TNOC", "05:30"), ("PMA", "06:30"), ("TPMA", "08:00"),
                ("FPMA", "09:30"), ("PMD", "12:30"), ("FPTA", "14:00"), ("PTA1", "16:30"), ("PTA2", "18:30"),
                ("FPNOC", "20:30"), ("PRENOC2", "22:00")],
    "Sábado": [("PRENOC SAB1", "00:00"), ("NOC SAB", "01:00"), ("TSAB MAÑ", "05:30"), ("PMA SAB", "06:30"),
               ("MAÑ SAB", "09:00"), ("PMD SAB", "12:00"), ("TARDE SAB", "15:00"), ("TSAB NOC", "19:30"),
               ("PRENOC SAB2", "22:00")],
    "Domingo": [("PRENOC DOM1", "00:00"), ("NOC DOM", "01:00"), ("TDOM MAÑ", "05:30"), ("MAÑ DOM", "07:30"),
                ("MED DOM", "13:00"), ("TAR DOM", "18:00"), ("TDOM NOC", "21:00"), ("PRENOC DOM2", "22:00")],
}


def _cita(archivo, titulo):
    return f"{archivo}#{slug(titulo)}"


FUENTES_CUMPLIMIENTO = [_cita("metodo.md", "Indicador de cumplimiento"),
                        _cita("metodo.md", "Frecuencia programada por media hora"),
                        _cita("fuentes.md", "Posiciones de buses")]


def _clave(texto):
    return " ".join(unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper().split())


def rango_franja(franja, dia):
    """(desde, hasta) de la franja en ese dia. ValueError si no existe o no es de ese tipo de dia."""
    tipo = iv.tipo_dia(datetime.combine(dia, time()))
    nombres = [n for n, _ in FRANJAS[tipo]]
    claves = [_clave(n) for n in nombres]
    if _clave(franja) not in claves:
        raise ValueError(f"franja desconocida para dia {tipo}: {franja}")
    i = claves.index(_clave(franja))
    inicio = datetime.combine(dia, time.fromisoformat(FRANJAS[tipo][i][1]))
    fin = (datetime.combine(dia, time.fromisoformat(FRANJAS[tipo][i + 1][1])) if i + 1 < len(nombres)
           else datetime.combine(dia + timedelta(days=1), time()))
    return inicio, fin - timedelta(seconds=1)


def resolver_servicio(con, codigo):
    """Codigo de usuario (506, B03) o TS (899) -> (codigo_ts, codigo_usuario), o None."""
    c = (codigo or "").strip().upper()
    fila = con.execute("SELECT codigo_ts, codigo_usuario FROM servicios WHERE UPPER(codigo_usuario) = ? "
                       "OR UPPER(codigo_ts) = ? ORDER BY UPPER(codigo_usuario) = ? DESC, codigo_ts LIMIT 1",
                       (c, c, c)).fetchone()
    return fila


def dia_de_datos(con):
    """Ultimo dia con lecturas: las respuestas se refieren a los datos cargados, no a 'hoy'."""
    fila = con.execute("SELECT MAX(fecha_gps) FROM lecturas").fetchone()
    return date.fromisoformat(fila[0][:10]) if fila and fila[0] else None


def recortar_a_datos(con, desde, hasta):
    """El rango informado es el que tiene lecturas: si los datos cubren 16:20-17:19, PTA1 se informa 16:30-17:19."""
    primera, ultima = con.execute("SELECT MIN(fecha_gps), MAX(fecha_gps) FROM lecturas").fetchone()
    if not primera:
        return desde, hasta
    nuevo_desde = max(desde, datetime.fromisoformat(primera).replace(second=0))
    nuevo_hasta = min(hasta, datetime.fromisoformat(ultima))
    return (nuevo_desde, nuevo_hasta) if nuevo_desde < nuevo_hasta else (desde, hasta)


def _rango(con, franja, dia):
    dia = dia or dia_de_datos(con)
    if franja:
        desde, hasta = rango_franja(franja, dia)
    else:
        desde, hasta = datetime.combine(dia, time()), datetime.combine(dia, time(23, 59, 59))
    return (dia, *recortar_a_datos(con, desde, hasta))


def consultar_cumplimiento(con, codigo, franja=None, dia=None):
    servicio = resolver_servicio(con, codigo)
    if servicio is None:
        return dict(NO_ENCONTRADO)
    dia, desde, hasta = _rango(con, franja, dia)
    return {
        "servicio": servicio[1], "codigo_ts": servicio[0], "dia": dia.isoformat(), "franja": franja,
        "desde": desde.isoformat(timespec="minutes"), "hasta": hasta.isoformat(timespec="minutes"),
        "sentidos": {s: iv.medir(con, servicio[0], s, desde, hasta) for s in ("I", "R")},
        "fuentes": FUENTES_CUMPLIMIENTO,
    }


def linea_de_tiempo(con, codigo, franja=None, dia=None):
    """Para la interfaz: por sentido, el cumplimiento, las horas de paso por el punto de control y cada intervalo
    con su programado. Sin identificadores de bus."""
    servicio = resolver_servicio(con, codigo)
    if servicio is None:
        return dict(NO_ENCONTRADO)
    dia, desde, hasta = _rango(con, franja, dia)
    sentidos = {}
    for s in ("I", "R"):
        d = iv.detalle(con, servicio[0], s, desde, hasta)
        if d is None:
            sentidos[s] = {"estado": "sin_punto_control", "pasos": [], "tramos": []}
            continue
        pasos, tramos = d
        sentidos[s] = {**iv.cumplimiento([(m, p) for _, m, p in tramos if p]),
                       "pasos": [t.isoformat(timespec="seconds") for t, _ in pasos],
                       "tramos": [{"hasta": t.isoformat(timespec="seconds"), "minutos": m, "programado_min": p}
                                  for t, m, p in tramos]}
    return {"servicio": servicio[1], "dia": dia.isoformat(), "franja": franja,
            "desde": desde.isoformat(timespec="minutes"), "hasta": hasta.isoformat(timespec="minutes"),
            "sentidos": sentidos, "fuentes": FUENTES_CUMPLIMIENTO}


def catalogo_interfaz(con):
    """Dia de los datos, sus franjas (marcando las que tienen lecturas) y los servicios con mas buses ese dia."""
    dia = dia_de_datos(con)
    tipo = iv.tipo_dia(datetime.combine(dia, time()))
    primera, ultima = con.execute("SELECT MIN(fecha_gps), MAX(fecha_gps) FROM lecturas WHERE fecha_gps >= ?",
                                  (dia.isoformat(),)).fetchone()
    franjas = []
    for nombre, _ in FRANJAS[tipo]:
        desde, hasta = rango_franja(nombre, dia)
        solape = (min(hasta, datetime.fromisoformat(ultima)) - max(desde, datetime.fromisoformat(primera))
                  if primera else timedelta(0))
        franjas.append({"nombre": nombre, "desde": desde.strftime("%H:%M"), "hasta": hasta.strftime("%H:%M"),
                        "minutos_datos": max(0, round(solape.total_seconds() / 60))})
    servicios = con.execute(
        "SELECT s.codigo_usuario FROM lecturas l JOIN servicios s ON s.codigo_ts = l.codigo_ts "
        "WHERE l.fecha_gps >= ? GROUP BY s.codigo_usuario ORDER BY COUNT(DISTINCT l.bus) DESC LIMIT 150",
        (dia.isoformat(),)).fetchall()
    return {"dia": dia.isoformat(), "tipo_dia": tipo, "franjas": franjas, "servicios": [c for c, in servicios]}


def listar_alertas(con, codigo):
    """Alertas de la ultima foto de alertas para el servicio, agrupadas por tipo. Sin patentes."""
    servicio = resolver_servicio(con, codigo)
    if servicio is None:
        return dict(NO_ENCONTRADO)
    foto = con.execute("SELECT MAX(fecha_foto) FROM alertas").fetchone()[0]
    filas = con.execute("SELECT tipo, descripcion, sentido, COUNT(*) FROM alertas WHERE codigo_ts = ? AND fecha_foto = ? "
                        "GROUP BY tipo, descripcion, sentido ORDER BY COUNT(*) DESC", (servicio[0], foto)).fetchall()
    return {"servicio": servicio[1], "codigo_ts": servicio[0], "foto": foto,
            "alertas": [{"tipo": t, "descripcion": d, "sentido": s, "cantidad": n} for t, d, s, n in filas],
            "fuentes": [_cita("fuentes.md", "Alertas")]}


def comparar_servicios(con, codigos, franja=None, dia=None):
    resultados = [consultar_cumplimiento(con, c, franja, dia) for c in codigos]
    return {"comparacion": resultados, "fuentes": FUENTES_CUMPLIMIENTO}
