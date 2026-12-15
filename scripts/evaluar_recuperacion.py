"""precision@k y recall@k de la recuperacion por palabras clave (D-06), sobre un conjunto etiquetado.

Uso, desde la raiz: python scripts/evaluar_recuperacion.py
Formulas reutilizadas de Accenture_IA/src/RAG/evaluacion_rag.py (Gate 2: precision@3 0,333, recall@3 0,95).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from servicio import recuperacion  # noqa: E402

# Preguntas redactadas como las haria un usuario (sin copiar los titulos) y sus secciones relevantes
CONJUNTO = [
    ("¿Cómo saben dónde está cada bus en el mapa?", {"fuentes.md#posiciones-buses"}),
    ("¿Qué datos trae el GPS de cada micro?", {"fuentes.md#posiciones-buses"}),
    ("¿Qué significa que un bus esté sin transmisión?", {"fuentes.md#alertas"}),
    ("¿Qué tipos de alertas existen para los buses?", {"fuentes.md#alertas"}),
    ("¿Qué diferencia hay entre el código de usuario y el código TS?", {"fuentes.md#catalogo-servicios"}),
    ("¿Por qué se descartan los servicios que terminan en TS?", {"fuentes.md#catalogo-servicios",
                                                                "fuentes.md#posiciones-buses"}),
    ("¿De dónde sale la frecuencia programada de cada servicio?", {"fuentes.md#frecuencia-programada",
                                                                  "metodo.md#frecuencia-programada-media-hora"}),
    ("¿Qué coordenadas usan las paradas del programa de operación?", {"fuentes.md#paradas-programa-operacion"}),
    ("¿En qué parada se mide el paso de los buses?", {"metodo.md#punto-control"}),
    ("¿Qué es el punto de control y por qué no es el terminal?", {"metodo.md#punto-control"}),
    ("¿Cómo se mide el intervalo entre dos buses consecutivos?", {"metodo.md#intervalo-buses"}),
    ("¿Cada cuántos minutos debería pasar un bus según el programa por media hora?",
     {"metodo.md#frecuencia-programada-media-hora"}),
    ("¿Cuándo se considera que un intervalo cumple la tolerancia?", {"metodo.md#indicador-cumplimiento"}),
    ("¿Qué pasa si hay menos de 3 intervalos medidos?", {"metodo.md#indicador-cumplimiento"}),
    ("¿A qué horas corresponde la punta mañana y las otras franjas?", {"metodo.md#franjas-horarias"}),
]


def precision_at_k(recuperados, relevantes):
    return sum(r in relevantes for r in recuperados) / len(recuperados) if recuperados else 0.0


def recall_at_k(recuperados, relevantes):
    return sum(r in relevantes for r in recuperados) / len(relevantes)


def evaluar(k):
    filas = []
    for pregunta, relevantes in CONJUNTO:
        recuperados = recuperacion.buscar(pregunta, k=k)
        filas.append((pregunta, precision_at_k(recuperados, relevantes), recall_at_k(recuperados, relevantes)))
    return filas, round(sum(f[1] for f in filas) / len(filas), 3), round(sum(f[2] for f in filas) / len(filas), 3)


if __name__ == "__main__":
    for k in (1, 3):
        filas, p, r = evaluar(k)
        print(f"k={k}: precision@{k} {p}  recall@{k} {r}  ({len(filas)} preguntas)")
        for pregunta, pk, rk in filas:
            if rk < 1:
                print(f"   recall {rk:.2f}: {pregunta}")
