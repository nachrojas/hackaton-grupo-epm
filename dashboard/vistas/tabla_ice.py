"""Vista 2 · Tabla del ICE (docs/03 §8.4).

Desvío consciente de §8.4 (decisión de Henry, responsable visual): en lugar de los emojis
🟢🟡🔴, el semáforo es un círculo plano «●» con los colores de la paleta (§8.7), igual que en
la Ficha por cliente, y el motivo va en la columna contigua.
"""
import pandas as pd
import streamlit as st

from contract.schemas import Artefactos
from dashboard import carga
from dashboard.estilo import SEMAFORO

# Decimales por columna (mismos en la tabla y en el formato de Styler).
DECIMALES = {"ice": 1, "cb": 1, "pf": 1, "mm": 1, "sp": 1, "r": 2, "p_mora": 2, "delta_f": 2,
             "permanente": 1, "alta_potencia": 1, "motores": 1, "resto": 1, "kw_flex": 3}


def _tabla(artefactos: Artefactos) -> pd.DataFrame:
    motivo = {h.id_service: h.semaforo.motivo for h in artefactos.hogares.hogares}
    filas = []
    for f in artefactos.ice_tabla:
        filas.append({
            "id": f.id_service,
            "segmento": f"{f.segmento_id} · {f.segmento_nombre}",
            "ice": f.ice, "cb": f.cb, "pf": f.pf, "mm": f.mm, "sp": f.sp,
            "semaforo": "●",
            "motivo": motivo[f.id_service],
            "color": f.semaforo,
            "r": f.r_proyectado, "p_mora": f.p_mora, "delta_f": f.delta_f_base,
            "permanente": f.uso_permanente_pct, "alta_potencia": f.uso_alta_potencia_pct,
            "motores": f.uso_motores_pct, "resto": f.uso_resto_pct,
            "kw_flex": f.kw_flex_ventana,
            "productos": [p for p in (f.producto_1, f.producto_2, f.producto_3) if p],
        })
    return pd.DataFrame(filas).sort_values("ice", ascending=False, kind="stable")


def _estilo(df: pd.DataFrame):
    """Círculo del semáforo en el color de la paleta."""
    def color_fila(fila: pd.Series) -> list[str]:
        estilo = f"color: {SEMAFORO[fila['color']]}"
        return [estilo if c == "semaforo" else "" for c in fila.index]

    formatos = {c: f"{{:.{d}f}}" for c, d in DECIMALES.items()}
    return df.style.apply(color_fila, axis=1).format(formatos, na_rep="")


def render(artefactos: Artefactos) -> None:
    st.header("Tabla del ICE")
    df = _tabla(artefactos)
    num = st.column_config.NumberColumn
    st.dataframe(
        _estilo(df),
        hide_index=True,
        width="stretch",
        column_order=[c for c in df.columns if c != "color"],
        column_config={
            "id": "Hogar",
            "segmento": "Segmento",
            "ice": st.column_config.ProgressColumn("ICE", min_value=0, max_value=100, format="%.1f"),
            "cb": num("CB"), "pf": num("PF"), "mm": num("MM"), "sp": num("SP"),
            "semaforo": st.column_config.TextColumn("Semáforo", width="small"),
            "motivo": "Motivo",
            "r": num("R"), "p_mora": num("P(mora)"), "delta_f": num("ΔF"),
            "permanente": num("Permanente %"), "alta_potencia": num("Alta potencia %"),
            "motores": num("Motores %"), "resto": num("Resto %"),
            "kw_flex": num("kW flexibles"),
            "productos": st.column_config.ListColumn("Productos"),
        },
    )
    st.download_button(
        "Descargar ice_tabla.csv (escenario base)",
        data=(carga.carpeta(artefactos) / "ice_tabla.csv").read_bytes(),
        file_name="ice_tabla.csv",
        mime="text/csv",
    )
