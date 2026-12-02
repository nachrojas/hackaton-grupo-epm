"""Vista 1 · Impacto El Niño (docs/03 §8.3)."""
import streamlit as st

from contract.schemas import Artefactos


def render(artefactos: Artefactos) -> None:
    st.header("Impacto El Niño")
    st.info("Vista en construcción (T1.5).")
