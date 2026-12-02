"""Vista 2 · Tabla del ICE (docs/03 §8.4)."""
import streamlit as st

from contract.schemas import Artefactos


def render(artefactos: Artefactos) -> None:
    st.header("Tabla del ICE")
    st.info("Vista en construcción (T1.6).")
