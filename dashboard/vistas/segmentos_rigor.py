"""Vista 4 · Segmentos y rigor (docs/03 §8.6, recortable según §10)."""
import streamlit as st

from contract.schemas import Artefactos


def render(artefactos: Artefactos) -> None:
    st.header("Segmentos y rigor")
    st.info("Vista en construcción (T2.16).")
