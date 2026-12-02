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
SEMAFORO = {"verde": "#2E7D32", "amarillo": "#F9A825", "rojo": "#C62828"}
REFERENCIA = "#6B7280"

# Una sola plantilla Plotly para todo (§8.7): base plotly_white con la paleta del proyecto.
pio.templates["ice_meta"] = go.layout.Template(
    layout=go.Layout(colorway=[PRIMARIO, *CAPAS.values(), INYECCION, REFERENCIA])
)
pio.templates.default = "plotly_white+ice_meta"
