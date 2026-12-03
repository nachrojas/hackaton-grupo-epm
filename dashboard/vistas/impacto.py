"""Vista 1 · Impacto El Niño (docs/03 §8.3).

a. Cuatro tiles por escala y escenario · b. Simulador «Pico Cero EPM (Central Virtual)» ·
c. Riesgo tarifario con el alza de la sesión · d. Aporte por producto.
Todo se lee de kpis_nino.json y manifest.parametros; los textos se arman con esos datos.
"""
import html

import plotly.graph_objects as go
import streamlit as st

from contract import reglas
from contract.schemas import Artefactos
from dashboard.estilo import (CSS, PRIMARIO, REFERENCIA, SEMAFORO, TEXTO, barra, caja_icono, con_unidad, cop,
                              encabezado, numero, seccion, svg, tarjeta)

ESCENARIOS = ("bajo", "base", "alto")
NOMBRE_RESPUESTA = {"bajo": "Baja", "base": "Base", "alto": "Alta"}  # «la respuesta» del hogar
NEUTRO = TEXTO  # texto principal #172B3A (punto 01)
ROJO = SEMAFORO["rojo"]
SECUNDARIO = "#5EAAA3"  # tono claro del primario: reducción por evento
# Fórmula de §7.10: Σ sobre TODOS los hogares de P(mora) × factura proyectada (no solo los que están en riesgo).
TEXTO_CARTERA = ("Suma, para todos los hogares, de la factura proyectada multiplicada por su probabilidad de mora. "
                 "Mide el monto en juego en toda la cartera; por eso puede ser mayor que cero aunque ningún "
                 "cliente cumpla el criterio de riesgo tarifario.")
MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
         "Noviembre", "Diciembre"]


# --- Formatos ---------------------------------------------------------------------------------------
def _principal(x: float) -> str:
    """Valor principal con 2 decimales; si es menor que 0,01, cifras significativas (no mostrar «0,00»)."""
    return numero(x, 2) if x == 0 or abs(x) >= 0.01 else numero(x)


def _detalle(x: float) -> str:
    """Valor de detalle con más precisión."""
    return numero(x, 1) if abs(x) >= 100 else numero(x)


def _cop_corto(x: float) -> str:
    """Montos grandes abreviados en millones."""
    if abs(x) >= 1e9:
        return f"${numero(x / 1e6, 0)} millones"
    if abs(x) >= 1e6:
        return f"${numero(x / 1e6, 1)} millones"
    return cop(x)


def _duracion(horas: float) -> str:
    """Horas equivalentes de demanda nacional: en minutos si es menos de una hora."""
    if horas < 1:
        return f"{numero(horas * 60, 0)} minutos"
    return f"{numero(horas, 1)} horas"


def _extremos(minimo: float, maximo: float) -> None:
    """Rótulos fijos de los extremos del deslizador de participación (sus límites, sin moverlo).

    Solo en ese deslizador (clase st-key-vpp_participacion): se ocultan los extremos que Streamlit
    muestra al pasar el mouse, para no duplicarlos, y la línea recibe un contorno suave.
    """
    st.markdown(
        "<style>"
        ".st-key-vpp_participacion [data-testid='stSliderTickBar']{display:none}"
        ".st-key-vpp_participacion [data-baseweb='slider'] > div > div"
        "{box-shadow:0 0 0 1px rgba(15,118,110,.45);border-radius:4px}"
        "</style>"
        f"<div style='display:flex;justify-content:space-between;margin-top:-.9rem' class='ice-uni'>"
        f"<span>{numero(minimo, 0)} %</span><span>{numero(maximo, 0)} %</span></div>",
        unsafe_allow_html=True,
    )


def _sin_escala(artefactos: Artefactos) -> str:
    """Insignia para las secciones que la guía fija por 100.000 hogares (no cambian con la escala, §8.3 b y d)."""
    por = numero(artefactos.manifest.parametros.escalas.por_100k, 0)
    return (f"<span class='ice-badge' title='Esta sección no cambia con el selector de escala' "
            f"style='margin-left:.4rem'>Siempre por cada {por} hogares</span>")


def _info(texto: str) -> str:
    """Ícono de información con tooltip."""
    return (f"<span title='{html.escape(texto, quote=True)}' style='cursor:help'>"
            f"{svg('info', '#6B7280', 14)}</span>")


def _mes(aaaa_mm: str) -> str:
    anio, mes = aaaa_mm.split("-")
    return f"{MESES[int(mes) - 1]} {anio}"


def _nombre_corto(nombre_display: str) -> str:
    """«EPM_A_TU_PUERTA · Recambio Eficiente (Nevera A)» → «Recambio Eficiente»."""
    nombre = nombre_display.partition(" · ")[2] or nombre_display
    return nombre.split(" (")[0]


def _contexto(artefactos: Artefactos, escala: str, escenario: str) -> str:
    p, n = artefactos.manifest.parametros, artefactos.manifest.n_hogares
    if escala == "muestra_22":
        return f"Escenario {escenario} calculado en la muestra de {n} hogares."
    if escala == "por_100k":
        return (f"Escenario {escenario} proyectado por cada {numero(p.escalas.por_100k, 0)} hogares, "
                f"a partir de una muestra de {n} hogares.")
    return (f"Escenario {escenario} proyectado al universo EPM ({numero(p.escalas.universo_epm, 0)} clientes), "
            f"a partir de una muestra de {n} hogares.")


def _unidad_escala(artefactos: Artefactos, escala: str) -> str:
    p, n = artefactos.manifest.parametros, artefactos.manifest.n_hogares
    return {"muestra_22": f"En la muestra de {n} hogares",
            "por_100k": f"Por cada {numero(p.escalas.por_100k, 0)} hogares",
            "universo_epm": "En el universo EPM"}[escala]


# --- a. Indicadores ---------------------------------------------------------------------------------
def _tarjeta(icono: str, titulo: str, valor: str, descripcion: str, detalle: str, color: str = PRIMARIO,
             color_icono: str = PRIMARIO, extra: str = "") -> str:
    return (
        "<div class='ice-card ice-comp'>"
        f"<div class='ice-estado' style='font-size:1rem;color:{NEUTRO}'>{svg(icono, color_icono)}{titulo}</div>"
        f"<div class='ice-val ice-val-p' style='color:{color}'>{valor}</div>"
        f"<div class='ice-lbl' style='font-size:.9rem'>{descripcion}</div>{extra}"
        f"<hr class='ice-sep'>{detalle}</div>"
    )


def _tiles(artefactos: Artefactos) -> None:
    escala, escenario = st.session_state["escala"], st.session_state["escenario"]
    p = artefactos.manifest.parametros
    k = getattr(getattr(artefactos.kpis_nino.kpis, escala), escenario)
    v = artefactos.kpis_nino.ventana_nino
    evento = next((a for a in artefactos.kpis_nino.aporte_por_producto if a.tipo_impacto == "evento"), None)
    seccion(1, "Indicadores ante El Niño", _contexto(artefactos, escala, escenario), "hoja")
    tarjetas = (
        _tarjeta("hoja", "Ahorro energético", con_unidad(_principal(k.gwh_ahorrados), "GWh"),
                 "Ahorro estimado durante El Niño",
                 f"<div>Equivalente a {_detalle(k.gwh_ahorrados * 1000)} MWh · ≈ "
                 f"{_duracion(k.equivalencias.horas_demanda_nacional)} de demanda nacional</div>"
                 f"<div class='ice-uni'>{_mes(v.inicio)} – {_mes(v.fin)}</div>")
        + _tarjeta("baja", "Reducción estructural en punta", con_unidad(_principal(k.mw_estructurales), "MW"),
                   f"Reducción estimada a las {p.ventanas.hora_mw:02d}:00",
                   f"<div>Equivalente a {_detalle(k.mw_estructurales * 1000)} kW</div>")
        + _tarjeta("rayo", "Central virtual", con_unidad(_principal(k.mw_evento_vpp), "MW"),
                   "Potencia liberada por evento",
                   f"<div>Eventos de {numero(p.vpp.duracion_h, 0)} horas</div>"
                   + (f"<div class='ice-uni'>{_nombre_corto(evento.nombre_display)}</div>" if evento else ""))
        + _tarjeta("personas", "Clientes en riesgo", numero(k.clientes_en_riesgo_n, 0),
                   f"{numero(k.clientes_en_riesgo_pct, 1)} % de los hogares",
                   f"<div class='ice-lbl'>Cartera expuesta {_info(TEXTO_CARTERA)}</div>"
                   f"<div class='ice-val'>{_cop_corto(k.cartera_expuesta_cop)}</div>"
                   f"<div class='ice-uni'>COP · Alza tarifaria base del {numero(100 * p.escenarios.alza_base, 0)} %</div>",
                   color=ROJO, color_icono=ROJO, extra=barra(k.clientes_en_riesgo_pct, ROJO))
    )
    st.markdown(f"<div class='ice-grid'>{tarjetas}</div>", unsafe_allow_html=True)


# --- b. Simulador Pico Cero EPM ---------------------------------------------------------------------
def _restablecer(participacion: int) -> None:
    st.session_state["vpp_participacion"] = participacion
    st.session_state["vpp_respuesta"] = "base"


def _simulador(artefactos: Artefactos) -> None:
    p, n = artefactos.manifest.parametros, artefactos.manifest.n_hogares
    evento = next((a for a in artefactos.kpis_nino.aporte_por_producto if a.tipo_impacto == "evento"), None)
    nombre = _nombre_corto(evento.nombre_display) if evento else "Central Virtual"
    escenario = st.session_state["escenario"]
    # Inicial (§8.3 b): participación = adopción del escenario de la sesión. Además, si el escenario de la
    # barra lateral cambia, el simulador se ajusta a ese escenario; los cambios manuales se respetan hasta entonces.
    if st.session_state.get("vpp_escenario") != escenario:
        st.session_state["vpp_escenario"] = escenario
        st.session_state["vpp_participacion"] = int(round(getattr(p.escenarios.adopcion, escenario) * 100))
        st.session_state["vpp_respuesta"] = escenario
    seccion(2, f"Simulador {nombre}", "Escenarios de participación en la central virtual "
            + _sin_escala(artefactos), "rayo")

    with tarjeta("impacto_simulador"):
        c1, c2 = st.columns([1, 1], gap="large")
        opciones = list(range(0, 101, 5))
        with c1:
            st.select_slider("Participación de hogares", options=opciones, key="vpp_participacion",
                             format_func=lambda x: f"{x} %")
            _extremos(opciones[0], opciones[-1])
        c2.segmented_control(
            "Respuesta por hogar", ESCENARIOS, key="vpp_respuesta",
            format_func=lambda r: f"{NOMBRE_RESPUESTA[r]} · {numero(100 * getattr(p.escenarios.respuesta_vpp, r), 0)} %")
        participacion = st.session_state["vpp_participacion"]
        respuesta = st.session_state["vpp_respuesta"] or "base"  # si se deselecciona, se usa base
        fila = next(s for s in artefactos.kpis_nino.sensibilidad_vpp
                    if s.participacion_pct == participacion and s.respuesta == respuesta)
        horas, precio = p.vpp.duracion_h, p.mercado.precio_bolsa_ref_cop_kwh
        mw_m = fila.mw_evento_muestra
        resultados = (
            "<hr class='ice-sep' style='margin:.2rem 0 .6rem'>"
            "<div class='ice-h'>Impacto proyectado por evento</div><div class='ice-kpis'>"
            + f"<div><div class='ice-lbl'>Potencia liberada</div><div class='ice-val' style='color:{PRIMARIO}'>"
            f"{con_unidad(_principal(fila.mw_evento_por_100k), 'MW')}</div></div>"
            + f"<div><div class='ice-lbl'>Energía desplazada</div><div class='ice-val' style='color:{PRIMARIO}'>"
            f"{con_unidad(_principal(fila.mw_evento_por_100k * horas), 'MWh')}</div></div>"
            + f"<div><div class='ice-lbl'>Valor económico</div><div class='ice-val' style='color:{PRIMARIO}'>"
            f"{_cop_corto(fila.valor_evento_cop_por_100k)}</div><div class='ice-uni'>COP/evento</div></div></div>"
            f"<div class='ice-uni' style='margin-top:.4rem'>Proyección por cada {numero(p.escalas.por_100k, 0)} "
            "hogares.</div><hr class='ice-sep' style='margin:.6rem 0 .2rem'>"
        )
        st.markdown(resultados, unsafe_allow_html=True)
        izq, der = st.columns([1, 1])
        with izq.popover("Supuestos de simulación", icon=":material/info:", type="tertiary"):
            st.markdown(
                f"- Cada evento dura **{numero(horas, 0)} h** y se valora al precio de bolsa de referencia "
                f"(**${numero(precio, 1)}/kWh**).\n"
                f"- Resultados extrapolados por cada {numero(p.escalas.por_100k, 0)} hogares a partir de la muestra.\n"
                "- La energía se desplaza fuera del horario punta; no representa necesariamente una reducción "
                "del consumo mensual.\n"
                f"- En la muestra de {n} hogares: {numero(mw_m)} MW · {numero(mw_m * horas)} MWh · "
                f"{cop(mw_m * horas * 1000 * precio)} por evento.")
        base = int(round(p.escenarios.adopcion.base * 100))
        with der:
            # Misma acción; la clave solo permite darle el acabado secundario del punto 08.
            st.button("Restablecer escenario base", icon=":material/restart_alt:", type="secondary",
                      on_click=_restablecer, args=(base,), key="vpp_restablecer")


# --- c. Riesgo tarifario --------------------------------------------------------------------------
def _grafico_riesgo(puntos, elegido, color: str, tau_pct: float) -> go.Figure:
    """Gráfico escalonado: el riesgo es una clasificación por umbrales, no una curva continua."""
    fig = go.Figure()
    # Umbral τ (manifest.parametros.umbrales.tau): explica el salto a simple vista.
    fig.add_vline(x=tau_pct, line={"color": "rgba(198,40,40,0.55)", "dash": "dash", "width": 1.5})
    fig.add_annotation(x=tau_pct, y=1, yref="paper", yanchor="bottom", showarrow=False,
                       text=f"<b>Umbral tarifario del {numero(tau_pct, 0)} %</b>", font={"color": ROJO, "size": 12},
                       bgcolor="#FDECEC", borderpad=5)
    fig.add_trace(go.Scatter(
        x=[s.alza_pct for s in puntos], y=[s.clientes_en_riesgo_pct for s in puntos], mode="lines",
        line={"color": ROJO, "width": 3, "shape": "hv"}, fill="tozeroy", fillcolor="rgba(198,40,40,0.08)",
        hovertemplate="Alza %{x:.1f} %: %{y:.1f} % de clientes en riesgo<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[elegido.alza_pct], y=[elegido.clientes_en_riesgo_pct], mode="markers",
        marker={"color": color, "size": 13, "line": {"color": "white", "width": 2}}, hoverinfo="skip"))
    fig.add_vline(x=elegido.alza_pct, line={"color": REFERENCIA, "dash": "dash", "width": 1})
    fig.add_annotation(x=elegido.alza_pct, y=elegido.clientes_en_riesgo_pct, yshift=26, showarrow=False,
                       text=f"<b>{numero(elegido.clientes_en_riesgo_pct, 1)} %</b>", font={"color": "white", "size": 13},
                       bgcolor=color, borderpad=5)
    fig.update_layout(height=300, showlegend=False, margin={"t": 40, "b": 10}, xaxis_title="Alza tarifaria")
    fig.update_xaxes(ticksuffix=" %")
    fig.update_yaxes(ticksuffix=" %", range=[0, 108])
    return fig


def _riesgo(artefactos: Artefactos) -> None:
    p, n = artefactos.manifest.parametros, artefactos.manifest.n_hogares
    u = p.umbrales
    escala = st.session_state["escala"]
    seccion(3, "Simulador de riesgo tarifario",
            "Escenario editable de estrés tarifario (supuesto de simulación, no cifra oficial)", "personas")
    with tarjeta("impacto_riesgo"):
        st.select_slider("Alza tarifaria seleccionada", options=p.escenarios.alza_pct, key="alza_pct",
                         format_func=lambda x: f"{numero(x, 1)} %")
        alza = st.session_state["alza_pct"]
        puntos = artefactos.kpis_nino.sensibilidad_alza
        elegido = next(s for s in puntos if s.alza_pct == alza)

        universo = getattr(p.escalas, escala)
        clientes = reglas.escalar(elegido.clientes_en_riesgo_n, universo, n, es_conteo=True)
        cartera = reglas.escalar(elegido.cartera_expuesta_cop, universo, n)
        color = ROJO if elegido.clientes_en_riesgo_n > 0 else NEUTRO  # sin riesgo → color neutro
        graf, res = st.columns([2, 1], gap="medium")
        graf.plotly_chart(_grafico_riesgo(puntos, elegido, color, 100 * u.tau), width="stretch")
        res.markdown(
            "<div class='ice-panel'>"
            f"<div class='ice-lbl'>Clientes en riesgo</div><div class='ice-val' style='color:{color}'>"
            f"{numero(clientes, 0)}</div><div class='ice-uni'>{_unidad_escala(artefactos, escala)}</div>"
            "<hr class='ice-sep'>"
            f"<div class='ice-lbl'>Proporción en riesgo</div><div class='ice-val' style='color:{color}'>"
            f"{numero(elegido.clientes_en_riesgo_pct, 1)} %</div>{barra(elegido.clientes_en_riesgo_pct, color)}"
            "<hr class='ice-sep'>"
            f"<div class='ice-lbl'>Cartera expuesta {_info(TEXTO_CARTERA)}</div>"
            f"<div class='ice-val'>{_cop_corto(cartera)}</div>"
            f"<div class='ice-uni'>COP · Alza del {numero(alza, 1)} %</div></div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='ice-neutro'>"
            f"<div class='ice-estado' style='margin-bottom:.2rem'>{svg('info', '#4B5563', 16)}Cómo interpretar el gráfico</div>"
            f"<div>La clasificación de riesgo requiere una probabilidad de mora ≥ {numero(100 * u.p_amarillo, 0)} % "
            f"y un aumento de factura ≥ {numero(100 * u.tau, 0)} %. Como el aumento de factura es el recargo CREG más "
            f"el alza, desde un alza del {numero(100 * u.tau, 0)} % todos los hogares con mora alta cumplen la segunda "
            "condición, aunque no tengan recargo: por eso el salto.</div>"
            f"<div class='ice-uni' style='margin-top:.25rem'>Escenario ilustrativo basado en {n} hogares (cada uno es "
            f"el {numero(100 / n, 2)} % de la muestra); no es una predicción de toda la población de EPM.</div></div>",
            unsafe_allow_html=True,
        )


# --- d. Aporte por producto -----------------------------------------------------------------------
def _barras_html(titulo: str, subtitulo: str, filas: list[tuple[str, str, float, str]], leyenda: str = "") -> str:
    maximo = max((v for _, _, v, _ in filas), default=0) or 1
    cuerpo = "".join(
        f"<div title='{html.escape(completo, quote=True)}' style='margin:.45rem 0'>"
        f"<div style='display:flex;justify-content:space-between;font-size:.9rem;color:{TEXTO}'>"
        f"<span>{html.escape(corto)}</span><b>{numero(v, 1) if v else '0'}</b></div>{barra(100 * v / maximo, color)}</div>"
        for corto, completo, v, color in filas
    )
    # Sin tarjeta propia: los dos gráficos comparten la superficie de la sección (punto 09).
    return (f"<div><div class='ice-h' style='font-size:1.05rem'>{titulo}</div>"
            f"<div class='ice-uni'>{subtitulo}</div>{cuerpo}{leyenda}</div>")


def _punto(color: str, texto: str) -> str:
    return (f"<span style='display:inline-flex;align-items:center;gap:.35rem;margin-right:1rem'>"
            f"<span style='width:.7rem;height:.7rem;border-radius:50%;background:{color}'></span>{texto}</span>")


def _aporte(artefactos: Artefactos) -> None:
    escenario = st.session_state["escenario"]
    seccion(4, "Aporte por producto", f"Escenario {escenario} " + _sin_escala(artefactos), "barras")
    aportes = artefactos.kpis_nino.aporte_por_producto

    def filas(campo: str) -> list[tuple[str, str, float, str]]:
        # GWh → MWh y MW → kW (× 1.000): números más intuitivos con 1 decimal.
        datos = [(_nombre_corto(a.nombre_display), a.nombre_display, 1000 * getattr(getattr(a, campo), escenario),
                  SECUNDARIO if (campo == "mw_por_100k" and a.tipo_impacto == "evento") else PRIMARIO)
                 for a in aportes]
        return sorted(datos, key=lambda f: f[2], reverse=True)

    hay_evento = any(a.tipo_impacto == "evento" for a in aportes)
    leyenda = (f"<div class='ice-uni' style='margin-top:.6rem'>{_punto(PRIMARIO, 'Reducción estructural')}"
               f"{_punto(SECUNDARIO, 'Reducción por evento (no se suma a la estructural)')}</div>" if hay_evento else "")
    # Una sola superficie blanca para los dos gráficos y, dentro, la nota metodológica sobre fondo neutro.
    st.markdown(
        "<div class='ice-card'><div class='ice-grid ice-aporte'>"
        + _barras_html("Ahorro energético por producto", f"MWh estimados · Escenario {escenario}",
                       filas("gwh_por_100k"))
        + _barras_html("Reducción de potencia en punta", f"kW estimados · Escenario {escenario}",
                       filas("mw_por_100k"), leyenda)
        + "</div><div class='ice-neutro ice-nota'>" + svg("info", "#4B5563", 16)
        + "<span>La longitud de cada barra se escala respecto al mayor valor de su gráfico; una barra completa no "
        "representa el 100 % del aporte total.</span></div></div>",
        unsafe_allow_html=True,
    )


def render(artefactos: Artefactos) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    encabezado("Impacto El Niño", "Análisis del impacto energético y financiero ante El Niño.")
    _tiles(artefactos)
    _simulador(artefactos)
    _riesgo(artefactos)
    _aporte(artefactos)
