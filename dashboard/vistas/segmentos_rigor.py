"""Vista 4 · Segmentos y rigor (docs/03 §8.6, recortable según §10)."""
import streamlit as st

from contract.schemas import Artefactos
from dashboard.estilo import encabezado


def render(artefactos: Artefactos) -> None:
    encabezado("Segmentos y rigor", "Perfiles de consumo y validación metodológica de los modelos.")
    st.info("Vista en construcción (T2.16).")
