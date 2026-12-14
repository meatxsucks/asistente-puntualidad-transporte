import pytest


@pytest.fixture(autouse=True)
def sin_openrouter_real(monkeypatch):
    """Ninguna prueba llama a OpenRouter de verdad, aunque .env tenga la clave: apunta a un puerto local cerrado."""
    monkeypatch.setenv("OPENROUTER_URL", "http://127.0.0.1:9/no-llamar")
