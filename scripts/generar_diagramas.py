"""Genera los PNG de docs/arquitectura/*.dot con Graphviz (dot -Tpng).

Uso, desde la raiz del repo: python scripts/generar_diagramas.py
El de componentes se copia ademas a docs/diagrama_arquitectura.png (lo cita la ficha).
"""
import shutil
import subprocess
import sys
from pathlib import Path

CARPETA = Path("docs/arquitectura")
COMPONENTES = CARPETA / "03_componentes.png"
FICHA = Path("docs/diagrama_arquitectura.png")


def main():
    if shutil.which("dot") is None:
        sys.exit("No se encontro 'dot'. Instala Graphviz.")
    fuentes = sorted(CARPETA.glob("*.dot"))
    if not fuentes:
        sys.exit(f"No hay .dot en {CARPETA}. Ejecuta desde la raiz del repo.")
    for dot in fuentes:
        png = dot.with_suffix(".png")
        subprocess.run(["dot", "-Tpng", "-Gdpi=110", str(dot), "-o", str(png)], check=True)
        print(f"generado {png}")
    shutil.copyfile(COMPONENTES, FICHA)
    print(f"copiado {COMPONENTES} -> {FICHA}")


if __name__ == "__main__":
    main()
