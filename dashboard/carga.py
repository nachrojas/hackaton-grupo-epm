"""Carga cacheada de artefactos, modo de datos, franjas y estado de sesión (docs/03 §8.1).

El dashboard solo lee los 6 archivos de `artifacts/<modo>/`; nunca `data/` ni `icemeta`.
"""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from contract.parametros import repo_root
from contract.schemas import Artefactos
from contract.validate import validar_esquema

MODOS = ("auto", "mock", "real")
FRANJA_MOCK = "DATOS SINTÉTICOS — no usar para el video"
FRANJA_PARCIAL = "Corte preliminar: salud de pago con `regla_base` (modelo logístico pendiente)"


class ErrorCarga(Exception):
    """Los artefactos del modo pedido no existen o no pasan el bloque A."""


def configuracion() -> dict:
    """`ICE_DATA_MODE`, `ICE_ARTIFACTS_DIR` e `ICE_DEMO_HOGAR` desde el entorno y `repo_root()/.env`."""
    load_dotenv(repo_root() / ".env", override=False)
    modo = os.environ.get("ICE_DATA_MODE", "").strip() or "auto"
    if modo not in MODOS:
        raise ErrorCarga(f"ICE_DATA_MODE debe ser uno de {', '.join(MODOS)}; se recibió {modo!r}.")
    carpeta = Path(os.environ.get("ICE_ARTIFACTS_DIR", "").strip() or "artifacts")
    return {
        "modo": modo,
        "artifacts_dir": carpeta if carpeta.is_absolute() else repo_root() / carpeta,
        "demo_hogar": os.environ.get("ICE_DEMO_HOGAR", "").strip() or None,
    }


@st.cache_data(show_spinner="Cargando artefactos…")
def _leer(directorio: str) -> tuple[Artefactos | None, list[str]]:
    art, fallas = validar_esquema(Path(directorio))
    return art, fallas["A"]


def cargar(modo: str) -> Artefactos:
    """Artefactos validados con el bloque A.

    real: exige artifacts/real/. mock: usa artifacts/mock/.
    auto: real si artifacts/real/manifest.json existe y valida; si no, mock.
    """
    base = configuracion()["artifacts_dir"]
    real, mock = base / "real", base / "mock"

    if modo in ("real", "auto") and (real / "manifest.json").is_file():
        art, fallas = _leer(str(real))
        if art is not None:
            return art
        if modo == "real":
            raise ErrorCarga("Los artefactos reales no pasan la validación: " + " | ".join(fallas))
    elif modo == "real":
        raise ErrorCarga(f"No hay artefactos reales en {real}.")

    art, fallas = _leer(str(mock))
    if art is None:
        raise ErrorCarga("Los artefactos mock no pasan la validación: " + " | ".join(fallas))
    return art


def carpeta(art: Artefactos) -> Path:
    """Carpeta de la que salieron los artefactos: mock/ en modo mock; real/ en real o parcial."""
    return configuracion()["artifacts_dir"] / ("mock" if art.manifest.modo == "mock" else "real")


def franja(art: Artefactos) -> str | None:
    """Texto de la franja superior según `manifest.modo`; None en modo real."""
    return {"mock": FRANJA_MOCK, "parcial": FRANJA_PARCIAL}.get(art.manifest.modo)


def hogar_inicial(art: Artefactos, demo_hogar: str | None) -> str:
    """`?hogar=` en la URL; si no, `ICE_DEMO_HOGAR`; si no, el hogar rojo cuyo plan suma más kWh base."""
    ids = [h.id_service for h in art.hogares.hogares]
    for candidato in (st.query_params.get("hogar"), demo_hogar):
        if candidato in ids:
            return candidato
    rojos = [h for h in art.hogares.hogares if h.semaforo.final == "rojo"] or art.hogares.hogares
    return max(rojos, key=lambda h: sum(r.impacto.kwh_mes.base for r in h.recomendaciones)).id_service


def iniciar_estado(art: Artefactos, demo_hogar: str | None) -> None:
    """Valores iniciales de `st.session_state` (§8.1)."""
    st.session_state.setdefault("alza_pct", 20.0)
    st.session_state.setdefault("escala", "por_100k")
    st.session_state.setdefault("escenario", "base")
    st.session_state.setdefault("hogar", hogar_inicial(art, demo_hogar))
