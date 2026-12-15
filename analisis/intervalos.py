"""Intervalos entre buses en un punto de control (D-03) y su cumplimiento (D-04)."""
from datetime import datetime, timedelta

RADIO_M = 150
SEPARA_VISITAS = timedelta(minutes=20)  # un mismo bus que vuelve a pasar es otra vuelta
TOLERANCIA = 0.2
MIN_INTERVALOS = 3


def punto_control(con, codigo_ts, sentido):
    """(x, y) de la parada de orden central de la variante base, o None si el servicio no tiene paradas."""
    paradas = con.execute("SELECT x, y FROM paradas WHERE codigo_ts = ? AND sentido = ? ORDER BY orden",
                          (codigo_ts, sentido)).fetchall()
    return paradas[len(paradas) // 2] if paradas else None


def pasos(lecturas, punto, radio_m=RADIO_M):
    """lecturas: (bus, fecha_gps iso, x, y, velocidad). Devuelve [(instante, bus)] ordenado: por cada visita
    de un bus al radio, el instante de su lectura mas cercana a la parada. Una visita en que el bus no se
    movio nunca (estacionado en un terminal) no es un paso."""
    cerca = sorted(
        (bus, datetime.fromisoformat(f), ((x - punto[0]) ** 2 + (y - punto[1]) ** 2) ** 0.5, vel)
        for bus, f, x, y, vel in lecturas
        if (x - punto[0]) ** 2 + (y - punto[1]) ** 2 <= radio_m ** 2
    )
    resultado, visita = [], []
    for lec in cerca + [(None, None, None, None)]:
        if visita and (lec[0] != visita[-1][0] or lec[1] - visita[-1][1] > SEPARA_VISITAS):
            if any(v[3] > 0 for v in visita):
                mejor = min(visita, key=lambda v: v[2])
                resultado.append((mejor[1], mejor[0]))
            visita = []
        if lec[0] is not None:
            visita.append(lec)
    return sorted(resultado)


def intervalos(pasos_ordenados):
    """[(instante del segundo paso, minutos)] entre pasos consecutivos de buses distintos."""
    return [(b[0], round((b[0] - a[0]).total_seconds() / 60, 2))
            for a, b in zip(pasos_ordenados, pasos_ordenados[1:]) if a[1] != b[1]]


def cumplimiento(pares, tolerancia=TOLERANCIA):
    """pares: [(intervalo_min, programado_min)]. % con |i - p| <= tolerancia * p; con menos de 3, datos insuficientes."""
    n = len(pares)
    if n < MIN_INTERVALOS:
        return {"estado": "datos_insuficientes", "intervalos": n}
    cumplen = sum(abs(i - p) <= tolerancia * p for i, p in pares)
    return {"estado": "ok", "intervalos": n, "cumplen": cumplen, "porcentaje": round(100 * cumplen / n, 1),
            "programado_min": round(sum(p for _, p in pares) / n, 1)}


def tipo_dia(instante):
    """Laboral, Sabado o Domingo. shortcut: los feriados cuentan como laborales; agregar calendario si se miden feriados."""
    return {5: "Sábado", 6: "Domingo"}.get(instante.weekday(), "Laboral")


def media_hora(instante):
    return f"{instante.hour:02d}:{30 * (instante.minute // 30):02d}"


def programado(con, codigo_ts, sentido, paso):
    """Intervalo programado (min) para un paso por el punto de control: 30 / salidas de la media hora en que el bus
    salio del terminal (paso - tiempo hasta la parada central, a la velocidad programada). None si no hay salidas."""
    sql = ("SELECT salidas, velocidad_kmh, distancia_km FROM programa "
           "WHERE codigo_ts = ? AND sentido = ? AND tipo_dia = ? AND media_hora = ?")
    fila = con.execute(sql, (codigo_ts, sentido, tipo_dia(paso), media_hora(paso))).fetchone()
    if fila and fila[1] > 0:
        salida = paso - timedelta(hours=fila[2] / 2 / fila[1])
        fila = con.execute(sql, (codigo_ts, sentido, tipo_dia(salida), media_hora(salida))).fetchone()
    return round(30 / fila[0], 2) if fila else None


def detalle(con, codigo_ts, sentido, desde, hasta):
    """(pasos [(instante, bus)], tramos [(instante, minutos, programado o None)]), o None sin punto de control."""
    punto = punto_control(con, codigo_ts, sentido)
    if punto is None:
        return None
    lecturas = con.execute(
        "SELECT bus, fecha_gps, x, y, velocidad FROM lecturas "
        "WHERE codigo_ts = ? AND sentido = ? AND fecha_gps BETWEEN ? AND ?",
        (codigo_ts, sentido, desde.isoformat(), hasta.isoformat())).fetchall()
    p = pasos(lecturas, punto)
    return p, [(t, m, programado(con, codigo_ts, sentido, t)) for t, m in intervalos(p)]


def medir(con, codigo_ts, sentido, desde, hasta):
    """Cumplimiento de un servicio-sentido entre dos instantes (datetime, hora de Santiago)."""
    d = detalle(con, codigo_ts, sentido, desde, hasta)
    if d is None:
        return {"estado": "sin_punto_control"}
    return cumplimiento([(m, p) for _, m, p in d[1] if p])
