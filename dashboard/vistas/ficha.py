"""Vista 3 · Ficha por cliente (docs/03 §8.5).

Orden de §8.5 en 6 secciones numeradas: 01 resumen (b), 02 perfil (c), 03 meta (d), 04 plan (e),
05 riesgo y central virtual (f, g) y 06 validación técnica (h).
Piezas de diseño (tarjetas, secciones, íconos Lucide) en dashboard/estilo.py.
"""
import html

import plotly.graph_objects as go
import streamlit as st

from contract import reglas
from contract.schemas import Artefactos, Hogar, Recomendacion
from dashboard.estilo import CAPAS, CSS, INYECCION, PRIMARIO, REFERENCIA, SEMAFORO, cop, numero
from dashboard.estilo import barra as _barra
from dashboard.estilo import caja_icono as _caja_icono
from dashboard.estilo import estado as _estado
from dashboard.estilo import kpi as _kpi
from dashboard.estilo import seccion as _seccion
from dashboard.estilo import svg as _svg
from dashboard.estilo import tarjeta

NOMBRES_CAPAS = {"permanente": "Permanente", "alta_potencia": "Alta potencia", "motores": "Motores", "resto": "Resto"}
HORAS = [f"{h:02d}:00" for h in range(24)]
AMARILLO_PUNTA = SEMAFORO["amarillo"]  # mismo amarillo del semáforo (elegido por Henry)
OBSERVADO = CAPAS["permanente"]  # azul de la paleta: contrasta con la barra y las bandas
# Nombre legible del código oficial de §6.1 (solo presentación; el código sigue en los datos).
NOMBRE_CODIGO = {
    "EFICIENCIA": "Eficiencia", "EPM_A_TU_PUERTA": "EPM a tu puerta", "SOLAR": "Solar",
    "SOLAR_COMUNITARIA": "Solar comunitaria", "SOLAR_BATERIAS": "Solar + baterías", "PREPAGO": "Prepago",
}
ICONO_PRODUCTO = {
    ("EFICIENCIA", None): "diagnostico",
    ("EPM_A_TU_PUERTA", "RECAMBIO_EFICIENTE"): "nevera",
    ("EPM_A_TU_PUERTA", "MANTENIMIENTO_REACTIVA"): "llave",
    ("SOLAR_COMUNITARIA", "CENTRAL_VIRTUAL"): "rayo",
    ("SOLAR", None): "sol",
    ("SOLAR_BATERIAS", None): "bateria",
    ("PREPAGO", None): "billetera",
}
TEXTO_META = {
    "rojo": ("alerta", "El hogar supera la meta energética proyectada"),
    "amarillo": ("alerta", "El hogar está cerca del límite de su meta"),
    "verde": ("ok", "El hogar se mantiene por debajo de su meta"),
}

# --- a, b y c ---------------------------------------------------------------------------------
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
    with tarjeta("ficha_ice", c1):
        _recuadro("ICE", f"<span style='color:{PRIMARIO}'>{numero(h.ice.total, 1)}</span>"
                         f"<span style='font-size:1.1rem;font-weight:400;opacity:0.6'> / 100</span>",
                  f"Ranking {h.ice.ranking} de {n_hogares}")
    with tarjeta("ficha_segmento", c2):
        _recuadro("Segmento", f"{h.segmento.id} · {h.segmento.nombre}",
                  f"Tercil de consumo: {h.segmento.tercil_consumo}")
    with tarjeta("ficha_semaforo", c3):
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


# --- d. Meta --------------------------------------------------------------------------------
def _grafico_meta(h: Hogar) -> go.Figure:
    m = h.meta_creg
    tope = max(m.proyeccion_dic_ene_kwh_dia, m.consumo_dic_ene_obs_kwh_dia, m.banda_110_kwh_dia) * 1.15
    bandas = [(0, m.banda_90_kwh_dia, "verde", "< 90 % de la meta"),
              (m.banda_90_kwh_dia, m.banda_110_kwh_dia, "amarillo", "90–110 % de la meta"),
              (m.banda_110_kwh_dia, tope, "rojo", "> 110 % de la meta")]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[m.proyeccion_dic_ene_kwh_dia], y=[""], orientation="h", width=0.32,
                         marker={"color": PRIMARIO, "cornerradius": 6}, name="Proyección",
                         hovertemplate="Proyección: %{x:.2f} kWh/día<extra></extra>"))
    fig.add_trace(go.Scatter(x=[m.consumo_dic_ene_obs_kwh_dia], y=[""], mode="markers", name="Observado dic–ene",
                             marker={"color": OBSERVADO, "size": 17, "symbol": "diamond",
                                     "line": {"color": "white", "width": 2}},
                             hovertemplate="Observado dic–ene: %{x:.2f} kWh/día<extra></extra>"))
    for x0, x1, color, nombre in bandas:
        fig.add_vrect(x0=x0, x1=x1, fillcolor=SEMAFORO[color], opacity=0.18, line_width=0, layer="below")
        # Trazo vacío solo para que la banda aparezca en la leyenda.
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=nombre, hoverinfo="skip",
                                 marker={"color": SEMAFORO[color], "opacity": 0.35, "size": 12, "symbol": "square"}))
    fig.add_vline(x=m.meta_kwh_dia, line={"color": "black", "width": 3})
    fig.add_annotation(x=m.meta_kwh_dia, y=1, yref="paper", yanchor="bottom", showarrow=False,
                       text=f"<b>Meta {numero(m.meta_kwh_dia)}</b>", font={"size": 13})
    fig.update_layout(height=210, margin={"t": 30, "b": 10, "l": 10, "r": 10}, barmode="overlay",
                      legend={"orientation": "h", "y": -0.55}, xaxis_title="kWh/día")
    fig.update_xaxes(range=[0, tope])
    return fig


def _meta(h: Hogar) -> None:
    """d. Cumplimiento de la meta CREG: meta, proyección, desviación, gráfico de bala y alerta."""
    m = h.meta_creg
    _seccion(3, "Meta energética CREG", "Identificación del problema frente a El Niño", "meta")
    with tarjeta("ficha_meta"):
        if not m.aplica:
            texto = ("N/A meta (autogenerador con créditos de energía)" if m.motivo_na == "autogenerador_con_creditos"
                     else "N/A meta (menos de 180 días válidos)")
            st.info(texto)
            return
        color = SEMAFORO[h.semaforo.meta]
        desviacion = 100 * (m.r_proyectado - 1)
        sentido = "Sobre la meta" if desviacion > 0 else "Bajo la meta"
        st.markdown(
            "<div class='ice-h' style='font-size:1.1rem'>Cumplimiento de la meta energética CREG</div>"
            "<div class='ice-lbl'>Proyección de consumo · Diciembre 2026 – Enero 2027</div><hr class='ice-sep'>"
            "<div class='ice-kpis'>"
            + _kpi("Meta diaria", numero(m.meta_kwh_dia), "kWh/día")
            + _kpi("Consumo proyectado", f"≈ {numero(m.proyeccion_dic_ene_kwh_dia)}", "kWh/día")
            + _kpi("Desviación de la meta", f"{'+' if desviacion > 0 else '−'}{numero(abs(desviacion), 0)} %",
                   sentido, color=color)
            + "</div>",
            unsafe_allow_html=True,
        )
        st.plotly_chart(_grafico_meta(h), width="stretch")
        icono, mensaje = TEXTO_META[h.semaforo.meta]
        st.markdown(_estado(icono, color, mensaje, f"Relación proyección/meta: R = {numero(m.r_proyectado)}"),
                    unsafe_allow_html=True)


# --- e. Plan ---------------------------------------------------------------------------------
def _comparacion(r: Recomendacion, h: Hogar) -> str:
    """Barras del consumo permanente del hogar frente a su referencia (la señal «W vs. W» de §7.9).

    Color neutro: el modelo define un solo umbral para esta señal, no niveles de gravedad.
    """
    if r.senal.metrica != "b_ratio" or "preventivo" in r.senal.texto.lower():
        return ""
    filas = [("Este hogar", h.metricas.w_permanente, PRIMARIO),
             ("Mediana del segmento", h.metricas.w_referencia_cb, "#9CA3AF")]
    maximo = max(v for _, v, _ in filas) or 1
    barras = "".join(
        f"<div class='ice-cmp'><span>{e}</span>{_barra(100 * v / maximo, c)}<b style='text-align:right'>"
        f"{numero(v, 0)} W</b></div>"
        for e, v, c in filas
    )
    return f"<hr class='ice-sep'><div class='ice-h'>Consumo permanente comparado</div>{barras}"


def _senal_legible(r: Recomendacion, h: Hogar, artefactos: Artefactos) -> str:
    """La misma señal de §7.9, redactada en lenguaje claro (solo presentación, mismos valores).

    Solo P(mora) lleva color, porque es la única señal con niveles definidos en el modelo
    (p_amarillo y p_rojo). Las demás se destacan en negrita neutra.
    """
    s, m = r.senal, h.metricas
    piso = artefactos.manifest.parametros.creg.piso_subsistencia_kwh_mes
    punta = artefactos.manifest.parametros.ventanas.punta
    horario = f"{min(punta):02d}:00 y {max(punta) + 1:02d}:00"  # de ventanas.punta (18, 19, 20 → 18:00 y 21:00)
    if "preventivo" in s.texto.lower():
        return "No hay una señal dominante: se recomienda un diagnóstico preventivo."
    if s.metrica == "b_ratio":
        return (f"El consumo permanente del hogar está un "
                f"{_clave(f'{numero(100 * (m.b_ratio - 1), 0)} % por encima')} de la mediana de su segmento.")
    if s.metrica == "motores_rel":
        return (f"El consumo de motores del hogar está un "
                f"{_clave(f'{numero(100 * (m.motores_rel - 1), 0)} % por encima')} de la mediana de su segmento.")
    if s.metrica == "reactiva_cop_12m":
        return f"Se le cobraron {_clave(cop(s.valor))} por energía reactiva en los últimos 12 meses."
    if s.metrica == "horas_reactiva_pct":
        return f"El {_clave(f'{numero(s.valor, 0)} %')} de las horas registra energía reactiva en exceso."
    if s.metrica == "f_flex_pct":
        return (f"El {_clave(f'{numero(m.f_flex_pct, 0)} %')} de su consumo entre {horario} son motores que se "
                f"pueden desplazar ({numero(1000 * h.vpp.kw_flex, 0)} W).")
    if s.metrica == "kwh_mes":
        extra = (f"el {numero(m.diurna_pct, 0)} % de su consumo ocurre de día" if r.codigo == "SOLAR"
                 else f"el {numero(m.e_punta_pct, 0)} % ocurre entre {horario}")
        return (f"Consume {_clave(f'{numero(m.kwh_mes, 0)} kWh/mes')}, {numero(m.kwh_mes - piso, 0)} por encima del "
                f"bloque subsidiado, y {extra}.")
    if s.metrica == "p_mora":
        # Color según el nivel de riesgo de los umbrales del modelo.
        u = artefactos.manifest.parametros.umbrales
        nivel = "rojo" if s.valor >= u.p_rojo else "amarillo" if s.valor >= u.p_amarillo else "verde"
        return (f"El hogar presenta una probabilidad de mora del "
                f"{_clave(f'{numero(100 * s.valor, 0)} %', SEMAFORO[nivel])}.")
    if s.metrica == "cv_factura":
        return (f"Sus facturas varían mucho de un mes a otro (coeficiente de variación "
                f"{_clave(numero(s.valor, 2))}).")
    return html.escape(s.texto)


def _clave(texto: str, color: str = "#1F2937") -> str:
    """Resalta el indicador clave del motivo (negrita neutra; color solo con niveles del modelo)."""
    return f"<b style='color:{color}'>{texto}</b>"


def _motivo(r: Recomendacion, h: Hogar, artefactos: Artefactos, compartida_por: list[int] | None = None) -> str:
    """Bloque gris «¿Por qué…?». Si varias recomendaciones comparten la señal, se muestra una sola vez."""
    titulo = "¿Por qué se recomiendan estas acciones?" if compartida_por else "¿Por qué se recomienda?"
    nota = ""
    if compartida_por:
        numeros = [f"{n:02d}" for n in compartida_por]
        nota = (f"<div class='ice-uni' style='margin-top:.4rem'>Señal energética compartida por las "
                f"recomendaciones {', '.join(numeros[:-1])} y {numeros[-1]}.</div>")
    return (
        f"<div class='ice-neutro' style='margin-top:.5rem'>"
        f"<div class='ice-estado' style='margin-bottom:.3rem'>{_svg('info', '#4B5563', 18)}{titulo}</div>"
        f"<div>{_senal_legible(r, h, artefactos)}</div>{_comparacion(r, h)}{nota}</div>"
    )


def _fila(etiqueta: str, valor: str, unidad: str, bajo: str, alto: str, color: str, nota: str = "") -> str:
    """Indicador en una fila: etiqueta a la izquierda, valor y unidad a la derecha.

    Tooltip: rango bajo–alto (si difieren) y, opcionalmente, una nota (p. ej. los supuestos).
    """
    partes = ([f"Rango estimado: {bajo}–{alto}"] if bajo != alto else []) + ([nota] if nota else [])
    texto = html.escape("&#10;".join(partes), quote=True).replace("&amp;#10;", "&#10;")
    tooltip = (f" title='{texto}' style='cursor:help;color:{color}'" if partes else f" style='color:{color}'")
    return (
        "<div style='display:flex;justify-content:space-between;align-items:center;padding:.3rem 0'>"
        f"<span class='ice-lbl' style='font-size:.9rem'>{etiqueta}</span>"
        f"<div style='text-align:right'><div class='ice-val'{tooltip}>{valor}</div>"
        f"<div class='ice-uni'>{unidad}</div></div></div>"
    )


def _tarjeta(r: Recomendacion, h: Hogar, artefactos: Artefactos, con_motivo: bool) -> str:
    _, _, nombre = r.nombre_display.partition(" · ")
    evento = r.tipo_impacto == "evento"
    insignia = " <span class='ice-badge'>Por evento</span>" if evento else ""
    i = r.impacto
    aclaracion = ""
    if evento:
        # Ofertas por evento (§7.9): kWh = 0 porque desplazan consumo; el COP es una remuneración por
        # participar (valor en bolsa compartido con el hogar), con los supuestos de manifest.parametros.
        p = artefactos.manifest.parametros
        supuestos = (f"Supuestos: {p.vpp.eventos_mes} eventos/mes de {numero(p.vpp.duracion_h, 0)} h, precio de bolsa "
                     f"${numero(p.mercado.precio_bolsa_ref_cop_kwh, 1)}/kWh y "
                     f"{numero(100 * p.vpp.fraccion_valor_hogar, 0)} % "
                     "del valor para el hogar.")
        filas = (
            _fila("Ahorro energético", numero(i.kwh_mes.base), "kWh/mes",
                  numero(i.kwh_mes.bajo), numero(i.kwh_mes.alto), "#1F2937")
            + _fila("Remuneración estimada", cop(i.cop_mes.base), "COP/mes",
                    cop(i.cop_mes.bajo), cop(i.cop_mes.alto), "#1F2937", supuestos)
            + _fila("Reducción en punta", numero(i.w_20h.base), "W por evento",
                    numero(i.w_20h.bajo), numero(i.w_20h.alto), PRIMARIO)
        )
        aclaracion = ("<div class='ice-uni' style='margin-top:.35rem'>Esta oferta desplaza el consumo de la hora "
                      "punta a otros horarios; no reduce el consumo mensual.</div>")
    else:
        filas = (
            _fila("Ahorro energético", numero(i.kwh_mes.base), "kWh/mes",
                  numero(i.kwh_mes.bajo), numero(i.kwh_mes.alto), PRIMARIO)
            + _fila("Ahorro económico", cop(i.cop_mes.base), "COP/mes",
                    cop(i.cop_mes.bajo), cop(i.cop_mes.alto), PRIMARIO)
            + _fila("Reducción en punta", numero(i.w_20h.base),
                    f"W a las {artefactos.manifest.parametros.ventanas.hora_mw:02d}:00",
                    numero(i.w_20h.bajo), numero(i.w_20h.alto), "#1F2937")
        )
    return (
        "<div class='ice-card ice-comp'>"
        f"<div style='display:flex;gap:.7rem;align-items:center'>"
        f"{_caja_icono(ICONO_PRODUCTO[(r.codigo, r.subproducto)])}"
        f"<div><div class='ice-lbl'>{r.prioridad:02d} · {NOMBRE_CODIGO[r.codigo]}{insignia}</div>"
        f"<div style='font-size:1.05rem;font-weight:600'>{html.escape(nombre)}</div></div></div>"
        f"<hr class='ice-sep'><div class='ice-h'>Acción propuesta</div><div>{html.escape(r.accion)}</div>"
        f"<hr class='ice-sep'>{filas}{aclaracion}"
        f"{_motivo(r, h, artefactos) if con_motivo else ''}"
        "</div>"
    )


def _plan(h: Hogar, artefactos: Artefactos) -> None:
    """e. Hasta 3 tarjetas de igual altura; las que comparten señal muestran una justificación común debajo."""
    _seccion(4, "Plan de mejora personalizado", "Recomendaciones y ahorros estimados", "plan")
    recs = sorted(h.recomendaciones, key=lambda r: r.prioridad)
    grupos: dict[tuple, list[Recomendacion]] = {}
    for r in recs:
        grupos.setdefault((r.senal.metrica, r.senal.valor, r.senal.referencia, r.senal.texto), []).append(r)
    compartidas = [g for g in grupos.values() if len(g) > 1]
    en_grupo = {id(r) for g in compartidas for r in g}
    tarjetas = "".join(_tarjeta(r, h, artefactos, con_motivo=id(r) not in en_grupo) for r in recs)
    comunes = "".join(_motivo(g[0], h, artefactos, [r.prioridad for r in g]) for g in compartidas)
    st.markdown(f"<div class='ice-grid'>{tarjetas}</div>{comunes}", unsafe_allow_html=True)


# --- f y g. Riesgo y central virtual -----------------------------------------------------------
def _tarjeta_riesgo(h: Hogar, artefactos: Artefactos) -> str:
    p = h.pago
    u = artefactos.manifest.parametros.umbrales
    alza_pct = st.session_state["alza_pct"]
    df = reglas.delta_f(p.delta_f_recargo, alza_pct / 100.0)
    riesgo = reglas.en_riesgo(p.p_mora, df, u)
    alternativa = ("severidad", p.p_mora_severidad) if p.etiqueta_activa == "base" else ("base", p.p_mora_base)
    # Color de P(mora) según los umbrales del modelo (los mismos de reglas.semaforo_pago).
    nivel = "rojo" if p.p_mora >= u.p_rojo else "amarillo" if p.p_mora >= u.p_amarillo else "verde"
    # Definición exacta de «cliente en riesgo» (D3, §6.8): P(mora) ≥ p_amarillo y ΔF ≥ τ.
    # Se muestran las dos condiciones por separado (mismas comparaciones que reglas.en_riesgo).
    condiciones = [
        (f"Probabilidad de mora ≥ {numero(100 * u.p_amarillo, 0)} %", p.p_mora >= u.p_amarillo,
         f"{numero(100 * p.p_mora, 0)} %", SEMAFORO[nivel]),
        (f"Aumento de factura ≥ {numero(100 * u.tau, 0)} %", df >= u.tau, f"{numero(100 * df, 1)} %", "#1F2937"),
    ]
    filas = "".join(
        f"<div style='display:flex;align-items:center;gap:.5rem;margin:.2rem 0'>"
        f"<span style='color:#6B7280;width:1rem'>{'✓' if ok else '✗'}</span><span style='flex:1'>{texto}</span>"
        f"<b style='color:{color}'>{valor}</b></div>"
        for texto, ok, valor, color in condiciones
    )
    estado = (_estado("alerta", SEMAFORO["rojo"], "Cumple el criterio de riesgo") if riesgo
              else _estado("ok", SEMAFORO["verde"], "No cumple el criterio de riesgo"))
    return (
        "<div class='ice-card ice-comp'>"
        f"<div class='ice-estado' style='font-size:1rem'>{_svg('billetera')}Riesgo de pago</div>"
        f"<div class='ice-lbl' style='margin-top:.5rem'>Probabilidad de mora</div>"
        f"<div class='ice-val' style='color:{SEMAFORO[nivel]}'>{numero(100 * p.p_mora, 0)} %</div>"
        f"{_barra(100 * p.p_mora, SEMAFORO[nivel])}"
        f"<div class='ice-rng'>Alternativa ({alternativa[0]}): {numero(100 * alternativa[1], 0)} %</div>"
        "<hr class='ice-sep'><div style='display:grid;grid-template-columns:1fr 1fr;gap:.75rem'>"
        + _kpi("Aumento de la factura", f"+{numero(100 * df, 1)} %")
        + _kpi("Recargo CREG proyectado", cop(h.meta_creg.recargo_proyectado_cop_mes), "COP/mes")
        + "</div><hr class='ice-sep'>"
        f"<div class='ice-h'>Riesgo ante alza tarifaria</div>{estado}"
        f"<div class='ice-uni' style='margin:.35rem 0 .1rem'>Evaluación de las condiciones:</div>{filas}"
        "<div class='ice-uni' style='margin-top:.25rem'>Se deben cumplir ambas condiciones.</div></div>"
    )


def _tarjeta_central_virtual(h: Hogar) -> str:
    v = h.vpp
    # Se distingue el potencial de reducción (w_evento) de la elegibilidad para la central virtual (§7.5).
    if v.elegible:
        aporte = ("Este hogar podría contribuir a reducir la demanda eléctrica en horarios de mayor exigencia "
                  "mediante la flexibilización de su consumo.")
    elif v.w_evento.base > 0:
        aporte = ("El hogar presenta potencial de flexibilización, pero no alcanza el mínimo requerido para "
                  f"participar en la central virtual.<br>Potencial estimado: <b>{numero(v.w_evento.base, 1)} W</b> "
                  "por evento.")
    else:
        aporte = "El hogar no presenta potencial de flexibilización en el horario punta."
    return (
        # Columna flexible: el bloque «Aporte ante El Niño» queda al fondo y las tarjetas igualan su altura.
        "<div class='ice-card ice-comp' style='display:flex;flex-direction:column'>"
        f"<div class='ice-estado' style='font-size:1rem'>{_svg('rayo')}Central virtual</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-top:.5rem'>"
        + _kpi("Consumo en la ventana de punta", f"{numero(v.kw_ventana, 3)} kW")
        + _kpi("Potencia flexible", f"{numero(v.kw_flex, 3)} kW", f"≈ {numero(1000 * v.kw_flex, 0)} W", color=PRIMARIO)
        + "</div>"
        # Barra con f_flex_pct (§7.8): % del consumo de 18:00–21:00 que son motores desplazables.
        + f"<div class='ice-lbl' style='margin-top:.5rem'>Parte flexible del consumo en punta: "
        f"<b>{numero(h.metricas.f_flex_pct, 1)} %</b></div>{_barra(h.metricas.f_flex_pct, PRIMARIO)}"
        + "<hr class='ice-sep'>"
        + _kpi("Reducción por evento", f"{numero(v.w_evento.base, 1)} W", "escenario base")
        + f"<div style='margin-top:auto;padding-top:.6rem'><div class='ice-neutro'>"
        f"<div class='ice-estado' style='margin:.15rem 0 .3rem'>{_svg('hoja', PRIMARIO, 20)}Aporte ante El Niño</div>"
        f"<div>{aporte}</div></div></div>"
        + "</div>"
    )


# --- h. Validación técnica ----------------------------------------------------------------------
def _validacion(h: Hogar) -> None:
    """h. Cobertura, huecos internos, error de conciliación y cierre NILM."""
    c = h.calidad
    _seccion(6, "Validación técnica", "Calidad de datos y cierre NILM", "escudo")
    cierre = (_estado("ok", SEMAFORO["verde"], "Cierre NILM correcto") if c.nilm_cierre_ok
              else _estado("alerta", SEMAFORO["rojo"], "Cierre NILM no cumplido"))
    st.markdown(
        "<div class='ice-card ice-comp'>"
        f"<div class='ice-estado' style='font-size:1rem'>{_svg('datos')}Calidad de datos</div>"
        "<hr class='ice-sep'>"
        "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem;align-items:center'>"
        f"<div><div class='ice-lbl'>Cobertura de 18 meses</div><div class='ice-val'>{numero(c.cobertura_18m_pct, 1)} %</div>"
        f"{_barra(c.cobertura_18m_pct, PRIMARIO)}</div>"
        + _kpi("Huecos internos", f"{numero(c.huecos_internos_pct, 1)} %")
        + _kpi("Error de conciliación (mediana)", f"{numero(c.conciliacion_error_mediano_pct, 1)} %")
        + f"<div>{cierre}</div></div></div>",
        unsafe_allow_html=True,
    )


def render(artefactos: Artefactos) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.header("Ficha por cliente")
    h = _selector(artefactos)
    _seccion(1, "Resumen del hogar", "ICE, segmento y semáforo", "resumen")
    _cabecera(h, len(artefactos.hogares.hogares))
    _seccion(2, "Perfil energético de 24 horas", "Curva de consumo de 24 horas", "perfil")
    with tarjeta("ficha_perfil"):  # gráfico sobre superficie blanca, no suelto sobre el fondo gris
        st.plotly_chart(_curva_24h(h, artefactos), width="stretch")
    _meta(h)
    _plan(h, artefactos)
    _seccion(5, "Riesgo de pago y central virtual", "Impacto financiero y energético", "rayo")
    st.markdown(f"<div class='ice-grid'>{_tarjeta_riesgo(h, artefactos)}"
                f"{_tarjeta_central_virtual(h)}</div>", unsafe_allow_html=True)
    _validacion(h)
