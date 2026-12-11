"""Arma data/muestra/: recorte versionable de datos reales del DTPM (uso autorizado), en los formatos
que leen los parsers, para que `python -m ingesta.reconstruir --fuente muestra` funcione sin credenciales.

Uso, desde la raiz y con DTPM_DIR definido: python scripts/generar_muestra.py

- catalogo.csv: copia del DECO_VIGENTES mas reciente.
- frecuencias.xlsx: solo la hoja Frec vigente (valores).
- paradas.xlsx: solo la primera hoja, variante base.
- raw/*.json.gz: fotos de data/raw/ con solo buses de servicios del catalogo que transmitieron en el
  ultimo dia, y alertas de esos servicios. Las patentes ya vienen con hash desde el colector (D-05).
"""
import gzip
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingesta import parsers  # noqa: E402
from ingesta.reconstruir import RAIZ, rutas  # noqa: E402

DESTINO = RAIZ / "data" / "muestra"


def copiar_hoja(origen, destino, elegir, filtrar=lambda fila: True):
    wb = openpyxl.load_workbook(origen, read_only=True, data_only=True)
    hoja = elegir(wb)
    nuevo = openpyxl.Workbook(write_only=True)
    salida = nuevo.create_sheet(hoja.title)
    filas = hoja.iter_rows(values_only=True)
    salida.append(next(filas))
    n = 0
    for fila in filas:
        if filtrar(fila):
            salida.append(fila)
            n += 1
    wb.close()
    nuevo.save(destino)
    return n


def reciente(bus, consulta, servicios):
    """True si el bus es de un servicio del catalogo y tiene alguna lectura de menos de 1 dia."""
    filas, _ = parsers.parse_posiciones({"fecha_consulta": consulta, "posiciones": [bus]})
    ref = datetime.strptime(consulta, parsers.FORMATO_CONSULTA)
    return any(f["servicio"] in servicios and abs(datetime.fromisoformat(f["fecha_gps"]) - ref) < timedelta(days=1)
               for f in filas)


def main():
    origen = rutas("dtpm")
    (DESTINO / "raw").mkdir(parents=True, exist_ok=True)
    for viejo in (DESTINO / "raw").glob("*.json.gz"):
        viejo.unlink()

    shutil.copyfile(origen["catalogo"], DESTINO / "catalogo.csv")
    catalogo, _ = parsers.parse_catalogo(origen["catalogo"].read_text(encoding="latin-1"))
    servicios = {f["servicio"] for f in catalogo}

    n_frec = copiar_hoja(origen["frecuencias"], DESTINO / "frecuencias.xlsx",
                         lambda wb: next(ws for ws in wb.worksheets if ws.title.startswith("Frec(")))
    col_variante = 4  # 'Varian-te'
    n_par = copiar_hoja(origen["paradas"], DESTINO / "paradas.xlsx", lambda wb: wb.worksheets[0],
                        lambda fila: fila[col_variante] in (None, ""))

    buses = alertas = 0
    for archivo in sorted(origen["raw"].glob("*.json")):
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        if archivo.name.startswith("posiciones_"):
            datos["posiciones"] = [b for b in datos["posiciones"] if reciente(b, datos["fecha_consulta"], servicios)]
            buses += len(datos["posiciones"])
        else:
            datos["registros"] = [r for r in datos.get("registros", [])
                                  if parsers.parse_alertas({"estado": 1, "registros": [r]})[0][0]["servicio"] in servicios]
            datos["cantidadRegistros"] = len(datos["registros"])
            alertas += len(datos["registros"])
        with gzip.open(DESTINO / "raw" / f"{archivo.name}.gz", "wt", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False)

    peso = sum(p.stat().st_size for p in DESTINO.rglob("*") if p.is_file()) / 1e6
    print(f"muestra: {len(catalogo)} rutas, {n_frec} filas de frecuencia, {n_par} paradas, "
          f"{buses} buses-foto, {alertas} alertas; {peso:.1f} MB en {DESTINO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
