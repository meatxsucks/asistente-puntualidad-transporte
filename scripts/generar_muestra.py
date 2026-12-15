"""Arma data/muestra/: recorte versionable de datos reales del DTPM (uso autorizado), en CSV y JSON,
para que `python -m ingesta.reconstruir --fuente muestra` funcione sin credenciales.

Uso, desde la raiz y con DTPM_DIR definido: python scripts/generar_muestra.py

- catalogo.csv: copia del DECO_VIGENTES mas reciente.
- frecuencias.csv, paradas.csv y programa.csv: las filas ya limpias por los parsers (el DTPM las publica en xlsx;
  el programa por media hora sale del Anexo 3 de cada unidad).
- raw/*.json.gz: fotos de data/raw/ con solo buses de servicios del catalogo que transmitieron en el
  ultimo dia, y alertas de esos servicios. Las patentes ya vienen con hash desde el colector (D-05).
"""
import csv
import gzip
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ingesta import parsers  # noqa: E402
from ingesta.reconstruir import RAIZ, rutas  # noqa: E402

DESTINO = RAIZ / "data" / "muestra"


def escribir_csv(filas, destino):
    with open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    return len(filas)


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

    n_frec = escribir_csv(parsers.parse_frecuencias(origen["frecuencias"])[0], DESTINO / "frecuencias.csv")
    n_par = escribir_csv(parsers.parse_paradas(origen["paradas"])[0], DESTINO / "paradas.csv")
    n_prog = escribir_csv(parsers.parse_programa(origen["programa"])[0], DESTINO / "programa.csv")
    for viejo in DESTINO.glob("*.xlsx"):
        viejo.unlink()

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
        with gzip.GzipFile(DESTINO / "raw" / f"{archivo.name}.gz", "wb", mtime=0) as f:  # sin fecha: mismo byte a byte
            f.write(json.dumps(datos, ensure_ascii=False).encode("utf-8"))

    peso = sum(p.stat().st_size for p in DESTINO.rglob("*") if p.is_file()) / 1e6
    print(f"muestra: {len(catalogo)} rutas, {n_frec} filas de frecuencia, {n_par} paradas, {n_prog} medias horas programadas, "
          f"{buses} buses-foto, {alertas} alertas; {peso:.1f} MB en {DESTINO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
