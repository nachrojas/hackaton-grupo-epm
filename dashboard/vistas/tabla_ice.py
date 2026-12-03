"""Vista 2 · Tabla del ICE (docs/03 §8.4).

Desvío consciente de §8.4 (decisión de Henry, responsable visual): en lugar de los emojis
🟢🟡🔴, el semáforo es un círculo plano con los colores de la paleta (§8.7), igual que en la
Ficha por cliente, seguido del color y el motivo en texto oscuro. Como una celda de texto de
st.dataframe solo admite un color, la celda se dibuja como una pequeña imagen SVG.
"""
import base64

import pandas as pd
import streamlit as st

from contract.schemas import Artefactos
from dashboard import carga
from dashboard.estilo import SEMAFORO


def _celda_semaforo(color: str, motivo: str) -> str:
    """Imagen SVG (data URI) con el círculo de la paleta y el texto «Color · motivo»."""
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='170' height='28'>"
        f"<circle cx='11' cy='14' r='6.5' fill='{SEMAFORO[color]}'/>"
        "<text x='25' y='19' font-family='Source Sans Pro, Segoe UI, sans-serif' font-size='14' fill='#31333F'>"
        f"{color.capitalize()} · {motivo}</text></svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _tabla(artefactos: Artefactos) -> pd.DataFrame:
    motivo = {h.id_service: h.semaforo.motivo for h in artefactos.hogares.hogares}
    filas = []
    for f in artefactos.ice_tabla:
        filas.append({
            "id": f.id_service,
            "segmento": f"{f.segmento_id} · {f.segmento_nombre}",
            "ice": f.ice, "cb": f.cb, "pf": f.pf, "mm": f.mm, "sp": f.sp,
            "semaforo": _celda_semaforo(f.semaforo, motivo[f.id_service]),
            "r": f.r_proyectado, "p_mora": f.p_mora, "delta_f": f.delta_f_base,
            "permanente": f.uso_permanente_pct, "alta_potencia": f.uso_alta_potencia_pct,
            "motores": f.uso_motores_pct, "resto": f.uso_resto_pct,
            "kw_flex": f.kw_flex_ventana,
            "productos": [p for p in (f.producto_1, f.producto_2, f.producto_3) if p],
        })
    return pd.DataFrame(filas).sort_values("ice", ascending=False, kind="stable")


def render(artefactos: Artefactos) -> None:
    st.header("Tabla del ICE")
    num = st.column_config.NumberColumn
    # ICE en negrita para que sea lo que más destaque de la fila.
    tabla = _tabla(artefactos).style.set_properties(subset=["ice"], **{"font-weight": "bold"})
    st.dataframe(
        tabla,
        hide_index=True,
        width="stretch",
        column_config={
            "id": "Hogar",
            "segmento": "Segmento",
            "ice": st.column_config.ProgressColumn("ICE", min_value=0, max_value=100, format="%.1f"),
            "cb": num("CB", format="%.1f"), "pf": num("PF", format="%.1f"),
            "mm": num("MM", format="%.1f"), "sp": num("SP", format="%.1f"),
            "semaforo": st.column_config.ImageColumn("Semáforo", width="medium"),
            "r": num("R", format="%.2f"), "p_mora": num("P(mora)", format="%.2f"),
            "delta_f": num("ΔF", format="%.2f"),
            "permanente": num("Permanente %", format="%.1f"),
            "alta_potencia": num("Alta potencia %", format="%.1f"),
            "motores": num("Motores %", format="%.1f"), "resto": num("Resto %", format="%.1f"),
            "kw_flex": num("kW flexibles", format="%.3f"),
            "productos": st.column_config.ListColumn("Productos"),
        },
    )
    st.download_button(
        "Descargar CSV",
        data=(carga.carpeta(artefactos) / "ice_tabla.csv").read_bytes(),
        file_name="ice_tabla.csv",
        mime="text/csv",
        icon=":material/download:",
    )
