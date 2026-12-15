"""Verifica la prueba de transferencia: cada observacion cerrada en un archivo o en una limitacion declarada.

Uso:
    python scripts/verificar_transferencia.py
Se ejecuta desde la raiz.
"""
import re
import sys
import textwrap
from pathlib import Path

import transferencia as t

LIMITACIONES = Path("docs/limitaciones_y_riesgos.md")
CAMPOS = ("id", "seccion", "momento", "que_paso", "causa", "arreglo", "estado")


def estructura(observaciones):
    if not observaciones:
        return False, "no hay observaciones"
    problemas = [f"{o.get('id', '?')} sin {c}" for o in observaciones for c in CAMPOS if not o.get(c)]
    problemas += [f"{o['id']}: causa {o['causa']}" for o in observaciones if o.get("causa") not in t.CAUSAS]
    problemas += [f"{o['id']}: estado {o['estado']}" for o in observaciones if o.get("estado") not in t.ESTADOS]
    ids = [o.get("id") for o in observaciones]
    if len(set(ids)) != len(ids):
        problemas.append("ids repetidos")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(observaciones)} observaciones con todos sus campos"


def secciones_del_readme(observaciones):
    titulos = set(re.findall(r"^## (.+)$", Path("README.md").read_text(encoding="utf-8"), re.M))
    ajenas = sorted({o["seccion"] for o in observaciones} - titulos)
    if ajenas:
        return False, "no son secciones del README: " + ", ".join(ajenas)
    return True, "cada observacion apunta a una seccion del README"


def resueltas_comprobadas(observaciones):
    resueltas = [o for o in observaciones if o["estado"] == "resuelta"]
    faltan = []
    for o in resueltas:
        archivo, texto = o.get("verificacion", ("", ""))
        if not Path(archivo).is_file() or texto not in Path(archivo).read_text(encoding="utf-8"):
            faltan.append(f"{o['id']}: {archivo} no contiene {texto!r}")
    if faltan:
        return False, "; ".join(faltan)
    return True, f"{len(resueltas)} resueltas, cada arreglo esta en su archivo"


def declaradas_existen(observaciones, limitaciones=None):
    existen = set(re.findall(r"\*\*(LIM-\d{2})\*\*", limitaciones or LIMITACIONES.read_text(encoding="utf-8")))
    declaradas = [o for o in observaciones if o["estado"] == "declarada"]
    faltan = [f"{o['id']}: {o.get('limitacion')}" for o in declaradas if o.get("limitacion") not in existen]
    if faltan:
        return False, "limitaciones que no existen: " + ", ".join(faltan)
    return True, f"{len(declaradas)} declaradas, cada una con su LIM-NN"


def documento_vigente():
    if not t.DOCUMENTO.exists() or t.DOCUMENTO.read_text(encoding="utf-8") != t.documento():
        return False, "docs/transferencia.md desactualizado: ejecuta python scripts/transferencia.py --escribir"
    return True, "docs/transferencia.md al dia con los datos"


def main():
    obs = t.OBSERVACIONES
    comprobaciones = [
        ("TRA-1", "estructura", estructura(obs)),
        ("TRA-2", "secciones del README", secciones_del_readme(obs)),
        ("TRA-3", "resueltas comprobadas", resueltas_comprobadas(obs)),
        ("TRA-4", "declaradas existen", declaradas_existen(obs)),
        ("TRA-5", "documento vigente", documento_vigente()),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 90,
                            subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
