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
    """Minutos entre pasos consecutivos de buses distintos."""
    return [round((b[0] - a[0]).total_seconds() / 60, 2)
            for a, b in zip(pasos_ordenados, pasos_ordenados[1:]) if a[1] != b[1]]


def cumplimiento(intervalos_min, programado_min, tolerancia=TOLERANCIA):
    """% de intervalos con |i - programado| <= tolerancia * programado; con menos de 3, datos insuficientes."""
    n = len(intervalos_min)
    if n < MIN_INTERVALOS:
        return {"estado": "datos_insuficientes", "intervalos": n}
    cumplen = sum(abs(i - programado_min) <= tolerancia * programado_min for i in intervalos_min)
    return {"estado": "ok", "intervalos": n, "cumplen": cumplen, "porcentaje": round(100 * cumplen / n, 1),
            "programado_min": programado_min}
