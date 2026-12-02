"""Vista 2 · Tabla del ICE (docs/03 §8.4)."""
import pandas as pd
import streamlit as st

from contract.schemas import Artefactos
from dashboard import carga

EMOJI = {"verde": "🟢", "amarillo": "🟡", "rojo": "🔴"}


def _tabla(artefactos: Artefactos) -> pd.DataFrame:
    motivo = {h.id_service: h.semaforo.motivo for h in artefactos.hogares.hogares}
    filas = []
    for f in artefactos.ice_tabla:
        filas.append({
            "id": f.id_service,
            "segmento": f"{f.segmento_id} · {f.segmento_nombre}",
            "ice": f.ice, "cb": f.cb, "pf": f.pf, "mm": f.mm, "sp": f.sp,
            "semaforo": f"{EMOJI[f.semaforo]} {motivo[f.id_service]}",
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
    st.dataframe(
        _tabla(artefactos),
        hide_index=True,
        width="stretch",
        column_config={
            "id": "Hogar",
            "segmento": "Segmento",
            "ice": st.column_config.ProgressColumn("ICE", min_value=0, max_value=100, format="%.1f"),
            "cb": num("CB", format="%.1f"), "pf": num("PF", format="%.1f"),
            "mm": num("MM", format="%.1f"), "sp": num("SP", format="%.1f"),
            "semaforo": "Semáforo",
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
        "Descargar ice_tabla.csv (escenario base)",
        data=(carga.carpeta(artefactos) / "ice_tabla.csv").read_bytes(),
        file_name="ice_tabla.csv",
        mime="text/csv",
    )
