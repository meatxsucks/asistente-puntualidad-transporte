"""Genera tests/fixtures/ con semilla fija: datos sinteticos en los formatos reales (D-02).

Uso, desde la raiz del repo: python scripts/generar_fixtures.py

Escenario: jueves 3 de diciembre de 2026 (laboral), de 07:00 a 07:59, una foto por minuto.
- 506 Ida: 10 buses con intervalos de salida conocidos (programado: 7,5 buses/h = 8 min en PMA).
- 506 Ret: solo 2 buses (caso "datos insuficientes").
- B99 Ida: 4 buses.
Casos sucios: lecturas de 2019 (obsoletas), velocidad 0, codigos en minuscula y con espacios,
un servicio TS fuera de catalogo, un bus mal formado, un bus con 1 lectura y sentido vacio,
una lectura con fecha vacia, 2 filas sucias en el catalogo,
una celda con hora en vez de frecuencia, paradas sin coordenadas o con #REF!.
Las patentes son ficticias (TEST01, TEST02...). El GPS y las alertas van en UTC, como la fuente;
fecha_consulta va en hora de Santiago.
"""
import json
import random
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ingesta.geo import latlon_a_utm  # noqa: E402
from ingesta.parsers import SANTIAGO  # noqa: E402

SEMILLA = 20261203
DESTINO = Path("tests/fixtures")
INICIO = datetime(2026, 12, 3, 7, 0, 0)
FOTOS = 60
VELOCIDAD_M_MIN = 333  # 20 km/h
OPERADOR = "U9 - Operador Sintetico"

FRANJAS = ["PRENOC1", "NOC", "TNOC", "PMA", "TPMA", "FPMA", "PMD", "FPTA", "PTA1", "PTA2", "FPNOC", "PRENOC2",
           "PRENOC SAB1", "NOC SAB", "TSAB MAÑ", "PMA SAB", "MAÑ SAB", "PMD SAB", "TARDE SAB", "TSAB NOC", "PRENOC SAB2",
           "PRENOC DOM1", "NOC DOM", "TDOM MAÑ", "MAÑ DOM", "MED DOM", "TAR DOM", "TDOM NOC", "PRENOC DOM2"]
ENCABEZADO_PARADAS = ["Orden\nCirc.", "Código TS", "Código Usuario", "Sentido Servicio", "Varian-te", "UN",
                      "Código paradero TS", "Código  paradero Usuario", "Comuna", "Eje", "Desde ( Cruce 1)",
                      "Hacia ( Cruce 2)", "x", "y", "Nombre Paradero", "Operación con Zona Paga", "Paradas con Excepciones"]

# Recorridos en linea recta (lat, lon) y paradas cada ~1,2 km
RECORRIDOS = {
    ("506", "I"): ((-33.4400, -70.7000), (-33.4400, -70.5900)),
    ("506", "R"): ((-33.4400, -70.5900), (-33.4400, -70.7000)),
    ("899", "I"): ((-33.4000, -70.6500), (-33.4800, -70.6500)),
}
SALIDAS = {  # minutos de salida desde la cabecera, relativos a las 06:40
    ("506", "I"): [0, 8, 16, 25, 32, 44, 52, 56, 64, 74, 82],  # intervalos 8,8,9,7,12,8,4,8,10,8
    ("506", "R"): [30, 41],
    ("899", "I"): [10, 22, 33, 47],
}
USUARIO = {"506": "506", "899": "B99"}


def punto(recorrido, d_m):
    """Punto a d_m metros del inicio, interpolado en lat/lon (sirve en tramos cortos)."""
    (la1, lo1), (la2, lo2) = recorrido
    x1, y1 = latlon_a_utm(la1, lo1)
    x2, y2 = latlon_a_utm(la2, lo2)
    largo = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    f = max(0.0, min(1.0, d_m / largo))
    return la1 + (la2 - la1) * f, lo1 + (lo2 - lo1) * f, largo


def utc(fecha):
    return fecha.replace(tzinfo=SANTIAGO).astimezone(timezone.utc)


def lectura(fecha, patente, lat, lon, vel, servicio, sentido, ruta):
    """12 campos: fecha GPS (UTC), patente, lat, lon, velocidad, direccion, operador, servicio, sentido,
    ruta de consola, ruta en sinoptico, fecha de insercion (UTC)."""
    f = utc(fecha).strftime("%d-%m-%Y %H:%M:%S")
    return ";".join([f, patente, f"{lat:.6f}", f"{lon:.6f}", f"{vel:.1f}", "2.0", "9.0", servicio, sentido,
                     ruta, ruta, f])


def posiciones(rnd):
    buses, n = [], 0
    for clave, salidas in SALIDAS.items():
        for s in salidas:
            n += 1
            buses.append((clave, f"TEST{n:02d}", INICIO - timedelta(minutes=20) + timedelta(minutes=s)))
    fotos = []
    for k in range(FOTOS):
        t = INICIO + timedelta(minutes=k)
        textos = []
        for (ts, sen), patente, salida in buses:
            recorrido = RECORRIDOS[(ts, sen)]
            lecturas = []
            for paso in (45, 30, 15, 0):  # 4 lecturas cada 15 s
                tl = t - timedelta(seconds=paso)
                d = (tl - salida).total_seconds() / 60 * VELOCIDAD_M_MIN
                lat, lon, largo = punto(recorrido, d)
                if not 0 <= d <= largo:
                    break
                vel = 0 if patente == "TEST03" and paso == 0 else rnd.randint(12, 30)  # velocidad 0
                ruta = f"T{ts} 00{sen}" if patente != "TEST05" else f"t{ts}  00{sen.lower()}"  # codigo sucio
                lecturas.append(lectura(tl, patente, lat + rnd.uniform(-2e-5, 2e-5), lon, vel,
                                        f"T{ts}", sen, ruta))
            if len(lecturas) == 4:
                textos.append(";".join(lecturas))
        # casos sucios fijos en cada foto
        viejo = datetime(2019, 5, 1, 10, 0, 0)
        textos.append(";".join(lectura(viejo, "TEST90", -33.44, -70.65, 0, "T506", "I", "T506 00I") for _ in range(4)))
        textos.append(";".join(lectura(t, "TEST91", -33.45, -70.66, 18, "TS01", "I", "TS01 00I") for _ in range(4)))
        textos.append(lectura(t, "TEST93", -33.45, -70.66, 0, "T506", "", ""))  # 1 lectura, sentido vacio
        textos.append(lectura(t, "TEST94", -33.45, -70.66, 9, "T506", "I", "T506 00I")
                      + "; ;TEST94;-33.45;-70.66;0.0;2.0;9.0;T506;I;T506 00I;T506 00I; ")  # 2a lectura sin fecha
        if k == 0:
            textos.append("03-12-2026 07:00:00;TEST92;-33.45;-70.66;10;0;0;T506;I;0;T506 00I")  # 11 campos
        fotos.append({"fecha_consulta": t.strftime("%Y%m%d%H%M%S"), "posiciones": textos})
    return fotos


def alertas():
    """Como la fuente: fechas ISO en UTC, clave origen + id, campos nulos ausentes."""
    registros = [
        {"origen": "PST", "id": 1001, "tipo": "Alerta-09", "desccorta": "Sin Transmisión",
         "descripcion": "Tiempo sin transmisión mayor que umbral (sin transmisión)",
         "textoalerta": "> A TIEMPO SIN TRANSMISION 180 ( 61",  # truncado, como en la fuente
         "datoalerta": 610, "vallimite": 180, "fechageneracion": "2026-12-03T10:10:00.000Z",
         "fecharegalerta": "2026-12-03T10:10:05.120Z", "latitud": -33.44, "longitud": -70.65, "objeto": "BUS",
         "operador": "U9", "patente": "TEST04", "sentido": "I", "servicio": "T506"},
        {"origen": "MTT", "id": 1001, "tipo": "ALEBUSFUERUTA", "descripcion": "Alerta de Bus Fuera de Ruta",
         "fechageneracion": "2026-12-03T10:12:00.000Z", "fecharegalerta": "2026-12-03T10:12:02.000Z",
         "objeto": "BUS", "operador": "U9", "patente": "TEST13", "sentido": "I", "servicio": "T899"},
    ]
    return {"cantidadRegistros": len(registros), "estado": 1, "mensaje": "", "registros": registros}


def catalogo():
    filas = [
        ["506", "506", "T506 00I", "506", "DECO", OPERADOR],
        ["506", "506", "T506 00R", "506", "DECO", OPERADOR],
        ["B99", "899", "T899 00I", "899", "DECO", OPERADOR],
        ["B99", "899", "T899 00R", "899", "DECO", OPERADOR],
        ["203c", "203c", "T203 C1 00I", "203 C1", "DECO", OPERADOR],
        ["C99", "999", "T999 00I", "999", "NO DECO", OPERADOR],
    ]
    lineas = ['"' + '";"'.join(["CODIGO_USUARIO", "CODIGO_MTT", "CODIGO_RUTA", "SERVICIO_DECO", "TIPO_SERVICIO", "CLI_DSC"]) + '"']
    lineas += ['"' + '";"'.join(f) + '"' for f in filas]
    lineas.append(f'"210;"210";"T210 00I";"210";"DECO";"{OPERADOR}"')  # comillas rotas
    lineas.append(f'"211";"T211 00I";"211";"211";"DECO";"{OPERADOR}"')  # CODIGO_MTT y CODIGO_RUTA cruzados
    return "\r\n".join(lineas) + "\r\n"


def frecuencias(rnd, ruta):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Frec(14Nov al 31Dic)"
    ws.cell(1, 2, "Frecuencia [buses/hora]")
    for j in range(len(FRANJAS)):
        ws.cell(1, 6 + j, 6 + j)
        ws.cell(3, 6 + j, FRANJAS[j])
    ws.cell(2, 6, "Laboral"); ws.cell(2, 18, "Sábado"); ws.cell(2, 27, "Domingo")
    fila = 4
    for ts, usu in (("506", "506"), ("899", "B99"), ("203c", "203c"), ("999", "C99")):
        for sen in ("Ida", "Ret"):
            ws.cell(fila, 1, 9)
            ws.cell(fila, 2, int(ts) if ts.isdigit() else ts)
            ws.cell(fila, 3, int(usu) if usu.isdigit() else usu)
            ws.cell(fila, 4, sen)
            ws.cell(fila, 5, "")
            for j, franja in enumerate(FRANJAS):
                v = 7.5 if (ts, sen, franja) == ("506", "Ida", "PMA") else rnd.choice([0, 2, 3, 4, 5, 6, 7.5, 10])
                ws.cell(fila, 6 + j, v)
            fila += 1
    ws.cell(5, 6 + FRANJAS.index("PMA"), "00:30:00")  # celda con hora en vez de frecuencia (506 Ret PMA)
    ws.cell(fila + 1, 1, "Fuente de ejemplo")  # pie de pagina
    wb.save(ruta)


def paradas(ruta):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "14Nov-31Dic"
    ws.append(ENCABEZADO_PARADAS)
    n = 0
    for (ts, sen), recorrido in RECORRIDOS.items():
        largo = punto(recorrido, 0)[2]
        for orden in range(1, 9):
            lat, lon, _ = punto(recorrido, largo * (orden - 1) / 7)
            x, y = latlon_a_utm(lat, lon)
            n += 1
            ws.append([orden, int(ts), USUARIO[ts], "Ida" if sen == "I" else "Ret", None, 9, f"T-9-{n:02d}-PO",
                       f"PA{100 + n}", "SINTETICA", "EJE SINTETICO", "CALLE A", "CALLE B", round(x, 3), round(y, 3),
                       f"Parada {n}", "", ""])
    ws.append([1, 506, "506", "Ida", "PM", 9, "T-9-99-PO", "PA999", "SINTETICA", "", "", "", 346000.0, 6299000.0, "Variante", "", ""])
    ws.append([9, 506, "506", "Ida", None, 9, "T-9-98-PO", "PA998", "SINTETICA", "", "", "", None, None, "Sin coordenadas", "", ""])
    ws.append([10, 506, "506", "Ida", None, 9, "T-9-97-PO", "PA997", "SINTETICA", "", "", "", "#REF!", "#REF!", "Error", "", ""])
    wb.save(ruta)


def programa(ruta):
    """Anexo 3 'Parametros': salidas por media hora. 506 Ida: 4 salidas por media hora (7,5 min) de 06:00 a 08:30."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Parámetros"
    ws.append(["ANEXO-PO N° 3: PARAMETROS DE OPERACIÓN POR SERVICIO SENTIDO"])
    for fila in (["UNIDAD DE SERVICIO", 9], ["AÑO", "2026-2027"], ["FECHA INICIO", datetime(2026, 11, 14)],
                 ["FECHA TÉRMINO", datetime(2027, 11, 12)], []):
        ws.append(fila)
    ws.append(["UNIDAD DE SERVICIO", "CODIGO TS SERVICIO", "CODIGO USUARIO SERVICIO", "SENTIDO", "TIPO DIA", "MH",
               "VELOCIDAD (Km/hra)", "DISTANCIA BASE (Km)", "DISTANCIA TOTAL (POB+POI) (Km)", "N° SALIDAS",
               "CAPACIDAD (plazas)", "AGRUPACIÓN MH", "FAMILIA DE SERVICIOS", "INDICADOR TIEMPO DE ESPERA"])
    for ts, usu, sen in (("506", "506", "Ida"), ("506", "506", "Ret"), ("899", "B99", "Ida")):
        for tipo in ("Laboral", "Sábado", "Domingo"):
            for k in range(48):
                mh = time(k // 2, 30 * (k % 2))
                salidas = 4 if tipo == "Laboral" and time(6) <= mh <= time(8, 30) else (2 if time(6) <= mh <= time(22) else 0)
                ws.append([9, int(ts), usu, sen, tipo, mh, 20.0, 10.2, 10.2, salidas, 90 * salidas, 1, "", "IP"])
    wb.save(ruta)


def main():
    rnd = random.Random(SEMILLA)
    (DESTINO / "raw").mkdir(parents=True, exist_ok=True)
    for viejo in (DESTINO / "raw").glob("*.json"):
        viejo.unlink()
    for foto in posiciones(rnd):
        (DESTINO / "raw" / f"posiciones_{foto['fecha_consulta']}.json").write_text(json.dumps(foto), encoding="utf-8")
    (DESTINO / "raw" / "alertas_20261203071000.json").write_text(json.dumps(alertas(), ensure_ascii=False), encoding="utf-8")
    (DESTINO / "catalogo.csv").write_bytes(catalogo().encode("latin-1"))
    frecuencias(rnd, DESTINO / "frecuencias.xlsx")
    paradas(DESTINO / "paradas.xlsx")
    programa(DESTINO / "programa.xlsx")
    print(f"fixtures en {DESTINO}: {FOTOS} fotos de posiciones, 1 de alertas, catalogo, frecuencias y paradas")


if __name__ == "__main__":
    main()
