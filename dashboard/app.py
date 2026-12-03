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
    "por_100k": "Por 100.000 hogares",
    "universo_epm": "Universo EPM",
}
# «Indicador principal» bajo por_100k (§8.2), con el parámetro oficial `captions` del radio.
CAPTIONS_ESCALA = ["", "Indicador principal", ""]
ESCENARIOS = {"bajo": "Bajo", "base": "Base", "alto": "Alto"}
# Insignia del modo de datos (fondo, texto): MOCK amarilla suave, REAL verde discreta.
INSIGNIA = {"mock": ("#FEF3C7", "#B45309"), "real": ("#DCEFE0", "#2E7D32"), "parcial": ("#E0ECF8", "#1D4E89")}
# Supuestos del panel (título, texto). Mismo contenido de antes; solo se separa el título del texto (punto 04).
NOTAS = [
    ("Anclas del ICE", "Calculadas sobre los 22 hogares; en producción se sustituyen por constantes "
     "poblacionales fijas de EPM."),
    ("Universo EPM", "Total de clientes en Antioquia (~2,62–2,90 M); se reemplaza por la cifra residencial "
     "si el foro la confirma."),
]
ESTADO_ENTRE_PAGINAS = ("alza_pct", "hogar", "vpp_participacion", "vpp_respuesta")
# Orden de §8.2 (sin numeración visible). Íconos Material Symbols: st.page_link no acepta SVG.
VISTAS = [
    (impacto, "Impacto El Niño", "impacto", ":material/eco:"),
    (tabla_ice, "Tabla del ICE", "tabla", ":material/table_chart:"),
    (ficha, "Ficha por cliente", "ficha", ":material/home:"),
    (segmentos_rigor, "Segmentos y rigor", "segmentos", ":material/bar_chart:"),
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


def _aviso(advertencia: str) -> str:
    """Advertencia compacta del panel de supuestos. Si el texto trae «TÍTULO — detalle» (p. ej. la del mock:
    «DATOS SINTÉTICOS — generados por…»), el título va arriba en semibold y el detalle debajo; si no, va entera."""
    titulo, _, detalle = advertencia.partition(" — ")
    if not detalle:
        titulo, detalle = "", advertencia
    icono = estilo.svg("alerta", "#A16207", 16)
    cabecera = f"<div class='ice-sup-aviso-t'>{icono}{titulo.strip().capitalize()}</div>" if titulo else ""
    cuerpo = detalle.strip()
    cuerpo = cuerpo[:1].upper() + cuerpo[1:]
    if not titulo:  # sin título: el ícono acompaña al texto completo
        return (f"<div class='ice-sup-aviso' style='display:flex;gap:.4rem;align-items:flex-start'>{icono}"
                f"<div>{cuerpo}</div></div>")
    return f"<div class='ice-sup-aviso'>{cabecera}<div>{cuerpo}</div></div>"


def _barra_lateral(art, paginas, actual) -> None:
    """Barra lateral (§8.2): marca, navegación, modo, escala, escenario, supuestos, fecha y versión."""
    m = art.manifest
    sb = st.sidebar
    sb.markdown(estilo.CSS_SIDEBAR, unsafe_allow_html=True)
    # Marca tipográfica (sin logotipos, §8.7).
    sb.markdown("<div class='ice-sb-marca'>ICE Meta</div>"
                "<div class='ice-sb-sub'>Índice de Comportamiento Energético</div><div class='ice-sb-linea'></div>",
                unsafe_allow_html=True)

    # Navegación con enlaces oficiales: mismas rutas, ?hogar= y estado de sesión.
    sb.markdown("<div class='ice-sb-titulo ice-sb-titulo-nav'>Navegación</div>", unsafe_allow_html=True)
    for pagina, (_, titulo, ruta, icono) in zip(paginas, VISTAS):
        activa = pagina.url_path == actual.url_path
        with sb.container(key=f"nav_activo_{ruta}" if activa else f"nav_{ruta}"):
            st.page_link(pagina, label=titulo, icon=icono, width="stretch")

    sb.markdown("<hr class='ice-sb-sep'><div class='ice-sb-titulo ice-sb-titulo-config'>Configuración del análisis</div>",
                unsafe_allow_html=True)
    fondo, texto = INSIGNIA[m.modo]
    sb.markdown(f"<div class='ice-sb-modo'><span>Modo de datos</span><span class='ice-sb-insignia' "
                f"style='background:{fondo};color:{texto}'>{m.modo.upper()}</span></div>", unsafe_allow_html=True)
    sb.radio("Escala", list(ESCALAS), format_func=ESCALAS.get, captions=CAPTIONS_ESCALA, key="escala")
    # required=True: el escenario nunca queda vacío (misma clave, valores y selección inicial).
    sb.segmented_control("Escenario", list(ESCENARIOS), format_func=ESCENARIOS.get, key="escenario",
                         required=True, width="stretch")

    with sb.expander("Supuestos y parámetros", key="sb_supuestos"):
        st.markdown("<hr class='ice-sup-sep'>".join(
            f"<div class='ice-sup-t'>{titulo}</div><div class='ice-sup-x'>{texto}</div>" for titulo, texto in NOTAS),
            unsafe_allow_html=True)
        for advertencia in m.advertencias:  # vienen del manifest: solo aparecen si el modo las trae
            st.markdown(_aviso(advertencia), unsafe_allow_html=True)
        # Desplegable anidado (cerrado al inicio): al abrirlo se ve el JSON completo.
        with st.expander("Parámetros técnicos (JSON)", icon=":material/code:", key="sb_json"):
            st.json(m.parametros.model_dump(mode="json"), expanded=True)

    # Información inferior: valores dinámicos originales (misma zona horaria del manifest).
    sb.markdown(f"<hr class='ice-sb-sep ice-sb-sep-pie'><div class='ice-sb-pie'>Generado: {m.generado_en:%d/%m/%Y · %H:%M}<br>"
                f"Versión: {m.git_sha or 's/d'}</div>", unsafe_allow_html=True)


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
    paginas = [st.Page(_pagina(vista, titulo, art), title=titulo, url_path=ruta, icon=icono)
               for vista, titulo, ruta, icono in VISTAS]
    # La tabla abre la Ficha al seleccionar una fila (§8.4 c): necesita la referencia a esa página.
    st.session_state["pagina_ficha"] = next(p for p, (_, _, ruta, _) in zip(paginas, VISTAS) if ruta == "ficha")
    # Navegación nativa oculta: la barra lateral la dibuja con st.page_link debajo de la marca.
    actual = st.navigation(paginas, position="hidden")
    _barra_lateral(art, paginas, actual)
    actual.run()


main()
