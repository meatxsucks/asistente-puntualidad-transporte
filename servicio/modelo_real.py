"""RealModelo: DeepSeek via OpenRouter, misma interfaz que SimuladoModelo (D-07).

Sin clave o si OpenRouter falla: 503 modelo_no_disponible, nunca se cae al simulado.
El prompt se versiona por su huella sha256[:12] (patron de Accenture_IA/src/observabilidad/registro_prompts.py).
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from servicio.errores import ErrorServicio
from servicio.observabilidad import evento

URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO = "deepseek/deepseek-v4.1-flash"
PRECIO_ENTRADA, PRECIO_SALIDA = 0.0342, 0.1368  # USD por millon de tokens (D-07)
PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "interpretador.md").read_text(encoding="utf-8")


def huella(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


HUELLA_PROMPT = huella(PROMPT)


class RealModelo:
    nombre = "real"

    def __init__(self, clave, url=None, timeout=20):
        self.clave, self.timeout = clave, timeout
        self.url = url or os.environ.get("OPENROUTER_URL", URL)

    def _pedir(self, pregunta):
        cuerpo = {"model": MODELO, "temperature": 0, "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": f"<pregunta>{pregunta}</pregunta>"}]}
        peticion = urllib.request.Request(self.url, data=json.dumps(cuerpo).encode(), method="POST", headers={
            "Authorization": f"Bearer {self.clave}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(peticion, timeout=self.timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            evento("modelo_error", modelo=MODELO, estado=e.code)
        except (OSError, ValueError) as e:
            evento("modelo_error", modelo=MODELO, error=type(e).__name__)
        raise ErrorServicio(503, "modelo_no_disponible", "El modelo real no respondio.")

    def interpretar(self, pregunta):
        inicio = time.perf_counter()
        datos = self._pedir(pregunta)
        uso = datos.get("usage") or {}
        entrada, salida = uso.get("prompt_tokens") or 0, uso.get("completion_tokens") or 0
        evento("modelo", modelo=MODELO, prompt=HUELLA_PROMPT, tokens_entrada=entrada, tokens_salida=salida,
               costo_usd=round((entrada * PRECIO_ENTRADA + salida * PRECIO_SALIDA) / 1_000_000, 8),
               latencia_ms=round((time.perf_counter() - inicio) * 1000, 1))
        try:
            contenido = datos["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise ValueError("respuesta del modelo sin contenido") from None
        contenido = re.sub(r"^```(?:json)?\s*|\s*```$", "", contenido.strip())
        return json.loads(contenido)  # ValueError si no es JSON: el interpretador lo trata como invalido
