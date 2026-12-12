"""Esquema SQLite, filtros (vigencia D-01 y catalogo) y carga."""
import sqlite3
from collections import Counter
from datetime import datetime, timedelta

ESQUEMA = """
CREATE TABLE servicios (
    ruta TEXT PRIMARY KEY, servicio TEXT, variante TEXT, sentido TEXT,
    codigo_ts TEXT, codigo_usuario TEXT, tipo TEXT, operador TEXT);
CREATE TABLE frecuencias (
    codigo_ts TEXT, codigo_usuario TEXT, sentido TEXT, tipo_dia TEXT, franja TEXT,
    buses_hora REAL, intervalo_min REAL,
    PRIMARY KEY (codigo_ts, sentido, tipo_dia, franja));
CREATE TABLE paradas (
    codigo_ts TEXT, codigo_usuario TEXT, sentido TEXT, orden INTEGER, paradero TEXT,
    x REAL, y REAL, PRIMARY KEY (codigo_ts, sentido, orden));
CREATE TABLE programa (
    codigo_ts TEXT, sentido TEXT, tipo_dia TEXT, media_hora TEXT, salidas INTEGER,
    velocidad_kmh REAL, distancia_km REAL, PRIMARY KEY (codigo_ts, sentido, tipo_dia, media_hora));
CREATE TABLE lecturas (
    bus TEXT, fecha_gps TEXT, fecha_consulta TEXT, x REAL, y REAL, velocidad REAL,
    servicio TEXT, variante TEXT, sentido TEXT, codigo_ts TEXT,
    PRIMARY KEY (bus, fecha_gps));
CREATE TABLE alertas (
    origen TEXT, id TEXT, fecha_foto TEXT, fecha_generacion TEXT, servicio TEXT, codigo_ts TEXT,
    sentido TEXT, tipo TEXT, descripcion TEXT, texto TEXT, limite INTEGER,
    sin_transmision INTEGER, bus TEXT, operador TEXT, PRIMARY KEY (origen, id, fecha_foto));
CREATE TABLE conteos_foto (
    fecha_consulta TEXT PRIMARY KEY, buses INTEGER, validas INTEGER,
    obsoletas INTEGER, atrasadas INTEGER, fuera_catalogo INTEGER, invalidas INTEGER, repetidas INTEGER);
"""


OBSOLETA_DIAS = 7  # mas antigua que esto: GPS que no transmite (se cuenta aparte)


def clasificar(lectura, servicios_catalogo, vigencia_min):
    """D-01 y filtro de catalogo: 'valida', 'obsoleta', 'atrasada' o 'fuera_catalogo'."""
    gps = datetime.fromisoformat(lectura["fecha_gps"])
    consulta = datetime.fromisoformat(lectura["fecha_consulta"])
    if abs(consulta - gps) > timedelta(days=OBSOLETA_DIAS):
        return "obsoleta"
    if abs(consulta - gps) > timedelta(minutes=vigencia_min):
        return "atrasada"
    if lectura["servicio"] not in servicios_catalogo:
        return "fuera_catalogo"
    return "valida"


def _insertar(con, tabla, filas):
    if filas:
        columnas = list(filas[0])
        con.executemany(
            f"INSERT OR IGNORE INTO {tabla} ({', '.join(columnas)}) "
            f"VALUES ({', '.join('?' * len(columnas))})",
            [tuple(f[c] for c in columnas) for f in filas],
        )


def cargar(ruta_db, catalogo, frecuencias, paradas, fotos, alertas, vigencia_min, programa=()):
    """fotos: lista de (filas_lecturas, conteos_parser). Devuelve conteos por tabla y filtro."""
    con = sqlite3.connect(ruta_db)
    con.executescript(ESQUEMA)
    _insertar(con, "servicios", catalogo)
    _insertar(con, "frecuencias", frecuencias)
    _insertar(con, "paradas", paradas)
    _insertar(con, "programa", list(programa))

    ts_de = {}  # servicio normalizado (T506) -> codigo TS (506)
    for s in catalogo:
        ts_de.setdefault(s["servicio"], s["codigo_ts"])
    total = Counter()
    vistas = set()  # cada bus repite sus ultimas lecturas en varias fotos: se clasifica solo la primera vez
    for lecturas, conteos_parser in fotos:
        por_foto = Counter(invalidas=conteos_parser["lecturas_invalidas"] + conteos_parser["buses_mal_formados"])
        validas = []
        for lec in lecturas:
            if (lec["bus"], lec["fecha_gps"]) in vistas:
                por_foto["repetida"] += 1
                continue
            vistas.add((lec["bus"], lec["fecha_gps"]))
            clase = clasificar(lec, ts_de, vigencia_min)
            por_foto[clase] += 1
            if clase == "valida":
                validas.append({**lec, "codigo_ts": ts_de[lec["servicio"]]})
        _insertar(con, "lecturas", validas)
        if lecturas:
            _insertar(con, "conteos_foto", [{
                "fecha_consulta": lecturas[0]["fecha_consulta"],
                "buses": conteos_parser["buses"],
                "validas": por_foto["valida"],
                "obsoletas": por_foto["obsoleta"],
                "atrasadas": por_foto["atrasada"],
                "fuera_catalogo": por_foto["fuera_catalogo"],
                "invalidas": por_foto["invalidas"],
                "repetidas": por_foto["repetida"],
            }])
        total.update(por_foto)

    _insertar(con, "alertas", [{**a, "codigo_ts": ts_de.get(a["servicio"])} for a in alertas])
    con.commit()
    tablas = ("servicios", "frecuencias", "paradas", "programa", "lecturas", "alertas", "conteos_foto")
    resumen = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tablas}
    con.close()
    resumen["lecturas_obsoletas"] = total["obsoleta"]
    resumen["lecturas_atrasadas"] = total["atrasada"]
    resumen["lecturas_fuera_catalogo"] = total["fuera_catalogo"]
    resumen["lecturas_invalidas"] = total["invalidas"]
    resumen["lecturas_repetidas"] = total["repetida"]
    return resumen
