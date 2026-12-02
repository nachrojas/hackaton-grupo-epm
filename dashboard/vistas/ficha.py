"""Vista 3 · Ficha por cliente (docs/03 §8.5)."""
import plotly.graph_objects as go
import streamlit as st

from contract.schemas import Artefactos, Hogar
from dashboard.estilo import CAPAS, EMOJI_SEMAFORO, INYECCION, REFERENCIA, numero

NOMBRES_CAPAS = {"permanente": "Permanente", "alta_potencia": "Alta potencia", "motores": "Motores", "resto": "Resto"}
HORAS = list(range(24))


def _selector(artefactos: Artefactos) -> Hogar:
    """a. Selector de hogar sincronizado con `?hogar=`."""
    hogares = {h.id_service: h for h in artefactos.hogares.hogares}
    st.selectbox("Hogar", list(hogares), key="hogar")
    st.query_params["hogar"] = st.session_state["hogar"]
    return hogares[st.session_state["hogar"]]


def _cabecera(h: Hogar, n_hogares: int) -> None:
    """b. ICE y ranking, segmento y tercil, y semáforo final con su motivo."""
    c1, c2, c3 = st.columns(3)
    with c1.container(border=True):
        st.metric("ICE", numero(h.ice.total, 1))
        st.caption(f"Ranking {h.ice.ranking} de {n_hogares}")
    with c2.container(border=True):
        st.metric("Segmento", f"{h.segmento.id} · {h.segmento.nombre}")
        st.caption(f"Tercil de consumo: {h.segmento.tercil_consumo}")
    with c3.container(border=True):
        st.metric("Semáforo", f"{EMOJI_SEMAFORO[h.semaforo.final]} {h.semaforo.final}")
        st.caption(f"Motivo: {h.semaforo.motivo}")


def _curva_24h(h: Hogar, artefactos: Artefactos) -> go.Figure:
    """c. Capas apiladas, total, inyección, referencia del reto y franja 18–21 h."""
    perfil = h.usos.perfil_24h_kwh
    fig = go.Figure()
    for capa, nombre in NOMBRES_CAPAS.items():
        fig.add_trace(go.Scatter(x=HORAS, y=getattr(perfil, capa), name=nombre, stackgroup="capas",
                                 mode="lines", line={"width": 0.5, "color": CAPAS[capa]}))
    fig.add_trace(go.Scatter(x=HORAS, y=perfil.total, name="Total", mode="lines",
                             line={"color": "black", "width": 2}))
    if any(perfil.inyeccion):
        fig.add_trace(go.Scatter(x=HORAS, y=perfil.inyeccion, name="Inyección", mode="lines",
                                 line={"color": INYECCION, "width": 2, "dash": "dash"}))
    ref = artefactos.segmentos.curva_referencia_reto
    fig.add_trace(go.Scatter(x=[ref.valle.hora, ref.pico.hora], y=[ref.valle.kwh, ref.pico.kwh],
                             name="Referencia del reto", mode="markers",
                             marker={"color": REFERENCIA, "size": 11, "symbol": "diamond"}))
    fig.add_vrect(x0=18, x1=21, fillcolor=REFERENCIA, opacity=0.12, line_width=0)
    fig.update_layout(xaxis_title="Hora del día", yaxis_title="kWh promedio", hovermode="x unified",
                      legend={"orientation": "h", "y": -0.2}, margin={"t": 30})
    fig.update_xaxes(dtick=2, range=[-0.5, 23.5])
    return fig


def render(artefactos: Artefactos) -> None:
    st.header("Ficha por cliente")
    h = _selector(artefactos)
    _cabecera(h, len(artefactos.hogares.hogares))
    st.subheader("Curva de 24 h por uso")
    st.plotly_chart(_curva_24h(h, artefactos), width="stretch")
