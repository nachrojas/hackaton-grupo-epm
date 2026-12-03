"""Vista 1 · Impacto El Niño (docs/03 §8.3)."""
import streamlit as st

from contract.schemas import Artefactos
from dashboard.estilo import cop, numero

ESCALAS = {
    "muestra_22": "en la muestra de 22 hogares",
    "por_100k": "por cada 100.000 hogares",
    "universo_epm": "en el universo EPM",
}


def _tiles(artefactos: Artefactos) -> None:
    """a. Cuatro tiles con la escala y el escenario de la sesión."""
    escala = st.session_state["escala"]
    escenario = st.session_state["escenario"]
    k = getattr(getattr(artefactos.kpis_nino.kpis, escala), escenario)
    v = artefactos.kpis_nino.ventana_nino

    st.caption(f"Escenario **{escenario}**, {ESCALAS[escala]} · ventana El Niño {v.inicio} a {v.fin} ({v.meses} meses)")
    c1, c2, c3, c4 = st.columns(4)
    with c1.container(border=True):
        st.metric("GWh ahorrados", numero(k.gwh_ahorrados))
        st.caption(f"≈ {numero(k.equivalencias.horas_demanda_nacional)} horas de demanda nacional")
    with c2.container(border=True):
        st.metric("MW estructurales a las 8 p. m.", numero(k.mw_estructurales))
        st.caption("Reducción permanente de la punta")
    with c3.container(border=True):
        st.metric("MW por evento · Central Virtual", numero(k.mw_evento_vpp))
        st.caption("Pico Cero EPM, por evento de 3 h")
    with c4.container(border=True):
        st.metric("Clientes en riesgo", f"{numero(k.clientes_en_riesgo_n, 0)} ({numero(k.clientes_en_riesgo_pct, 1)} %)")
        st.caption(f"Cartera expuesta: {cop(k.cartera_expuesta_cop)}")


def render(artefactos: Artefactos) -> None:
    st.header("Impacto El Niño")
    _tiles(artefactos)
