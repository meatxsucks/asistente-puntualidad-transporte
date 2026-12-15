"""Regenera desde cero data/puntualidad.db y data/indice.json (D-10). Idempotente.

    python -m ingesta.reconstruir                 # FUENTE del entorno, por omision fixtures
    python -m ingesta.reconstruir --fuente dtpm   # DTPM_DIR + data/raw/ (o RAW_DIR)

Solo imprime conteos y la huella del indice, nunca contenido de las filas.
"""
import argparse
import csv
import glob
import gzip
import json
import os
import sys
from collections import Counter
from pathlib import Path

from ingesta import carga, indice, parsers

RAIZ = Path(__file__).resolve().parents[2]  # src/<paquete>/<modulo>.py
FIXTURES = RAIZ / "tests" / "fixtures"
MUESTRA = RAIZ / "data" / "muestra"  # recorte real versionado (scripts/generar_muestra.py)


def rutas(fuente):
    """Archivos de entrada segun la fuente (D-02)."""
    if fuente == "fixtures":
        return {
            "catalogo": FIXTURES / "catalogo.csv",
            "frecuencias": FIXTURES / "frecuencias.xlsx",
            "paradas": FIXTURES / "paradas.xlsx",
            "programa": [FIXTURES / "programa.xlsx"],
            "raw": FIXTURES / "raw",
        }
    if fuente == "muestra":  # frecuencias y paradas ya limpias, en CSV
        return {
            "catalogo": MUESTRA / "catalogo.csv",
            "frecuencias": MUESTRA / "frecuencias.csv",
            "paradas": MUESTRA / "paradas.csv",
            "programa": MUESTRA / "programa.csv",
            "raw": MUESTRA / "raw",
        }
    base = os.environ.get("DTPM_DIR")
    if not base or not Path(base).is_dir():
        sys.exit("FUENTE=dtpm necesita DTPM_DIR apuntando a la carpeta del programa de operacion.")

    def ultimo(patron):
        hallados = sorted(glob.glob(str(Path(base) / patron)))
        if not hallados:
            sys.exit(f"No se encontro {patron} en DTPM_DIR.")
        return Path(hallados[-1])

    return {
        "catalogo": ultimo("DECO_VIGENTES_*.csv"),
        "frecuencias": ultimo("*Consolidado-Parametros*.xlsx"),
        "paradas": ultimo("*consolidado_Registro-Paradas*.xlsx"),
        "programa": sorted(f for f in Path(base).glob("PO vigente/**/*Anexo 3*.xlsx") if not f.name.startswith("~$")),
        "raw": Path(os.environ.get("RAW_DIR") or RAIZ / "data" / "raw").expanduser(),  # RAW_DIR: fotos fuera de OneDrive
    }


def leer_json(archivo):
    abrir = gzip.open if archivo.suffix == ".gz" else open
    with abrir(archivo, "rt", encoding="utf-8") as f:
        return json.load(f)


def leer_csv(ruta, tipos):
    """Filas limpias de la muestra; '' pasa a None y las columnas de tipos se convierten."""
    with open(ruta, encoding="utf-8", newline="") as f:
        return [{k: (tipos[k](v) if k in tipos and v else v or None) for k, v in fila.items()}
                for fila in csv.DictReader(f)], Counter()


def reconstruir(fuente, ruta_db, ruta_indice, vigencia_min):
    r = rutas(fuente)
    catalogo, c_cat = parsers.parse_catalogo(r["catalogo"].read_text(encoding="latin-1"))
    if r["frecuencias"].suffix == ".csv":
        frecuencias, c_frec = leer_csv(r["frecuencias"], {"buses_hora": float, "intervalo_min": float})
        paradas, c_par = leer_csv(r["paradas"], {"orden": int, "x": float, "y": float})
        programa, _ = leer_csv(r["programa"], {"salidas": int, "velocidad_kmh": float, "distancia_km": float})
    else:
        frecuencias, c_frec = parsers.parse_frecuencias(r["frecuencias"])
        paradas, c_par = parsers.parse_paradas(r["paradas"])
        programa, _ = parsers.parse_programa(r["programa"])
    fotos, alertas = [], []
    for archivo in sorted(r["raw"].glob("posiciones_*.json*")):
        fotos.append(parsers.parse_posiciones(leer_json(archivo)))
    for archivo in sorted(r["raw"].glob("alertas_*.json*")):
        filas, _ = parsers.parse_alertas(leer_json(archivo), archivo.name.split("_", 1)[1].split(".")[0])
        alertas += filas

    Path(ruta_db).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta_db).unlink(missing_ok=True)
    resumen = carga.cargar(ruta_db, catalogo, frecuencias, paradas, fotos, alertas, vigencia_min, programa)
    resumen["catalogo_filas_corregidas"] = c_cat["filas_corregidas"]
    resumen["catalogo_filas_descartadas"] = c_cat["filas_descartadas"]
    resumen["frecuencias_celdas_no_numericas"] = c_frec["celdas_no_numericas"]
    resumen["paradas_sin_coordenadas"] = c_par["sin_coordenadas"]
    resumen["fotos"] = len(fotos)
    idx = indice.construir(RAIZ / "corpus")
    resumen["indice_secciones"] = len(idx["secciones"])
    resumen["indice_huella"] = indice.guardar(idx, ruta_indice)
    return resumen


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--fuente", choices=["fixtures", "muestra", "dtpm"], default=os.environ.get("FUENTE", "fixtures"))
    p.add_argument("--db", default=str(RAIZ / "data" / "puntualidad.db"))
    p.add_argument("--indice", default=str(RAIZ / "data" / "indice.json"))
    p.add_argument("--vigencia-min", type=int, default=int(os.environ.get("VIGENCIA_MIN", 5)))
    a = p.parse_args(argv)
    print(json.dumps(reconstruir(a.fuente, a.db, a.indice, a.vigencia_min), indent=1))


if __name__ == "__main__":
    main()
