"""Colector DTPM (Fase 2): una foto de posiciones y de alertas cada 60 s en data/raw/.

    python -m ingesta.colector --minutos 60

Las patentes se pasan a hash antes de escribir a disco (D-05). Reintenta con espera exponencial
ante 429, 5xx, errores de red y estado -1/-104; no reintenta 401/403 ni estado -101/-103.
El log lleva solo rutas, codigos y conteos: nunca credenciales ni contenido.
"""
import argparse
import base64
import json
import logging
import os
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

from ingesta.parsers import SANTIAGO, hash_patente

BASE = "http://www.dtpmetropolitano.cl"
RUTAS = ("posiciones", "alertas")
INTERVALO_S = 60  # la fuente se actualiza cada minuto (RNF-06)
TIMEOUT_S = 20
REINTENTOS = 3
ESPERA_BASE_S = 15  # 15, 30, 60 s
RAIZ = Path(__file__).resolve().parents[2]  # src/<paquete>/<modulo>.py
log = logging.getLogger("colector")


class ErrorDefinitivo(Exception):
    """Credenciales o enrolamiento: reintentar no sirve."""


def pedir(ruta, usuario, clave, abrir=urllib.request.urlopen, dormir=time.sleep):
    token = base64.b64encode(f"{usuario}:{clave}".encode()).decode()
    peticion = urllib.request.Request(f"{BASE}/{ruta}", headers={"Authorization": f"Basic {token}"})
    for intento in range(REINTENTOS + 1):
        try:
            with abrir(peticion, timeout=TIMEOUT_S) as r:
                datos = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise ErrorDefinitivo(f"{ruta}: HTTP {e.code}") from None
            motivo = f"HTTP {e.code}"
        except (OSError, ValueError) as e:  # red, timeout o JSON cortado
            motivo = type(e).__name__
        else:
            estado = datos.get("estado")  # solo alertas lo trae
            if estado in (-101, -103):
                raise ErrorDefinitivo(f"{ruta}: estado {estado}")
            if estado is None or estado == 1:
                return datos
            motivo = f"estado {estado}"
        if intento == REINTENTOS:
            break
        espera = ESPERA_BASE_S * 2 ** intento
        log.warning("%s: %s, reintento %d en %d s", ruta, motivo, intento + 1, espera)
        dormir(espera)
    log.error("%s: sin respuesta valida tras %d reintentos (%s)", ruta, REINTENTOS, motivo)
    return None


def enmascarar(ruta, datos):
    """Patentes a hash: campo 2 de cada lectura de 12 campos, o 'patente' de cada alerta."""
    if ruta == "posiciones":
        def bus(texto):
            return ";".join(hash_patente(v) if i % 12 == 1 and v.strip() else v
                            for i, v in enumerate(texto.split(";")))
        return {**datos, "posiciones": [bus(t) for t in datos.get("posiciones", [])]}
    return {**datos, "registros": [{**r, "patente": hash_patente(r["patente"])} if r.get("patente") else r
                                   for r in datos.get("registros", [])]}


def guardar(destino, ruta, datos):
    sello = datos.get("fecha_consulta") or datetime.now(SANTIAGO).strftime("%Y%m%d%H%M%S")
    archivo = destino / f"{ruta}_{sello}.json"
    temporal = archivo.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    temporal.replace(archivo)  # nunca queda un JSON a medias
    return archivo


def recolectar(minutos, usuario, clave, destino, pedir=pedir, dormir=time.sleep, reloj=time.monotonic):
    destino.mkdir(parents=True, exist_ok=True)
    fin = reloj() + minutos * 60
    conteo = Counter()
    while True:
        inicio = reloj()
        for ruta in RUTAS:
            datos = pedir(ruta, usuario, clave)
            if datos is None:
                conteo[f"{ruta}_fallidas"] += 1
                continue
            guardar(destino, ruta, enmascarar(ruta, datos))
            conteo[ruta] += 1
            n = len(datos.get("posiciones", datos.get("registros", [])))
            log.info("%s: %d registros (foto %d)", ruta, n, conteo[ruta])
        if reloj() + INTERVALO_S > fin:
            return conteo
        dormir(max(0.0, INTERVALO_S - (reloj() - inicio)))


def cargar_env(ruta):
    """Lee KEY=valor sin mostrar nada; no pisa variables ya definidas en el entorno."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            clave, _, valor = linea.partition("=")
            valor = valor.split(" #")[0].strip().strip("\"'")
            os.environ.setdefault(clave.strip(), valor)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--minutos", type=int, default=60)
    p.add_argument("--destino", default=str(RAIZ / "data" / "raw"))
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cargar_env(RAIZ / ".env")
    usuario, clave = os.environ.get("DTSM_USER"), os.environ.get("DTSM_PASSWORD")
    if not usuario or not clave:
        raise SystemExit("Faltan DTSM_USER y DTSM_PASSWORD en .env")
    try:
        conteo = recolectar(a.minutos, usuario, clave, Path(a.destino))
    except ErrorDefinitivo as e:
        raise SystemExit(f"Error definitivo, se detiene: {e}")
    log.info("fin: %s", dict(conteo))


if __name__ == "__main__":
    main()
