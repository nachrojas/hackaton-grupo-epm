"""Vista 3 · Ficha por cliente (docs/03 §8.5)."""
import plotly.graph_objects as go
import streamlit as st

from contract.schemas import Artefactos, Hogar
from dashboard.estilo import CAPAS, INYECCION, PRIMARIO, REFERENCIA, SEMAFORO, numero

NOMBRES_CAPAS = {"permanente": "Permanente", "alta_potencia": "Alta potencia", "motores": "Motores", "resto": "Resto"}
HORAS = [f"{h:02d}:00" for h in range(24)]
AMARILLO_PUNTA = "#EAB308"  # la guía no fija el color de la franja (§8.5 c); elegido por Henry


def _selector(artefactos: Artefactos) -> Hogar:
    """a. Selector de hogar sincronizado con `?hogar=`."""
    hogares = {h.id_service: h for h in artefactos.hogares.hogares}
    st.selectbox("Hogar", list(hogares), key="hogar")
    st.query_params["hogar"] = st.session_state["hogar"]
    return hogares[st.session_state["hogar"]]


def _recuadro(titulo: str, valor_html: str, nota: str) -> None:
    st.markdown(
        f"<div style='font-size:0.875rem;opacity:0.7'>{titulo}</div>"
        f"<div style='font-size:2.1rem;font-weight:600;line-height:1.3'>{valor_html}</div>",
        unsafe_allow_html=True,
    )
    st.caption(nota)


def _cabecera(h: Hogar, n_hogares: int) -> None:
    """b. ICE y ranking, segmento y tercil, y semáforo final con su motivo."""
    color = SEMAFORO[h.semaforo.final]
    circulo = (f"<span style='display:inline-block;width:0.8em;height:0.8em;border-radius:50%;"
               f"background:{color};margin-right:0.35em;vertical-align:middle'></span>")
    c1, c2, c3 = st.columns(3)
    with c1.container(border=True):
        _recuadro("ICE", f"<span style='color:{PRIMARIO}'>{numero(h.ice.total, 1)}</span>"
                         f"<span style='font-size:1.1rem;font-weight:400;opacity:0.6'> / 100</span>",
                  f"Ranking {h.ice.ranking} de {n_hogares}")
    with c2.container(border=True):
        _recuadro("Segmento", f"{h.segmento.id} · {h.segmento.nombre}",
                  f"Tercil de consumo: {h.segmento.tercil_consumo}")
    with c3.container(border=True):
        _recuadro("Semáforo", f"{circulo}{h.semaforo.final.capitalize()}", f"Motivo: {h.semaforo.motivo}")


def _curva_24h(h: Hogar, artefactos: Artefactos) -> go.Figure:
    """c. Capas apiladas, total, inyección, referencia del reto y franja 18–21 h."""
    perfil = h.usos.perfil_24h_kwh
    fig = go.Figure()
    # Orden de la leyenda (legendrank): total, usos, inyección y referencia.
    for rango, (capa, nombre) in enumerate(NOMBRES_CAPAS.items(), start=2):
        fig.add_trace(go.Scatter(x=HORAS, y=getattr(perfil, capa), name=nombre, stackgroup="capas",
                                 mode="lines", line={"width": 0.5, "color": CAPAS[capa]}, legendrank=rango))
    fig.add_trace(go.Scatter(x=HORAS, y=perfil.total, name="Total", mode="lines",
                             line={"color": "black", "width": 2}, legendrank=1))
    if any(perfil.inyeccion):
        fig.add_trace(go.Scatter(x=HORAS, y=perfil.inyeccion, name="Inyección", mode="lines",
                                 line={"color": INYECCION, "width": 2, "dash": "dash"}, legendrank=6))
    ref = artefactos.segmentos.curva_referencia_reto
    fig.add_trace(go.Scatter(x=[HORAS[ref.valle.hora], HORAS[ref.pico.hora]], y=[ref.valle.kwh, ref.pico.kwh],
                             name="Referencia del reto (hogar típico)", mode="markers",
                             marker={"color": REFERENCIA, "size": 13, "symbol": "diamond"}, legendrank=7))
    # Franja de punta desde manifest.parametros.ventanas.punta (18, 19 y 20 → de 18:00 a 21:00).
    punta = artefactos.manifest.parametros.ventanas.punta
    inicio, fin = min(punta), max(punta) + 1
    fig.add_vrect(x0=min(punta) - 0.5, x1=max(punta) + 0.5, fillcolor=AMARILLO_PUNTA, opacity=0.18, line_width=0,
                  layer="below")
    # Rótulo fuera del área de datos (encima del borde superior): nunca tapa el total ni la referencia.
    fig.add_annotation(x=(min(punta) + max(punta)) / 2, xref="x", y=1, yref="paper", yanchor="bottom",
                       text=f"<b>Horario punta · {inicio:02d}:00–{fin:02d}:00</b>", showarrow=False,
                       font={"size": 12, "color": "black"}, bgcolor="#FEFCE8",
                       bordercolor=AMARILLO_PUNTA, borderwidth=1.5, borderpad=4)
    fig.update_layout(xaxis_title="Hora del día", yaxis_title="kWh promedio", hovermode="x unified", height=380,
                      legend={"orientation": "h", "y": -0.3, "traceorder": "normal"}, margin={"t": 40})
    fig.update_xaxes(type="category", tickvals=HORAS[::2])
    fig.update_yaxes(dtick=0.1)  # marcas cada 0,1 para leer la referencia (0,12 y 0,30)
    return fig


def render(artefactos: Artefactos) -> None:
    st.header("Ficha por cliente")
    h = _selector(artefactos)
    _cabecera(h, len(artefactos.hogares.hogares))
    st.subheader("Perfil energético de 24 horas")
    st.plotly_chart(_curva_24h(h, artefactos), width="stretch")
