"""Pruebas de humo del dashboard (docs/03 §8.8, T1.8)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "dashboard" / "app.py"
VISTAS = ["impacto", "tabla_ice", "ficha", "segmentos_rigor"]
MODOS = ["mock"] + (["real"] if (RAIZ / "artifacts" / "real" / "manifest.json").is_file() else [])


def _vista(nombre: str, modo: str) -> None:
    import importlib

    from dashboard import carga

    art = carga.cargar(modo)
    carga.iniciar_estado(art, None)
    importlib.import_module(f"dashboard.vistas.{nombre}").render(art)


@pytest.mark.parametrize("modo", MODOS)
def test_app_abre_sin_excepciones(modo, monkeypatch):
    monkeypatch.setenv("ICE_DATA_MODE", modo)
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("modo", MODOS)
@pytest.mark.parametrize("vista", VISTAS)
def test_cada_vista_renderiza_sin_excepciones(vista, modo):
    at = AppTest.from_function(_vista, args=(vista, modo), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def test_dashboard_no_menciona_icemeta_ni_data():
    """Prueba estática: ningún archivo de dashboard/ contiene «icemeta» ni «data/»."""
    hallazgos = [
        f"{ruta.relative_to(RAIZ)}: {palabra}"
        for ruta in (RAIZ / "dashboard").rglob("*.py")
        for palabra in ("icemeta", "data/")
        if palabra in ruta.read_text(encoding="utf-8")
    ]
    assert not hallazgos, hallazgos
