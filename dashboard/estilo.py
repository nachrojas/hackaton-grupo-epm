"""Paleta, plantilla Plotly única y piezas de diseño compartidas del dashboard (docs/03 §8.7).

Íconos: trazos de Lucide (https://lucide.dev, licencia ISC) incrustados como SVG.
"""
import base64

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

PRIMARIO = "#0F766E"

CAPAS = {
    "permanente": "#4C78A8",
    "alta_potencia": "#E45756",
    "motores": "#F58518",
    "resto": "#72B7B2",
}
INYECCION = "#54A24B"
# Amarillo #EAB308 en vez del #F9A825 de §8.7 (decisión de Henry, responsable visual: menos naranja).
SEMAFORO = {"verde": "#2E7D32", "amarillo": "#EAB308", "rojo": "#C62828"}
REFERENCIA = "#6B7280"

# Superficies (punto 02 de la guía visual local): fondo general gris azulado, tarjetas blancas.
FONDO_APP = "#F4F6F8"
SUPERFICIE = "#FFFFFF"
BORDE_NEUTRO = "#DCE3E7"
FONDO_NEUTRO = "#F1F5F9"  # cuadros explicativos y justificaciones
SOMBRA = "0 1px 3px rgba(23, 43, 58, 0.06)"

# Estilos globales de la app (se inyectan una vez desde app.py). El fondo gris se pinta en el área de la
# app y no en el tema: el tema conserva el blanco para que tablas (canvas), controles y gráficos sean blancos.
# Las tarjetas de Streamlit son contenedores con borde y clave «tarjeta_…» (ver tarjeta()).
CSS_APP = f"""
<style>
[data-testid="stAppViewContainer"], [data-testid="stHeader"] {{background: {FONDO_APP};}}
[class*="st-key-tarjeta_"] {{background: {SUPERFICIE}; border-color: {BORDE_NEUTRO} !important;
  border-radius: .5rem; box-shadow: {SOMBRA};}}
</style>
"""

def numero(x: float, decimales: int | None = None) -> str:
    """Número en formato es-CO (punto de miles, coma decimal).

    Sin `decimales`: 0 si |x| ≥ 100, 2 si |x| ≥ 1 y 4 cifras significativas si es menor.
    """
    significativas = False
    if decimales is None:
        ax = abs(x)
        significativas = 0 < ax < 1
        decimales = 0 if ax >= 100 else 2 if ax >= 1 else (0 if ax == 0 else max(0, 3 - int(f"{ax:e}".split("e")[1])))
    texto = f"{x:,.{decimales}f}"
    if significativas:
        texto = texto.rstrip("0").rstrip(".")
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def cop(x: float) -> str:
    return f"${numero(x, 0)}"


# Una sola plantilla Plotly para todo (§8.7): base plotly_white con la paleta del proyecto.
pio.templates["ice_meta"] = go.layout.Template(
    # separators: coma decimal y punto de miles (es-CO), igual que estilo.numero().
    # Fondo blanco explícito: los gráficos van sobre superficies blancas (punto 02).
    layout=go.Layout(colorway=[PRIMARIO, *CAPAS.values(), INYECCION, REFERENCIA], separators=",.",
                     paper_bgcolor=SUPERFICIE, plot_bgcolor=SUPERFICIE)
)
pio.templates.default = "plotly_white+ice_meta"


# --- Piezas de diseño compartidas por las vistas (tarjetas, secciones, íconos) ---------------------
FONDO_ICONO = "#E6F2F1"  # tono claro del color primario

ICONOS = {
    "resumen": "<rect x='3' y='3' width='7' height='9' rx='1'/><rect x='14' y='3' width='7' height='5' rx='1'/>"
               "<rect x='14' y='12' width='7' height='9' rx='1'/><rect x='3' y='16' width='7' height='5' rx='1'/>",
    "perfil": "<path d='M3 3v18h18'/><path d='m19 9-5 5-4-4-3 3'/>",
    "meta": "<circle cx='12' cy='12' r='10'/><circle cx='12' cy='12' r='6'/><circle cx='12' cy='12' r='2'/>",
    "plan": "<path d='M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 "
            "1.5 1.5 2.5'/><path d='M9 18h6'/><path d='M10 22h4'/>",
    "rayo": "<polygon points='13 2 3 14 12 14 11 22 21 10 12 10 13 2'/>",
    "escudo": "<path d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10'/><path d='m9 12 2 2 4-4'/>",
    "billetera": "<path d='M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 "
                 "1-1v-2a1 1 0 0 0-1-1'/><path d='M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4'/>",
    "datos": "<ellipse cx='12' cy='5' rx='9' ry='3'/><path d='M3 5v14a9 3 0 0 0 18 0V5'/>"
             "<path d='M3 12a9 3 0 0 0 18 0'/>",
    "alerta": "<path d='m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3'/>"
              "<path d='M12 9v4'/><path d='M12 17h.01'/>",
    "ok": "<circle cx='12' cy='12' r='10'/><path d='m9 12 2 2 4-4'/>",
    "nevera": "<path d='M5 6a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6Z'/>"
              "<path d='M5 10h14'/><path d='M15 7v6'/>",
    "diagnostico": "<rect width='8' height='4' x='8' y='2' rx='1'/><path d='M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 "
                   "2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2'/><path d='m9 14 2 2 4-4'/>",
    "llave": "<path d='M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 "
             "6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z'/>",
    "sol": "<circle cx='12' cy='12' r='4'/><path d='M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 "
           "1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41'/>",
    "bateria": "<rect x='2' y='7' width='16' height='10' rx='2'/><path d='M22 11v2'/><path d='m10 9-2 3h4l-2 3'/>",
    "hoja": "<path d='M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z'/>"
            "<path d='M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12'/>",
    "info": "<circle cx='12' cy='12' r='10'/><path d='M12 16v-4'/><path d='M12 8h.01'/>",
    "personas": "<path d='M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/>"
                "<path d='M22 21v-2a4 4 0 0 0-3-3.87'/><path d='M16 3.13a4 4 0 0 1 0 7.75'/>",
    "barras": "<path d='M3 3v18h18'/><path d='M18 17V9'/><path d='M13 17V5'/><path d='M8 17v-3'/>",
    "baja": "<polyline points='22 17 13.5 8.5 8.5 13.5 2 7'/><polyline points='16 17 22 17 22 11'/>",
}

CSS = """
<style>
.ice-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1rem;align-items:stretch;margin-bottom:.5rem}
.ice-grid4{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem;align-items:stretch;margin-bottom:.5rem}
.ice-card{background:#FFFFFF;border:1px solid #DCE3E7;box-shadow:0 1px 3px rgba(23,43,58,.06);border-radius:.6rem;
  padding:1.1rem 1.25rem;height:100%;box-sizing:border-box}
.ice-sep{border:0;border-top:1px solid #DCE3E7;margin:.9rem 0}
.ice-lbl{font-size:.85rem;color:#6B7280}
.ice-val{font-size:1.55rem;font-weight:600;line-height:1.25;color:#1F2937}
.ice-uni{font-size:.8rem;color:#6B7280}
.ice-rng{font-size:.75rem;color:#9CA3AF}
.ice-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:.75rem}
.ice-bar{height:8px;border-radius:4px;background:#E5E7EB;overflow:hidden;margin:.4rem 0}
.ice-bar>div{height:100%;border-radius:4px}
.ice-badge{display:inline-block;padding:.12rem .6rem;border-radius:999px;background:#E6F2F1;color:#0F766E;
  font-size:.75rem;font-weight:600;vertical-align:middle}
.ice-estado{display:flex;gap:.55rem;align-items:flex-start;font-weight:600}
.ice-ico{width:44px;height:44px;border-radius:10px;display:flex;align-items:center;justify-content:center;flex:none}
.ice-sec{display:flex;gap:.75rem;align-items:center;margin:1.3rem 0 .55rem}
.ice-comp{padding:.75rem 1rem}
.ice-comp .ice-sep{margin:.5rem 0}
.ice-comp .ice-val{font-size:1.3rem;line-height:1.2}
.ice-comp .ice-lbl{font-size:.8rem}
.ice-comp .ice-ico{width:36px;height:36px}
.ice-comp .ice-h{margin:.1rem 0 .2rem}
.ice-neutro{background:#F1F5F9;border-radius:.5rem;padding:.55rem .75rem}
.ice-sec-t{font-size:1.25rem;font-weight:600;color:#1F2937;line-height:1.2}
.ice-sec-s{font-size:.85rem;color:#6B7280}
.ice-cmp{display:grid;grid-template-columns:7.5rem 1fr 4rem;gap:.6rem;align-items:center;font-size:.85rem;margin:.3rem 0}
.ice-h{font-weight:600;margin:.2rem 0 .35rem}
</style>
"""


def svg(nombre: str, color: str = PRIMARIO, tam: int = 22) -> str:
    dibujo = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{tam}' height='{tam}' viewBox='0 0 24 24' fill='none' "
              f"stroke='{color}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{ICONOS[nombre]}</svg>")
    src = "data:image/svg+xml;base64," + base64.b64encode(dibujo.encode("utf-8")).decode("ascii")
    return f"<img src='{src}' width='{tam}' height='{tam}' style='vertical-align:middle'/>"


# Barra lateral (punto 03 de la guía visual local). Los selectores usan claves propias (st-key-…) o los
# data-testid oficiales de Streamlit; el fondo #F8FAFB va en .streamlit/config.toml ([theme.sidebar]).
TEXTO = "#172B3A"
TEXTO_SECUNDARIO = "#64748B"
PRIMARIO_SUAVE = "#E3F0EE"
CSS_SIDEBAR = f"""
<style>
[data-testid="stSidebar"] {{border-right: 1px solid {BORDE_NEUTRO}; box-shadow: none;}}
/* Espaciado (ajuste del punto 03): sin separación automática entre bloques de la barra lateral; cada bloque
   fija su propio margen. El interior de «Supuestos y parámetros» (punto 04) conserva el de Streamlit (1 rem).
   Encabezado de 3,75 rem + 1 rem de margen → 2,5 rem sin margen (el botón de plegar cabe entero). */
[data-testid="stSidebarHeader"] {{height: 2.5rem; margin-bottom: 0; padding-bottom: 0;}}
[data-testid="stSidebarUserContent"] {{padding-top: 0; padding-bottom: 1.5rem;}}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {{gap: 0;}}
[data-testid="stSidebarUserContent"] [data-testid="stExpanderDetails"] [data-testid="stVerticalBlock"] {{gap: 1rem;}}
/* El bloque que solo trae estos estilos no ocupa espacio (la etiqueta <style> sigue aplicando). */
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(style) {{display: none;}}
.ice-sb-marca {{font-size: 26px; font-weight: 700; color: {PRIMARIO}; line-height: 1.1;}}
.ice-sb-sub {{font-size: 13px; color: {TEXTO_SECUNDARIO}; margin-top: .15rem;}}
.ice-sb-linea {{width: 45px; height: 3px; background: {PRIMARIO}; border-radius: 2px; margin: .45rem 0 0;}}
.ice-sb-titulo {{font-size: .72rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
  color: {TEXTO_SECUNDARIO}; margin: 0;}}
/* Márgenes con el prefijo de la barra lateral: el markdown de Streamlit da a <hr> y a sus bloques márgenes propios. */
[data-testid="stSidebarUserContent"] .ice-sb-titulo-nav {{margin: 0; padding: 16px 0 8px;}} /* 16 px; + 3 px = 11 px */
[data-testid="stSidebarUserContent"] .ice-sb-titulo-config {{margin: 0; padding: 0 0 12px;}} /* 12 px a «Modo de datos» */
[data-testid="stSidebarUserContent"] hr.ice-sb-sep {{border: 0; border-top: 1px solid {BORDE_NEUTRO}; height: 0;
  margin: 18px 0; padding: 0;}}                                                    /* divisor central */
[data-testid="stSidebarUserContent"] hr.ice-sb-sep-pie {{margin: 14px 0 10px;}}    /* divisor inferior */
.ice-sb-modo {{display: flex; justify-content: space-between; align-items: center; font-size: .9rem; color: {TEXTO};
  margin-bottom: 16px;}}                          /* 16 px hasta «Escala» */
.ice-sb-insignia {{padding: .1rem .55rem; border-radius: 999px; font-size: .72rem; font-weight: 700;}}
.ice-sb-pie {{font-size: 12px; color: {TEXTO_SECUNDARIO}; line-height: 1.5;}}
/* Selectores: la misma separación de 1 rem que tenían con el espaciado de Streamlit. */
.st-key-escenario, .st-key-sb_supuestos {{margin-top: 1rem;}}
/* Navegación: enlaces oficiales (st.page_link) dentro de contenedores con clave nav_…; 3 px entre opciones. */
[class*="st-key-nav_"] {{margin-top: 3px;}}
/* Streamlit sube cada st.page_link con un margen negativo; sin la separación automática, la primera opción se
   montaba sobre «NAVEGACIÓN». Se anula solo dentro de la navegación. */
[class*="st-key-nav_"] [data-testid="stElementContainer"] {{margin-top: 0 !important; margin-bottom: 0 !important;}}
[class*="st-key-nav_"] [data-testid="stPageLink-NavLink"] {{border-radius: .45rem; border-left: 3px solid transparent;
  padding: .2rem .6rem; background: transparent;}}
[class*="st-key-nav_"] [data-testid="stPageLink-NavLink"] p {{color: {TEXTO};}}
[class*="st-key-nav_"] [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] {{color: {TEXTO_SECUNDARIO};}}
[class*="st-key-nav_"] [data-testid="stPageLink-NavLink"]:hover {{background: #EEF4F3;}}
[class*="st-key-nav_activo_"] [data-testid="stPageLink-NavLink"] {{background: {PRIMARIO_SUAVE};
  border-left-color: {PRIMARIO};}}
[class*="st-key-nav_activo_"] [data-testid="stPageLink-NavLink"] p,
[class*="st-key-nav_activo_"] [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] {{color: {PRIMARIO};
  font-weight: 600;}}
/* Escenario: control segmentado (misma clave «escenario»). */
.st-key-escenario button {{background: {SUPERFICIE}; border-color: {BORDE_NEUTRO}; color: {TEXTO};}}
.st-key-escenario button[data-testid="stBaseButton-segmented_controlActive"] {{background: {PRIMARIO_SUAVE};
  color: {PRIMARIO}; border-color: {PRIMARIO};}}
/* Supuestos y parámetros (punto 04). Todo acotado a la clave sb_supuestos: no afecta a otros desplegables. */
.st-key-sb_supuestos details {{border-color: {BORDE_NEUTRO}; background: {SUPERFICIE}; border-radius: .5rem;
  box-shadow: none;}}
[data-testid="stSidebarUserContent"] .st-key-sb_supuestos > details > [data-testid="stExpanderDetails"] {{
  padding: .25rem 15px 15px;}}
[data-testid="stSidebarUserContent"] .st-key-sb_supuestos [data-testid="stExpanderDetails"]
  [data-testid="stVerticalBlock"] {{gap: 12px;}}
.ice-sup-t {{font-size: 14px; font-weight: 600; color: {PRIMARIO}; margin-bottom: .3rem;}}
.ice-sup-x {{font-size: 13.5px; color: #475569; line-height: 1.55;}}
.st-key-sb_supuestos hr.ice-sup-sep {{border: 0; border-top: 1px solid {BORDE_NEUTRO}; height: 0; margin: 14px 0;
  padding: 0;}}
/* Advertencia compacta (mismo ícono Lucide «alerta» del dashboard). */
.ice-sup-aviso {{margin-top: 16px; background: #FFF8E6; border: 1px solid #F2E1AD; border-radius: .5rem; padding: 11px 12px;
  color: #92400E; font-size: 13px; line-height: 1.5;}}
.ice-sup-aviso-t {{display: flex; align-items: center; gap: .4rem; font-weight: 600; font-size: 14px;
  margin-bottom: .2rem;}}
.ice-sup-aviso img {{flex-shrink: 0;}}
/* Parámetros técnicos (JSON): desplegable anidado con encabezado neutro. */
.st-key-sb_supuestos .st-key-sb_json details {{background: {FONDO_NEUTRO}; border-color: {BORDE_NEUTRO};}}
.st-key-sb_supuestos .st-key-sb_json summary p {{font-size: 13px; font-weight: 600; color: {TEXTO};}}
.st-key-sb_supuestos .st-key-sb_json summary [data-testid="stIconMaterial"] {{color: {TEXTO_SECUNDARIO};}}
.st-key-sb_supuestos .st-key-sb_json [data-testid="stExpanderDetails"] {{background: {SUPERFICIE};
  overflow-x: auto;}}
</style>
"""


def tarjeta(clave: str, contenedor=None):
    """Contenedor con borde de Streamlit con estilo de tarjeta (blanco, borde y sombra sutil de CSS_APP)."""
    return (contenedor or st).container(border=True, key=f"tarjeta_{clave}")


def caja_icono(nombre: str) -> str:
    return f"<div class='ice-ico' style='background:{FONDO_ICONO}'>{svg(nombre)}</div>"


def seccion(n: int, titulo: str, subtitulo: str, icono: str) -> None:
    st.markdown(
        f"<div class='ice-sec'>{caja_icono(icono)}<div><div class='ice-sec-t'>{n:02d} · {titulo}</div>"
        f"<div class='ice-sec-s'>{subtitulo}</div></div></div>",
        unsafe_allow_html=True,
    )


def kpi(etiqueta: str, valor: str, unidad: str = "", rango: str = "", color: str = "#1F2937") -> str:
    """Valor real con su unidad y, justo debajo, el rango bajo–alto (para que se asocien)."""
    uni = f"<div class='ice-uni'>{unidad}</div>" if unidad else ""
    rng = f"<div class='ice-rng'>{rango}</div>" if rango else ""
    return (f"<div><div class='ice-lbl'>{etiqueta}</div><div class='ice-val' style='color:{color}'>{valor}</div>"
            f"{uni}{rng}</div>")


def barra(pct: float, color: str) -> str:
    return f"<div class='ice-bar'><div style='width:{max(0.0, min(pct, 100.0)):.1f}%;background:{color}'></div></div>"


def estado(icono: str, color: str, texto: str, detalle: str = "") -> str:
    det = f"<div style='font-weight:400;font-size:.85rem;color:#6B7280'>{detalle}</div>" if detalle else ""
    return (f"<div class='ice-estado' style='color:{color}'>{svg(icono, color, 20)}"
            f"<div>{texto}{det}</div></div>")
