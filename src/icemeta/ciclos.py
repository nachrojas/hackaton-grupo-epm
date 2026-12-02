"""Ciclos de facturación y conciliación AMI vs. factura (docs/03 §7.2).

`construir` arma los ciclos de cada hogar y elige el desfase global L*, porque
meta_creg (§7.6) filtra por la ventana con L* y solo recibe `Ciclos`.
`conciliar` resume la conciliación en L* (bloque `ciclos` de validacion.json).
Ambas son funciones puras y no usan `p`: el rango de L y la tolerancia son
fijos en §7.2.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from icemeta.config import ErrorPipeline
from icemeta.etl import Datos

RANGO_L = range(0, 26)  # L* ∈ {0…25} días
TOLERANCIA_PCT = 5.0  # |error| < 5 %
ENERGIA_ACTIVA = "Energía activa"
CONCEPTOS_COP = {
    "subsidio_cop": "Subsidios",
    "reactiva_exceso_cop": "Energía reactiva en exceso",
    "intereses_mora_cop": "Intereses mora",
    "contribucion_cop": "Contribución",
}
COLUMNAS = [
    "id_service", "id_factura", "id_factura_previa", "date_previa", "date", "dias_ciclo",
    "inicio_ventana", "fin_ventana", "kwh_fact", "kwh_ami", "error_pct", "fuera_de_cobertura",
    "en_conjunto_comun", "tarifa_cop_kwh", *CONCEPTOS_COP, "prop_subsidio",
]


class ErrorCiclos(ErrorPipeline):
    """La conciliación no se puede calcular. El mensaje solo lleva agregados."""


@dataclass(repr=False)
class Ciclos:
    """Ciclos de facturación en L*. Dataclass interna: no forma parte del contrato (§7.0)."""

    desfase_L_dias: int  # L* global
    # Una fila por ciclo (factura válida i ≥ 2 de cada hogar). La ventana es
    # (inicio_ventana, fin_ventana] en días: dias_ciclo días completos.
    tabla: pd.DataFrame

    def __repr__(self) -> str:
        # Solo la forma: el repr por defecto mostraría filas con fechas y kWh de EPM.
        return f"Ciclos(desfase_L_dias={self.desfase_L_dias}, tabla={self.tabla.shape})"


@dataclass
class ReporteCiclos:
    """Bloque `ciclos` de validacion.json (§6.7): solo agregados, sin fechas ni filas."""

    desfase_L_dias: int
    ciclos_n: int
    error_mediano_pct: float  # mediana de |error| en L*
    pct_ciclos_bajo_5: float
    ciclos_fuera_n: int  # |error| ≥ 5 %


def construir(datos: Datos, p: Any) -> Ciclos:
    """Arma los ciclos de §7.2 y elige L*: el desfase que minimiza la mediana de |error|."""
    base = _ciclos_base(datos)
    diario = _consumo_diario(datos.consumos)
    kwh_fact = base["kwh_fact"].to_numpy(dtype=float)
    kwh_por_L = {L: _kwh_ami(base, diario, L) for L in RANGO_L}
    errores = {L: _error_pct(kwh, kwh_fact) for L, kwh in kwh_por_L.items()}

    # Mismo conjunto para todos los L: los ciclos conciliables con cada L del rango.
    comun = np.logical_and.reduce([~np.isnan(error) for error in errores.values()])
    if not comun.any():
        cubiertos = np.logical_or.reduce([~np.isnan(kwh) for kwh in kwh_por_L.values()])
        raise ErrorCiclos(
            "Ningún ciclo es conciliable con todos los desfases de 0 a 25 días "
            f"(ciclos: {len(base)}; con kwh_fact > 0: {int((kwh_fact > 0).sum())}; "
            f"con serie AMI completa en algún L: {int(cubiertos.sum())})."
        )
    medianas = {L: float(np.median(np.abs(error[comun]))) for L, error in errores.items()}
    mejor = min(RANGO_L, key=lambda L: (medianas[L], L))  # en empate, el menor L

    desfase = pd.Timedelta(days=mejor)
    tabla = base.assign(
        inicio_ventana=base["date_previa"] - desfase,
        fin_ventana=base["date"] - desfase,
        kwh_ami=kwh_por_L[mejor],
        error_pct=errores[mejor],
        fuera_de_cobertura=np.isnan(kwh_por_L[mejor]),
        en_conjunto_comun=comun,
    )
    return Ciclos(desfase_L_dias=int(mejor), tabla=tabla[COLUMNAS])


def conciliar(ciclos: Ciclos, datos: Datos, p: Any) -> ReporteCiclos:
    """Reporte de la conciliación en L* sobre el conjunto común de ciclos."""
    errores = ciclos.tabla.loc[ciclos.tabla["en_conjunto_comun"], "error_pct"].abs()
    return ReporteCiclos(
        desfase_L_dias=int(ciclos.desfase_L_dias),
        ciclos_n=int(len(errores)),
        error_mediano_pct=float(errores.median()),
        pct_ciclos_bajo_5=100.0 * float((errores < TOLERANCIA_PCT).mean()),
        ciclos_fuera_n=int((errores >= TOLERANCIA_PCT).sum()),
    )


def _ciclos_base(datos: Datos) -> pd.DataFrame:
    """Una fila por ciclo con lo que no depende de L: fechas, kWh facturados y conceptos."""
    f = datos.facturas.loc[datos.facturas["valida"], ["id_factura", "id_service", "date"]]
    f = f.sort_values(["id_service", "date", "id_factura"]).reset_index(drop=True)
    previa = f.groupby("id_service")[["id_factura", "date"]].shift(1)
    base = f.assign(id_factura_previa=previa["id_factura"], date_previa=previa["date"])
    base = base[base["date_previa"].notna()].reset_index(drop=True)
    base["id_factura_previa"] = base["id_factura_previa"].astype("int64")
    base["dias_ciclo"] = (base["date"] - base["date_previa"]).dt.days.astype("int64")

    c = datos.conceptos
    activa = c[c["concept"] == ENERGIA_ACTIVA]
    por_factura = activa.groupby("id_factura")
    kwh = por_factura["quantity"].sum()  # los ajustes no se suman: son otro concepto
    total_activa = por_factura["total"].sum()
    tarifa = por_factura["unit_value"].mean()  # unit_value de Energía activa (un ítem por factura)

    base["kwh_fact"] = base["id_factura"].map(kwh).fillna(0.0)
    base["tarifa_cop_kwh"] = base["id_factura"].map(tarifa)
    for columna, concepto in CONCEPTOS_COP.items():
        totales = c[c["concept"] == concepto].groupby("id_factura")["total"].sum()
        base[columna] = base["id_factura"].map(totales).fillna(0.0)
    activa_cop = base["id_factura"].map(total_activa)
    base["prop_subsidio"] = base["subsidio_cop"].abs() / activa_cop.where(activa_cop != 0)
    return base


def _consumo_diario(consumos: pd.DataFrame) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Por hogar: días ordenados, kWh acumulados y días completos acumulados (con 0 inicial)."""
    dias = (
        consumos.groupby(["id_service", "fecha"], sort=True)
        .agg(kwh=("cons", "sum"), completo=("dia_completo", "first"))
        .reset_index()
    )
    diario = {}
    for hogar, g in dias.groupby("id_service", sort=False):
        fechas = g["fecha"].to_numpy().astype("datetime64[D]")
        acum_kwh = np.concatenate(([0.0], np.cumsum(g["kwh"].to_numpy(dtype=float))))
        acum_completos = np.concatenate(([0], np.cumsum(g["completo"].to_numpy(dtype=int))))
        diario[hogar] = (fechas, acum_kwh, acum_completos)
    return diario


def _kwh_ami(base: pd.DataFrame, diario: dict, L: int) -> np.ndarray:
    """Σ cons en (date_previa − L, date − L] por ciclo; NaN si la serie no cubre la ventana."""
    desfase = np.timedelta64(L, "D")
    inicio = base["date_previa"].to_numpy().astype("datetime64[D]") - desfase
    fin = base["date"].to_numpy().astype("datetime64[D]") - desfase
    dias_ciclo = base["dias_ciclo"].to_numpy()
    hogares = base["id_service"].to_numpy()
    kwh = np.full(len(base), np.nan)
    for hogar, (fechas, acum_kwh, acum_completos) in diario.items():
        idx = np.flatnonzero(hogares == hogar)
        if not len(idx):
            continue
        desde = np.searchsorted(fechas, inicio[idx], side="right")  # primer día > inicio
        hasta = np.searchsorted(fechas, fin[idx], side="right")  # tras el último día ≤ fin
        n = hasta - desde
        cubierto = (n > 0) & (n == dias_ciclo[idx]) & (acum_completos[hasta] - acum_completos[desde] == n)
        kwh[idx] = np.where(cubierto, acum_kwh[hasta] - acum_kwh[desde], np.nan)
    return kwh


def _error_pct(kwh_ami: np.ndarray, kwh_fact: np.ndarray) -> np.ndarray:
    """100 × (kwh_ami − kwh_fact) / kwh_fact; NaN si no hay cobertura o kwh_fact ≤ 0."""
    error = np.full(len(kwh_fact), np.nan)
    ok = ~np.isnan(kwh_ami) & (kwh_fact > 0)
    error[ok] = 100.0 * (kwh_ami[ok] - kwh_fact[ok]) / kwh_fact[ok]
    return error
