"""Vista 2 · Tabla del ICE (docs/03 §8.4).

a. Tabla de 22 filas ordenada por ICE y descarga de ice_tabla.csv tal cual (escenario base).
b. ΔF y semáforos de pago y final recalculados con contract.reglas y el alza de la sesión.
c. Filtros por segmento, color y producto; al seleccionar una fila se abre la Ficha (?hogar=).

Desvío consciente de §8.4 (decisión de Henry, responsable visual): en lugar de los emojis
🟢🟡🔴, el semáforo es un círculo plano con los colores de la paleta (§8.7), igual que en la
Ficha por cliente, seguido del color y el motivo en texto oscuro. Como una celda de texto de
st.dataframe solo admite un color, la celda se dibuja como una pequeña imagen SVG.
"""
import base64

import pandas as pd
import streamlit as st

from contract import reglas
from contract.schemas import Artefactos
from dashboard import carga
from dashboard.estilo import CSS, SEMAFORO, encabezado, nombre_producto, numero, svg, tarjeta

COLORES = ("verde", "amarillo", "rojo")


def _celda_semaforo(color: str, motivo: str) -> str:
    """Imagen SVG (data URI) con el círculo de la paleta y el texto «Color · motivo»."""
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='170' height='28'>"
        f"<circle cx='10' cy='14' r='5' fill='{SEMAFORO[color]}'/>"  # círculo de 10 px (punto 10)
        "<text x='22' y='19' font-family='Source Sans Pro, Segoe UI, sans-serif' font-size='14' fill='#31333F'>"
        f"{color.capitalize()} · {motivo}</text></svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _nombre_corto(nombre_display: str) -> str:
    """«EPM_A_TU_PUERTA · Recambio Eficiente (Nevera A)» → «Recambio Eficiente» (solo para el filtro)."""
    return (nombre_display.partition(" · ")[2] or nombre_display).split(" (")[0]


def _tabla(artefactos: Artefactos, alza: float) -> pd.DataFrame:
    """Filas de ice_tabla con ΔF y semáforos recalculados con reglas para el alza dada (§8.4 b)."""
    u = artefactos.manifest.parametros.umbrales
    hogares = {h.id_service: h for h in artefactos.hogares.hogares}
    filas = []
    for f in artefactos.ice_tabla:
        h = hogares[f.id_service]
        df = reglas.delta_f(h.pago.delta_f_recargo, alza)
        pago = reglas.semaforo_pago(h.pago.p_mora, df, u)
        final, motivo = reglas.semaforo_final(h.semaforo.meta, pago)
        filas.append({
            "id": f.id_service,
            "segmento": f"{f.segmento_id} · {f.segmento_nombre}",
            "ice": f.ice, "cb": f.cb, "pf": f.pf, "mm": f.mm, "sp": f.sp,
            "semaforo": _celda_semaforo(final, motivo),
            "color": final,
            # ΔF en % (como en la Ficha): 0,275 se lee «27,5 %» y no «0,28».
            "r": f.r_proyectado, "p_mora": f.p_mora, "delta_f": 100 * df,
            "permanente": f.uso_permanente_pct, "alta_potencia": f.uso_alta_potencia_pct,
            "motores": f.uso_motores_pct, "resto": f.uso_resto_pct,
            "kw_flex": f.kw_flex_ventana,
            "productos": [p for p in (f.producto_1, f.producto_2, f.producto_3) if p],
        })
    # Orden por ICE: el ICE no depende del alza (§7.8), así que el orden no cambia al recalcular.
    return pd.DataFrame(filas).sort_values("ice", ascending=False, kind="stable").reset_index(drop=True)


def _filtros(df: pd.DataFrame) -> pd.DataFrame:
    """c. Filtros por segmento, color y producto (vacío = sin filtrar)."""
    productos = sorted({p for lista in df["productos"] for p in lista}, key=_nombre_corto)
    # Contenedor propio para los filtros, separado de la tabla (punto 10); mismos filtros y orden.
    c1, c2, c3 = tarjeta("tabla_filtros").columns(3)
    segmentos = c1.multiselect("Segmento", sorted(df["segmento"].unique()), placeholder="Todos")
    colores = c2.multiselect("Semáforo", [c for c in COLORES if c in set(df["color"])], placeholder="Todos",
                             format_func=str.capitalize)
    elegidos = c3.multiselect("Producto", productos, placeholder="Todos", format_func=_nombre_corto)
    if segmentos:
        df = df[df["segmento"].isin(segmentos)]
    if colores:
        df = df[df["color"].isin(colores)]
    if elegidos:
        df = df[df["productos"].apply(lambda lista: any(p in lista for p in elegidos))]
    return df.reset_index(drop=True)


def render(artefactos: Artefactos) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    encabezado("Tabla del ICE", "Consulta y comparación del comportamiento energético de los hogares.")
    alza_pct = st.session_state["alza_pct"]
    alza_base_pct = 100 * artefactos.manifest.parametros.escenarios.alza_base
    # Qué mueve esta tabla: el alza de la sesión, no la escala ni el escenario (§8.4).
    st.markdown(
        "<span class='ice-badge' title='Cada fila es un hogar de la muestra; sus datos no se escalan'>"
        "Datos por hogar · no cambia con la escala</span> "
        f"<span class='ice-badge' title='Ajusta el alza en «1 Impacto El Niño»'>"
        f"Semáforo y ΔF con alza del {numero(alza_pct, 1)} %</span>",
        unsafe_allow_html=True,
    )
    if alza_pct != alza_base_pct:
        st.info(f"Semáforo recalculado para un alza de {numero(alza_pct, 1)} %", icon=":material/info:")

    df = _filtros(_tabla(artefactos, alza_pct / 100.0))
    # Solo para mostrar: código del producto en lenguaje claro (el filtro ya se aplicó con el valor original).
    df["productos"] = df["productos"].apply(lambda lista: [nombre_producto(p) for p in lista])
    # Ancho de «Productos» según las etiquetas: la fila con más texto (≈ 5,8 px por carácter, medido en pantalla,
    # más 40 px de relleno y separación por etiqueta). Dinámico con los datos; la tabla sigue con scroll.
    ancho_productos = max([200] + [int(sum(5.8 * len(p) + 40 for p in lista)) + 16 for lista in df["productos"]])
    # Mismo texto de antes: el contador en texto secundario y la indicación en un cuadro informativo.
    st.markdown(f"<div class='ice-contador'>{len(df)} de {len(artefactos.ice_tabla)} hogares</div>"
                f"<div class='ice-neutro ice-nota ice-nota-tabla'>{svg('info', '#4B5563', 16)}"
                "<span>Selecciona una fila para abrir su ficha.</span></div>", unsafe_allow_html=True)
    num = st.column_config.NumberColumn
    # ICE en negrita para que sea lo que más destaque de la fila.
    tabla = df.style.set_properties(subset=["ice"], **{"font-weight": "bold"})
    evento = st.dataframe(
        tabla,
        hide_index=True,
        width="stretch",
        key="tabla_ice_seleccion",
        on_select="rerun",
        selection_mode="single-row",
        column_order=[c for c in df.columns if c != "color"],
        column_config={
            "id": "Hogar",
            "segmento": "Segmento",
            "ice": st.column_config.ProgressColumn("ICE", min_value=0, max_value=100, format="%.1f"),
            "cb": num("CB", format="%.1f"), "pf": num("PF", format="%.1f"),
            "mm": num("MM", format="%.1f"), "sp": num("SP", format="%.1f"),
            "semaforo": st.column_config.ImageColumn(
                "Semáforo", width="medium", help="Peor entre el riesgo de meta y el de pago (cambia con el alza)"),
            "r": num("R", format="%.2f", help="Relación proyección / meta CREG"),
            "p_mora": num("P(mora)", format="%.2f", help="Probabilidad de mora"),
            "delta_f": num("ΔF %", format="%.1f %%", help="Aumento de la factura = recargo CREG + alza tarifaria"),
            "permanente": num("Permanente %", format="%.1f"),
            "alta_potencia": num("Alta potencia %", format="%.1f"),
            "motores": num("Motores %", format="%.1f"), "resto": num("Resto %", format="%.1f"),
            "kw_flex": num("kW flexibles", format="%.3f"),
            "productos": st.column_config.ListColumn("Productos", width=ancho_productos),
        },
    )
    filas = evento.selection.rows if evento else []
    pagina = st.session_state.get("pagina_ficha")
    if filas and pagina is not None:
        hogar = df.iloc[filas[0]]["id"]
        st.session_state["hogar"] = hogar
        st.query_params["hogar"] = hogar
        st.switch_page(pagina)

    st.download_button(
        "Descargar CSV",
        data=(carga.carpeta(artefactos) / "ice_tabla.csv").read_bytes(),
        file_name="ice_tabla.csv",
        mime="text/csv",
        icon=":material/download:",
        help="Entregable oficial: ice_tabla.csv tal cual, en el escenario base.",
    )
