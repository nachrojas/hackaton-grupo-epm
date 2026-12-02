"""Vista 3 · Ficha por cliente (docs/03 §8.5)."""
import streamlit as st

from contract.schemas import Artefactos


def render(artefactos: Artefactos) -> None:
    st.header("Ficha por cliente")
    st.info("Vista en construcción (T1.7).")
