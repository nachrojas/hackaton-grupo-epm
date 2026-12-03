"""Paleta y plantilla Plotly única del dashboard (docs/03 §8.7)."""
import plotly.graph_objects as go
import plotly.io as pio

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
    layout=go.Layout(colorway=[PRIMARIO, *CAPAS.values(), INYECCION, REFERENCIA], separators=",.")
)
pio.templates.default = "plotly_white+ice_meta"
