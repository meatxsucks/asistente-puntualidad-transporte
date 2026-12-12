"""Parsers de las 4 fuentes: posiciones, alertas, catalogo y programa de operacion.

Cada parser devuelve (filas, conteos). Los conteos dicen cuanto se descarto y por que;
nunca se registra el contenido de las filas.
"""
import csv
import hashlib
import io
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import openpyxl

from ingesta.codigos import normalizar, sentido, separar_ruta
from ingesta.geo import latlon_a_utm

CAMPOS_LECTURA = 12
FORMATO_GPS = "%d-%m-%Y %H:%M:%S"
FORMATO_CONSULTA = "%Y%m%d%H%M%S"
CATALOGO = ["CODIGO_USUARIO", "CODIGO_MTT", "CODIGO_RUTA", "SERVICIO_DECO", "TIPO_SERVICIO", "CLI_DSC"]
HASH = re.compile(r"^[0-9a-f]{10}$")
SANTIAGO = ZoneInfo("America/Santiago")


def hash_patente(patente):
    """sha256(patente)[:10] (D-05). Si ya viene con hash (lo hace el colector), se deja igual."""
    p = (patente or "").strip()
    if HASH.match(p):
        return p
    return hashlib.sha256(p.upper().encode()).hexdigest()[:10]


def utc_a_local(fecha):
    """El GPS y las alertas vienen en UTC; fecha_consulta y el programa de operacion, en hora de Santiago."""
    return fecha.replace(tzinfo=timezone.utc).astimezone(SANTIAGO).replace(tzinfo=None)


def _fecha(texto, formato):
    try:
        return datetime.strptime(texto.strip(), formato)
    except (ValueError, AttributeError):
        return None


# ---------- posiciones ----------
def parse_posiciones(datos):
    """{"fecha_consulta": "aaaammddHHMMSS", "posiciones": ["12 campos;12 campos;..."]}.

    Cada string es un bus con entre 1 y 4 lecturas pegadas con ";". Devuelve una fila por lectura.
    fecha_consulta viene en hora local y fecha_gps en UTC: se pasa a hora local.
    Aqui no se filtra vigencia ni catalogo: eso es de filtros.py, con el catalogo cargado.
    """
    conteos = Counter()
    consulta = _fecha(datos.get("fecha_consulta", ""), FORMATO_CONSULTA)
    if consulta is None:
        conteos["fotos_invalidas"] += 1
        return [], conteos
    filas = []
    for bus in datos.get("posiciones", []):
        campos = bus.split(";")
        if len(campos) % CAMPOS_LECTURA == 1 and not campos[-1].strip():
            campos.pop()  # ';' final que pone la fuente; un ultimo campo vacio si se conserva
        if len(campos) % CAMPOS_LECTURA:
            conteos["buses_mal_formados"] += 1
            continue
        conteos["buses"] += 1
        for i in range(0, len(campos), CAMPOS_LECTURA):
            c = [v.strip() for v in campos[i:i + CAMPOS_LECTURA]]
            fecha_gps = _fecha(c[0], FORMATO_GPS)
            try:
                lat, lon, velocidad = float(c[2]), float(c[3]), float(c[4])
            except ValueError:
                fecha_gps = None
            if fecha_gps is None:
                conteos["lecturas_invalidas"] += 1
                continue
            ruta = separar_ruta(c[10])
            x, y = latlon_a_utm(lat, lon)
            filas.append({
                "fecha_consulta": consulta.isoformat(),
                "fecha_gps": utc_a_local(fecha_gps).isoformat(),
                "bus": hash_patente(c[1]),
                "x": round(x, 1),
                "y": round(y, 1),
                "velocidad": velocidad,
                "servicio": ruta[0] if ruta else normalizar(c[7]),
                "variante": ruta[1] if ruta else None,
                "sentido": ruta[2] if ruta else sentido(c[8]),
            })
            conteos["lecturas"] += 1
    return filas, conteos


# ---------- alertas ----------
def parse_alertas(datos, fecha_foto=None):
    """{"cantidadRegistros", "estado", "mensaje", "registros": [{datoalerta, ..., vallimite}]}.

    textoalerta puede venir truncado: se guarda tal cual. Alerta-09 = sin transmision.
    Clave unica: origen + id. Las fechas vienen en ISO UTC ("2026-02-16T14:58:13.000Z").
    Los campos nulos no vienen en la respuesta.
    """
    conteos = Counter()
    if datos.get("estado") != 1:
        conteos["respuestas_con_error"] += 1
        return [], conteos
    filas = []
    for r in datos.get("registros", []):
        try:
            limite = int(float(r.get("vallimite"))) if r.get("vallimite") not in (None, "") else None
        except (TypeError, ValueError):
            limite = None
        tipo = " ".join(str(r.get(k) or "") for k in ("tipo", "desccorta", "datoalerta"))
        ruta = separar_ruta(r.get("servicio"))
        try:
            generacion = utc_a_local(datetime.fromisoformat(str(r.get("fechageneracion"))).replace(tzinfo=None)).isoformat()
        except ValueError:
            generacion = None
        filas.append({
            "origen": str(r.get("origen") or ""),
            "id": str(r.get("id")),
            "fecha_foto": fecha_foto,
            "fecha_generacion": generacion,
            "servicio": ruta[0] if ruta else normalizar(r.get("servicio")),
            "sentido": sentido(r.get("sentido")) or (ruta[2] if ruta else None),
            "tipo": normalizar(r.get("tipo")),
            "descripcion": (r.get("desccorta") or "").strip(),
            "texto": (r.get("textoalerta") or "").strip(),
            "limite": limite,
            "sin_transmision": int("ALERTA-09" in (normalizar(tipo) or "")),
            "bus": hash_patente(r.get("patente")) if r.get("patente") else None,
            "operador": str(r.get("operador") or "").strip(),
        })
        conteos["alertas"] += 1
    return filas, conteos


# ---------- catalogo ----------
def _campos_catalogo(linea):
    """Separa una linea del CSV; si las comillas estan rotas, corta por ';' y limpia comillas."""
    campos = next(csv.reader([linea], delimiter=";"), [])
    if len(campos) != len(CATALOGO) or any(";" in c for c in campos):
        campos = [c.strip().strip('"') for c in linea.split(";")]
    return [c.strip() for c in campos]


def parse_catalogo(texto):
    """CSV con ';' y comillas inconsistentes. CODIGO_RUTA = '<servicio> <variante><sentido>'."""
    conteos = Counter()
    lineas = [ln for ln in io.StringIO(texto).read().splitlines() if ln.strip()]
    filas = []
    for linea in lineas[1:]:
        c = _campos_catalogo(linea)
        if len(c) != len(CATALOGO):
            conteos["filas_descartadas"] += 1
            continue
        ruta = separar_ruta(c[2])
        if ruta is None and separar_ruta(c[1]):  # CODIGO_MTT y CODIGO_RUTA intercambiados
            c[1], c[2] = c[2], c[1]
            ruta = separar_ruta(c[2])
            conteos["filas_corregidas"] += 1
        if ruta is None:
            conteos["filas_descartadas"] += 1
            continue
        filas.append({
            "ruta": "".join(ruta),
            "servicio": ruta[0],
            "variante": ruta[1],
            "sentido": ruta[2],
            "codigo_ts": normalizar(c[1]),
            "codigo_usuario": normalizar(c[0]),
            "tipo": " ".join(c[4].upper().split()),
            "operador": c[5],
        })
        conteos["rutas"] += 1
    return filas, conteos


# ---------- programa de operacion ----------
def parse_frecuencias(ruta_xlsx):
    """Hoja 'Frec(...)' de 20-Consolidado-Parametros: buses por hora por franja.

    Fila 2: tipo de dia (Laboral, Sabado, Domingo) en la primera columna de cada bloque.
    Fila 3: nombre de la franja. Desde la fila 4: A=UN, B=Codigo TS, C=Codigo Usuario, D=Ida/Ret.
    """
    conteos = Counter()
    wb = openpyxl.load_workbook(ruta_xlsx, read_only=True, data_only=True)
    hoja = next(ws for ws in wb.worksheets if ws.title.startswith("Frec("))
    filas_xlsx = list(hoja.iter_rows(values_only=True))
    wb.close()
    franjas = filas_xlsx[2]
    tipos, actual = [], None
    for j in range(len(franjas)):  # la fila 2 puede venir recortada si sus ultimas celdas estan vacias
        v = filas_xlsx[1][j] if j < len(filas_xlsx[1]) else None
        actual = v.strip() if isinstance(v, str) and v.strip() else actual
        tipos.append(actual)
    filas = []
    for r in filas_xlsx[3:]:
        if not isinstance(r[0], (int, float)):  # pie de pagina o fila vacia
            conteos["filas_sin_servicio"] += 1
            continue
        codigo_ts, usuario, sen = normalizar(r[1]), normalizar(r[2]), sentido(r[3])
        for j in range(5, len(r)):
            if not franjas[j]:
                continue
            v = r[j]
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                if v not in (None, ""):
                    conteos["celdas_no_numericas"] += 1  # p. ej. una hora '00:30:00'
                continue
            if v <= 0:
                continue  # sin servicio en esa franja
            filas.append({
                "codigo_ts": codigo_ts,
                "codigo_usuario": usuario,
                "sentido": sen,
                "tipo_dia": tipos[j],
                "franja": str(franjas[j]).strip(),
                "buses_hora": float(v),
                "intervalo_min": round(60 / float(v), 2),
            })
            conteos["frecuencias"] += 1
    return filas, conteos


def parse_paradas(ruta_xlsx):
    """Consolidado Registro-Paradas (primera hoja = periodo vigente). Solo la variante base."""
    conteos = Counter()
    wb = openpyxl.load_workbook(ruta_xlsx, read_only=True, data_only=True)
    filas_xlsx = list(wb.worksheets[0].iter_rows(values_only=True))
    wb.close()
    col = {" ".join(str(n).split()): i for i, n in enumerate(filas_xlsx[0]) if n}  # 'Orden\nCirc.', dobles espacios
    filas = []
    ancho = len(filas_xlsx[0])
    for r in filas_xlsx[1:]:
        r = tuple(r) + (None,) * (ancho - len(r))  # filas recortadas si sus ultimas celdas estan vacias
        codigo_ts = normalizar(r[col["Código TS"]])
        if codigo_ts is None:
            conteos["filas_vacias"] += 1
            continue
        if r[col["Varian-te"]] not in (None, ""):
            conteos["variantes_no_base"] += 1
            continue
        x, y = r[col["x"]], r[col["y"]]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (x, y)):
            conteos["sin_coordenadas"] += 1  # None o '#REF!'
            continue
        filas.append({
            "codigo_ts": codigo_ts,
            "codigo_usuario": normalizar(r[col["Código Usuario"]]),
            "sentido": sentido(r[col["Sentido Servicio"]]),
            "orden": int(r[col["Orden Circ."]]),
            "paradero": normalizar(r[col["Código paradero Usuario"]]),
            "x": float(x),
            "y": float(y),
        })
        conteos["paradas"] += 1
    return filas, conteos


# ---------- programa de operacion por media hora (Anexo 3) ----------
def parse_programa(rutas_xlsx):
    """Anexo 3 'Parametros' de cada unidad: salidas programadas por servicio, sentido, tipo de dia y media hora.

    Hay dos versiones del formato ('UNIDAD DE SERVICIO' o 'Unidad de Negocio', con o sin tildes):
    los encabezados se comparan en mayusculas, sin tildes y con espacios simples.
    Solo se guardan las medias horas con salidas > 0.
    """
    def clave(n):  # 'N° Salidas' -> 'N SALIDAS'
        return " ".join(unicodedata.normalize("NFKD", str(n)).encode("ascii", "ignore").decode().upper().split())

    conteos, filas = Counter(), []
    for ruta in rutas_xlsx:
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        hoja = wb["Parámetros"] if "Parámetros" in wb.sheetnames else wb.worksheets[0]
        col = None
        for r in hoja.iter_rows(values_only=True):
            if col is None:
                if r and len(r) > 1 and r[0] and clave(r[1] or "") == "CODIGO TS SERVICIO":
                    col = {clave(n): i for i, n in enumerate(r) if n}
                continue
            if not r or r[col["CODIGO TS SERVICIO"]] is None:
                continue
            mh, salidas = r[col["MH"]], r[col["N SALIDAS"]]
            if not isinstance(salidas, (int, float)) or salidas <= 0:
                conteos["medias_horas_sin_salidas"] += 1
                continue
            filas.append({
                "codigo_ts": normalizar(r[col["CODIGO TS SERVICIO"]]),
                "sentido": sentido(r[col["SENTIDO"]]),
                "tipo_dia": str(r[col["TIPO DIA"]]).strip(),
                "media_hora": mh.strftime("%H:%M") if hasattr(mh, "strftime") else str(mh)[:5],
                "salidas": int(salidas),
                "velocidad_kmh": float(r[col["VELOCIDAD (KM/HRA)"]] or 0),
                "distancia_km": float(r[col["DISTANCIA BASE (KM)"]] or 0),
            })
            conteos["medias_horas"] += 1
        wb.close()
        conteos["archivos"] += 1
    return filas, conteos
