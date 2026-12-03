"""Dashboard ICE Meta (docs/03 §8). Arranque: `streamlit run dashboard/app.py` desde la raíz.

Solo lee los artefactos de `artifacts/<modo>/` y usa `contract` (§2, regla de oro).
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import streamlit as st  # noqa: E402

from dashboard import carga, estilo  # noqa: E402, F401  (estilo registra la plantilla Plotly)
from dashboard.vistas import ficha, impacto, segmentos_rigor, tabla_ice  # noqa: E402

ESCALAS = {
    "muestra_22": "Muestra (22 hogares)",
    "por_100k": "Por 100.000 hogares · indicador principal",
    "universo_epm": "Universo EPM",
}
ESCENARIOS = {"bajo": "Bajo", "base": "Base", "alto": "Alto"}
INSIGNIA = {"real": ":green-background[Modo: REAL]", "parcial": ":blue-background[Modo: PARCIAL]",
            "mock": ":orange-background[Modo: MOCK]"}
NOTAS = [
    "**Anclas del ICE:** calculadas sobre los 22 hogares; en producción se sustituyen por constantes "
    "poblacionales fijas de EPM.",
    "**Universo EPM:** total de clientes en Antioquia (~2,62–2,90 M); se reemplaza por la cifra residencial "
    "si el foro la confirma.",
]
ESTADO_ENTRE_PAGINAS = ("alza_pct", "hogar", "vpp_participacion", "vpp_respuesta")
VISTAS = [
    (impacto, "1 Impacto El Niño", "impacto"),
    (tabla_ice, "2 Tabla del ICE", "tabla"),
    (ficha, "3 Ficha por cliente", "ficha"),
    (segmentos_rigor, "4 Segmentos y rigor", "segmentos"),
]


def _pagina(vista, titulo: str, artefactos):
    """Cada vista va envuelta: un error muestra `st.error` sin tumbar la app (§8.8)."""
    def mostrar():
        try:
            vista.render(artefactos)
        except Exception as e:  # noqa: BLE001
            st.error(f"No se pudo mostrar «{titulo}»: {e}")
    mostrar.__name__ = f"vista_{vista.__name__.rsplit('.', 1)[-1]}"
    return mostrar


def _barra_lateral(art) -> None:
    m = art.manifest
    st.sidebar.markdown(INSIGNIA[m.modo])
    st.sidebar.radio("Escala", list(ESCALAS), format_func=ESCALAS.get, key="escala")
    st.sidebar.radio("Escenario", list(ESCENARIOS), format_func=ESCENARIOS.get, key="escenario", horizontal=True)
    with st.sidebar.expander("Supuestos y parámetros"):
        for nota in NOTAS:
            st.markdown(nota)
        for advertencia in m.advertencias:
            st.warning(advertencia)
        st.json(m.parametros.model_dump(mode="json"), expanded=False)
    st.sidebar.caption(f"Generado: {m.generado_en:%Y-%m-%d %H:%M} · git {m.git_sha or 's/d'}")


def main() -> None:
    st.set_page_config(page_title="ICE Meta", layout="wide")
    st.markdown(estilo.CSS_APP, unsafe_allow_html=True)  # fondo general y tarjetas, para las 4 vistas
    try:
        config = carga.configuracion()
        art = carga.cargar(config["modo"])
    except carga.ErrorCarga as e:
        st.error(str(e))
        st.stop()

    # Streamlit borra el valor de un control al cambiar a una página donde no existe. Reasignarlo al inicio
    # de cada ejecución lo conserva entre páginas: el alza elegida en la Vista 1 llega a la tabla y a la ficha.
    for clave in ESTADO_ENTRE_PAGINAS:
        if clave in st.session_state:
            st.session_state[clave] = st.session_state[clave]
    carga.iniciar_estado(art, config["demo_hogar"])
    texto = carga.franja(art)
    if art.manifest.modo == "mock":
        st.warning(texto)
    elif texto:
        st.info(texto)
    _barra_lateral(art)

    paginas = [st.Page(_pagina(vista, titulo, art), title=titulo, url_path=ruta)
               for vista, titulo, ruta in VISTAS]
    # La tabla abre la Ficha al seleccionar una fila (§8.4 c): necesita la referencia a esa página.
    st.session_state["pagina_ficha"] = next(p for p, (_, _, ruta) in zip(paginas, VISTAS) if ruta == "ficha")
    st.navigation(paginas).run()


main()
