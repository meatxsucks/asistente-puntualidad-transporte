from scripts.evaluar_recuperacion import evaluar


def test_precision_y_recall_no_bajan():  # D-06: medido el 14-12 con 15 preguntas etiquetadas
    _, p1, _ = evaluar(1)
    _, _, r3 = evaluar(3)
    assert p1 >= 0.85 and r3 >= 0.85
