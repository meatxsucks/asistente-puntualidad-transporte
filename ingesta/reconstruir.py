"""Regenera desde cero data/puntualidad.db y data/indice.json (D-10). Idempotente.

    python -m ingesta.reconstruir                 # FUENTE del entorno, por omision fixtures
    python -m ingesta.reconstruir --fuente dtpm   # DTPM_DIR + data/raw/

Solo imprime conteos y la huella del indice, nunca contenido de las filas.
"""
import argparse
import glob
import json
import os
import sys
from pathlib import Path

from ingesta import carga, indice, parsers

RAIZ = Path(__file__).resolve().parent.parent
FIXTURES = RAIZ / "tests" / "fixtures"


def rutas(fuente):
    """Archivos de entrada segun la fuente (D-02)."""
    if fuente == "fixtures":
        return {
            "catalogo": FIXTURES / "catalogo.csv",
            "frecuencias": FIXTURES / "frecuencias.xlsx",
            "paradas": FIXTURES / "paradas.xlsx",
            "raw": FIXTURES / "raw",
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
        "raw": RAIZ / "data" / "raw",
    }


def reconstruir(fuente, ruta_db, ruta_indice, vigencia_min):
    r = rutas(fuente)
    catalogo, c_cat = parsers.parse_catalogo(r["catalogo"].read_text(encoding="latin-1"))
    frecuencias, c_frec = parsers.parse_frecuencias(r["frecuencias"])
    paradas, c_par = parsers.parse_paradas(r["paradas"])
    fotos, alertas = [], []
    for archivo in sorted(r["raw"].glob("posiciones_*.json")):
        fotos.append(parsers.parse_posiciones(json.loads(archivo.read_text(encoding="utf-8"))))
    for archivo in sorted(r["raw"].glob("alertas_*.json")):
        filas, _ = parsers.parse_alertas(json.loads(archivo.read_text(encoding="utf-8")), archivo.stem.split("_", 1)[1])
        alertas += filas

    Path(ruta_db).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta_db).unlink(missing_ok=True)
    resumen = carga.cargar(ruta_db, catalogo, frecuencias, paradas, fotos, alertas, vigencia_min)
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
    p.add_argument("--fuente", choices=["fixtures", "dtpm"], default=os.environ.get("FUENTE", "fixtures"))
    p.add_argument("--db", default=str(RAIZ / "data" / "puntualidad.db"))
    p.add_argument("--indice", default=str(RAIZ / "data" / "indice.json"))
    p.add_argument("--vigencia-min", type=int, default=int(os.environ.get("VIGENCIA_MIN", 5)))
    a = p.parse_args(argv)
    print(json.dumps(reconstruir(a.fuente, a.db, a.indice, a.vigencia_min), indent=1))


if __name__ == "__main__":
    main()
