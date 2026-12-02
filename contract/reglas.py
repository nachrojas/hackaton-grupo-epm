"""Funciones compartidas del contrato (docs/03 §6.8).

Una sola implementación de cada regla: la usan el pipeline, los mocks, el
validador y el dashboard. Las funciones no redondean; según §6.1, quien llama
redondea los insumos antes de derivar y redondea el resultado después.
"""
from collections.abc import Sequence

import numpy as np

from contract.parametros import PRODUCTOS
from contract.schemas import (
    Color,
    ColorMeta,
    Equivalencias,
    Escenario,
    Hogar,
    KpiBloque,
    Parametros,
    Pesos,
    Umbrales,
)

_GRAVEDAD = {"verde": 0, "amarillo": 1, "rojo": 2}


def delta_f(delta_f_recargo: float, alza: float) -> float:
    """ΔF = fracción de la factura por recargo CREG + alza tarifaria."""
    return delta_f_recargo + alza


def factura_proyectada(factura_ref: float, alza: float, recargo: float) -> float:
    return factura_ref * (1 + alza) + recargo


def semaforo_meta(r: float | None, u: Umbrales) -> ColorMeta:
    if r is None:
        return "na"
    if r < u.r_verde:
        return "verde"
    if r <= u.r_rojo:
        return "amarillo"
    return "rojo"


def semaforo_pago(p: float, df: float, u: Umbrales) -> Color:
    if p >= u.p_rojo or (p >= u.p_amarillo and df >= u.tau):
        return "rojo"
    if p >= u.p_amarillo or df >= u.tau:
        return "amarillo"
    return "verde"


def semaforo_final(meta: ColorMeta, pago: Color) -> tuple[Color, str]:
    """Color final no compensatorio (el peor) y su motivo.

    Motivo: `ninguno` si queda verde; `ambos` si meta y pago tienen el mismo
    color no verde; si no, la dimensión que fija el color. Con meta `na`, solo
    cuenta el pago.
    """
    if meta == "na":
        return pago, ("ninguno" if pago == "verde" else "pago")
    final = meta if _GRAVEDAD[meta] >= _GRAVEDAD[pago] else pago
    if final == "verde":
        return final, "ninguno"
    if meta == pago:
        return final, "ambos"
    return final, ("meta" if final == meta else "pago")


def en_riesgo(p: float, df: float, u: Umbrales) -> bool:
    return p >= u.p_amarillo and df >= u.tau


def ice_total(
    cb: float, pf: float, mm: float | None, sp: float, pesos: Pesos
) -> tuple[float, Pesos]:
    """Σ peso × subíndice. Sin meta (`mm is None`), cb, pf y sp se dividen por (1 − peso_mm)."""
    if mm is None:
        resto = 1 - pesos.mm
        aplicados = Pesos(cb=pesos.cb / resto, pf=pesos.pf / resto, mm=0.0, sp=pesos.sp / resto)
        total = aplicados.cb * cb + aplicados.pf * pf + aplicados.sp * sp
    else:
        aplicados = pesos.model_copy()
        total = pesos.cb * cb + pesos.pf * pf + pesos.mm * mm + pesos.sp * sp
    return total, aplicados


def umbrales_recalibrados(p_hogares: Sequence[float], u: Umbrales) -> tuple[float, float]:
    """(p_amarillo, p_rojo) = (máx(p_amarillo_min, Q(1/3)), máx(p_rojo_min, Q(2/3))).

    Cuantil lineal de numpy. Si p_rojo ≤ p_amarillo → p_rojo = p_amarillo + 0,10.
    """
    p = np.asarray(p_hogares, dtype=float)
    p_amarillo = max(u.p_amarillo_min, float(np.quantile(p, 1 / 3)))
    p_rojo = max(u.p_rojo_min, float(np.quantile(p, 2 / 3)))
    if p_rojo <= p_amarillo:
        p_rojo = p_amarillo + 0.10
    return p_amarillo, p_rojo


def nombre_display(codigo: str, subproducto: str | None) -> str:
    """Nombre de la tabla de §6.1; error si la combinación no existe."""
    for producto in PRODUCTOS:
        if producto.codigo == codigo and producto.subproducto == subproducto:
            return producto.nombre_display
    raise ValueError(f"Combinación de producto inválida: ({codigo}, {subproducto})")


def _tiene_central_virtual(hogar: Hogar) -> bool:
    return any(r.subproducto == "CENTRAL_VIRTUAL" for r in hogar.recomendaciones)


def mw_evento(hogares: Sequence[Hogar], participacion: float, respuesta: float) -> float:
    """Σ, sobre hogares con Central Virtual en su plan, de mín(kw_flex; respuesta × kw_ventana);
    luego × participacion / 1000 (kW → MW)."""
    kw = sum(
        min(h.vpp.kw_flex, respuesta * h.vpp.kw_ventana)
        for h in hogares
        if _tiene_central_virtual(h)
    )
    return kw * participacion / 1000


def escalar(valor, universo: float, n: int = 22, es_conteo: bool = False):
    """Escala un valor de la muestra a `universo` hogares.

    Con un número: `round(valor × universo / n)` si `es_conteo`, si no `valor × universo / n`.
    Con un `KpiBloque`: escala `gwh_ahorrados`, `mw_*`, `mwh_*`, `*_cop`, `equivalencias.*`
    y `clientes_en_riesgo_n` (como conteo); `clientes_en_riesgo_pct` queda idéntico.
    """
    if isinstance(valor, KpiBloque):
        def f(x: float) -> float:
            return escalar(x, universo, n)

        return KpiBloque(
            gwh_ahorrados=f(valor.gwh_ahorrados),
            mw_estructurales=f(valor.mw_estructurales),
            mw_evento_vpp=f(valor.mw_evento_vpp),
            mwh_evento_vpp=f(valor.mwh_evento_vpp),
            valor_evento_vpp_cop=f(valor.valor_evento_vpp_cop),
            cartera_expuesta_cop=f(valor.cartera_expuesta_cop),
            clientes_en_riesgo_n=escalar(valor.clientes_en_riesgo_n, universo, n, es_conteo=True),
            clientes_en_riesgo_pct=valor.clientes_en_riesgo_pct,
            equivalencias=Equivalencias(
                horas_demanda_nacional=f(valor.equivalencias.horas_demanda_nacional),
                dias_termica=f(valor.equivalencias.dias_termica),
            ),
        )
    if es_conteo:
        return round(valor * universo / n)
    return valor * universo / n


def kpis_bloque(
    hogares: Sequence[Hogar], escenario: Escenario, alza: float, params: Parametros
) -> KpiBloque:
    """KpiBloque de la muestra para un escenario (§7.10)."""
    adopcion = getattr(params.escenarios.adopcion, escenario)
    respuesta = getattr(params.escenarios.respuesta_vpp, escenario)
    meses = params.ventanas.nino.meses
    u = params.umbrales

    kwh_mes = 0.0
    w_20h = 0.0
    for h in hogares:
        for r in h.recomendaciones:
            if r.tipo_impacto == "estructural":
                kwh_mes += getattr(r.impacto.kwh_mes, escenario)
                w_20h += getattr(r.impacto.w_20h, escenario)

    gwh = kwh_mes * meses * adopcion / 1e6
    mw = mw_evento(hogares, adopcion, respuesta)
    mwh = mw * params.vpp.duracion_h
    n_riesgo = sum(
        en_riesgo(h.pago.p_mora, delta_f(h.pago.delta_f_recargo, alza), u) for h in hogares
    )
    cartera = sum(
        h.pago.p_mora
        * factura_proyectada(h.pago.factura_ref_cop_mes, alza, h.meta_creg.recargo_proyectado_cop_mes)
        for h in hogares
    )
    return KpiBloque(
        gwh_ahorrados=gwh,
        mw_estructurales=w_20h * adopcion / 1e6,
        mw_evento_vpp=mw,
        mwh_evento_vpp=mwh,
        valor_evento_vpp_cop=mwh * 1000 * params.mercado.precio_bolsa_ref_cop_kwh,
        cartera_expuesta_cop=cartera,
        clientes_en_riesgo_n=n_riesgo,
        clientes_en_riesgo_pct=100 * n_riesgo / params.escalas.muestra_22,
        equivalencias=Equivalencias(
            horas_demanda_nacional=gwh * 24 / params.mercado.demanda_nacional_gwh_dia,
            dias_termica=gwh / params.mercado.termica_gwh_dia,
        ),
    )
