"""Generador de artefactos sintéticos (docs/03 §6.10).

    python -m contract.mock --seed 42 --out artifacts/mock

No lee `data/` ni importa `icemeta`: todo es inventado con la semilla y lo
derivado (ICE, semáforos, riesgo, KPIs) se calcula con `contract.reglas`, de
modo que el resultado pasa los bloques A y B de `contract.validate`.
Se redondea antes de derivar (§6.1).
"""
import argparse
import hashlib
import io
import json
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from contract import reglas
from contract.parametros import PRODUCTOS, parametros_por_defecto, repo_root
from contract.schemas import (
    Anclas,
    Artefactos,
    FilaIceTabla,
    Hogar,
    HogaresArchivo,
    KpiBloque,
    KpisNino,
    Manifest,
    SegmentosArchivo,
    Validacion,
)

IDS = [f"H{i:02d}" for i in range(1, 23)]
ESCENARIOS = ("bajo", "base", "alto")
ADVERTENCIA = "DATOS SINTÉTICOS — generados por contract.mock; no usar para el video ni como resultados"

# Arquetipos (§7.4): id, nombre, nivel base y picos (hora, amplitud, ancho).
ARQUETIPOS = [
    ("A1", "Pico matutino", 0.30, [(7, 1.6, 1.3), (20, 0.6, 1.8)]),
    ("A2", "Diurno", 0.30, [(13, 1.0, 2.8), (20, 0.6, 1.8)]),
    ("A3", "Pico nocturno", 0.30, [(7, 0.4, 1.5), (20, 1.6, 1.8)]),
    ("A4", "Plano", 0.75, [(22, 0.25, 3.0)]),
]
# Segmento = arquetipo dominante; 4 segmentos de 7, 6, 5 y 4 hogares (§6.10).
SEGMENTOS = {
    "S1": ("A1", ["H02", "H04", "H06", "H08", "H10", "H13", "H15"]),
    "S2": ("A2", ["H01", "H11", "H14", "H16", "H17", "H19"]),
    "S3": ("A3", ["H03", "H05", "H07", "H09", "H18"]),
    "S4": ("A4", ["H12", "H20", "H21", "H22"]),
}
# Casos fijos (§6.10). r = R proyectado, p = P(mora), kwh = kWh/día,
# perm / mot = factores de consumo permanente y de motores, cv = CV de la factura.
CASOS = {
    "H01": {"r": 0.82, "p": 0.12},                                   # verde
    "H12": {"r": 0.86, "p": 0.18},                                   # verde
    "H03": {"r": 1.22, "p": 0.15, "reactiva": 38000.0, "perm": 0.55, "mot": 0.03},  # rojo por meta
    "H09": {"r": 0.95, "p": 0.72},                                   # rojo por pago
    "H11": {"p": 0.40, "cv": 0.15, "reactiva": 22000.0, "perm": 0.55, "mot": 0.03},
    "H05": {"p": 0.45, "cv": 0.15, "kwh": 8.0, "perm": 0.95, "mot": 0.03},  # solo 2 recomendaciones
    "H07": {"p": 0.25, "cv": 0.12, "kwh": 9.5, "mot": 0.25},         # Paneles + Baterías
    "H17": {"p": 0.30, "kwh": 6.0},                                  # prosumidor
}
SERIE_DESDE_OCT = ("H18", "H19", "H20", "H21", "H22")
# Hogares con motores desplazables en la punta (elegibles a la Central Virtual).
FLEXIBLES = ("H02", "H04", "H10", "H14", "H16", "H20", "H21", "H22")

ACCIONES = {
    ("EFICIENCIA", None): "Visita técnica para encontrar y corregir el consumo permanente y de motores",
    ("EPM_A_TU_PUERTA", "RECAMBIO_EFICIENTE"):
        "Cambiar la nevera por una etiqueta A, financiada en la factura, y reciclar la vieja",
    ("EPM_A_TU_PUERTA", "MANTENIMIENTO_REACTIVA"):
        "Revisar motores y corregir el factor de potencia para eliminar el cobro por reactiva",
    ("SOLAR_COMUNITARIA", "CENTRAL_VIRTUAL"):
        "Inscribirse en la central virtual y mover lavadora o bombeo fuera de 6–9 p. m. en días de evento",
    ("SOLAR", None): "Instalar paneles para cubrir el consumo diurno que paga a tarifa plena",
    ("SOLAR_BATERIAS", None): "Paneles con batería que descarga entre 6 y 9 p. m.",
    ("PREPAGO", None): "Pagar por adelantado para controlar el gasto mes a mes; es una herramienta de control, "
                       "no una vía para salir del programa CREG",
}

MESES = [f"{a}-{m:02d}" for a, m in [(2025, m) for m in range(4, 13)] + [(2026, m) for m in range(1, 10)]]
VARIABLES_CORR = ["kwh_dia", "w_permanente", "e_punta_pct", "f_flex_pct",
                  "r_proyectado", "p_mora", "prop_subsidio_pct", "ice"]


def r4(x: float) -> float:
    return round(float(x), 4)


def r6(x: float) -> float:
    return round(float(x), 6)


def r0(x: float) -> float:
    """COP sin decimales (§6.1)."""
    return float(round(float(x)))


def _forma(base: float, picos) -> np.ndarray:
    h = np.arange(24)
    w = np.full(24, base)
    for centro, amp, ancho in picos:
        d = np.minimum(np.abs(h - centro), 24 - np.abs(h - centro))  # circular
        w = w + amp * np.exp(-(d ** 2) / (2 * ancho ** 2))
    return w / w.sum()


FORMAS = {a: _forma(b, picos) for a, _, b, picos in ARQUETIPOS}


def _segmento_de(id_service: str) -> tuple[str, str]:
    for s, (a, hogares) in SEGMENTOS.items():
        if id_service in hogares:
            return s, a
    raise KeyError(id_service)


def _norm(x: float, anclas: tuple[float, float]) -> float:
    a10, a90 = anclas
    return float(np.clip((x - a10) / (a90 - a10), 0, 1)) if a90 > a10 else 0.0


# --- Hogares -------------------------------------------------------------------------
def _base_hogar(id_service: str, rng: np.random.Generator) -> dict:
    """Consumo, capas NILM y métricas propias del hogar (sin comparaciones entre hogares)."""
    caso = CASOS.get(id_service, {})
    seg_id, arq = _segmento_de(id_service)

    # Mezcla de arquetipos: el dominante entre 0,55 y 0,80.
    dom = rng.uniform(0.55, 0.80)
    otros = [a for a, *_ in ARQUETIPOS if a != arq]
    resto = rng.dirichlet(np.ones(len(otros))) * (1 - dom)
    prop = {arq: r4(dom), **{a: r4(v) for a, v in zip(otros, resto)}}
    prop[otros[-1]] = r4(1 - sum(v for k, v in prop.items() if k != otros[-1]))
    prop = dict(sorted(prop.items()))

    kwh_dia = caso.get("kwh", float(min(3.5 + rng.lognormal(np.log(0.6), 0.9), 12.0)))
    forma = sum(prop[a] * FORMAS[a] for a in prop)
    total = kwh_dia * forma * (1 + rng.normal(0, 0.05, 24))
    total = np.clip(total, 0.02, None)
    total = total * kwh_dia / total.sum()

    # Capas NILM (§7.3): permanente plano, motores y alta potencia sobre el remanente.
    perm_kw = float(total.min() * caso.get("perm", rng.uniform(0.55, 0.85)))
    h = np.arange(24)
    mot_base = caso.get("mot", rng.uniform(0.20, 0.32) if id_service in FLEXIBLES else rng.uniform(0.04, 0.12))
    f_mot = np.where((h >= 18) & (h <= 21), 1.6, np.where(h <= 5, 0.5, 1.0)) * mot_base
    f_ap = np.where(((h >= 6) & (h <= 8)) | ((h >= 18) & (h <= 21)), 0.22, 0.03)
    resto_h = total - perm_kw
    capas = {
        "permanente": np.full(24, perm_kw),
        "alta_potencia": resto_h * f_ap,
        "motores": resto_h * f_mot,
    }
    capas["resto"] = total - capas["permanente"] - capas["alta_potencia"] - capas["motores"]
    perfil = {k: [r4(v) for v in capas[k]] for k in ("permanente", "alta_potencia", "motores", "resto")}
    perfil["total"] = [r4(sum(perfil[k][i] for k in ("permanente", "alta_potencia", "motores", "resto")))
                       for i in range(24)]

    iny = np.zeros(24)
    if id_service == "H17":  # prosumidor: inyección entre 9 y 15 h
        campana = np.exp(-((h - 12) ** 2) / (2 * 1.8 ** 2)) * ((h >= 9) & (h <= 15))
        iny = 3.2 * campana / campana.sum()
    perfil["inyeccion"] = [r4(v) for v in iny]

    tot = np.array(perfil["total"])
    mot = np.array(perfil["motores"])
    kwh_dia = r4(tot.sum())
    kwh_mes_capa = {k: r4(sum(perfil[k]) * 30) for k in ("permanente", "alta_potencia", "motores", "resto")}
    suma_capas = sum(kwh_mes_capa.values())
    pct = {k: r4(100 * v / suma_capas) for k, v in kwh_mes_capa.items()}
    autogeneracion_pct = r4(100 * sum(perfil["inyeccion"]) / tot.sum())

    return {
        "id_service": id_service,
        "seg_id": seg_id,
        "arq": arq,
        "prop": prop,
        "perfil": perfil,
        "kwh_dia": kwh_dia,
        "kwh_mes": r4(kwh_dia * 30),
        "w_permanente": r4(1000 * perfil["permanente"][0]),
        "motores_pct": pct["motores"],
        "e_punta_pct": r4(100 * tot[18:21].sum() / tot.sum()),
        "f_flex_pct": r4(100 * mot[18:21].sum() / tot[18:21].sum()),
        "diurna_pct": r4(100 * tot[9:16].sum() / tot.sum()),
        "kw_20h": r4(tot[20]),
        "kw_ventana": r4(tot[18:21].mean()),
        "kw_flex": r4(mot[18:21].mean()),
        "usos_pct": pct,
        "usos_kwh_mes": kwh_mes_capa,
        "autogeneracion_pct": autogeneracion_pct,
        "inyeccion_kwh_mes": r4(sum(perfil["inyeccion"]) * 30),
        "p": caso.get("p", float(np.clip(rng.beta(5, 5), 0.05, 0.95))),
        "r": caso.get("r", rng.uniform(0.78, 1.20)),
        "cv": caso.get("cv", rng.uniform(0.06, 0.42)),
        "reactiva": caso.get("reactiva", 0.0),
        "horas_reactiva_pct": r4(rng.uniform(5.5, 12.0) if "reactiva" in caso else rng.uniform(0.0, 3.0)),
        "prop_subsidio_pct": r4(rng.uniform(0.0, 18.0)),
        "factura": r0(rng.uniform(90_000, 220_000)),
        "tarifa": r0(rng.uniform(830, 870)),
        "tendencia": r4(rng.uniform(0.96, 1.08)),
        "conciliacion": r4(rng.uniform(1.0, 6.0)),
        "ciclos_fuera": int(rng.integers(0, 3)),
    }


def _meta_creg(b: dict, p) -> dict:
    piso_dia = r4(p.creg.piso_subsistencia_kwh_mes / p.general.dias_mes)
    tarifa = b["tarifa"]
    desde_oct = b["id_service"] in SERIE_DESDE_OCT
    if b["id_service"] == "H17":  # autogenerador con créditos: la meta no aplica (§7.6)
        proy = r4(b["kwh_dia"] * 1.02)
        return {
            "aplica": False, "motivo_na": "autogenerador_con_creditos", "metodo_meta": None,
            "n_ciclos": None, "dias_validos": None, "meta_kwh_dia": None, "piso_aplicado": False,
            "banda_90_kwh_dia": None, "banda_110_kwh_dia": None,
            "consumo_dic_ene_obs_kwh_dia": r4(proy / b["tendencia"]), "tendencia": b["tendencia"],
            "metodo_proyeccion": "interanual", "proyeccion_dic_ene_kwh_dia": proy,
            "r_proyectado": None, "exceso_kwh_mes": 0.0, "tarifa_ref_cop_kwh": tarifa,
            "recargo_proyectado_cop_mes": 0.0,
        }
    meta_mediana = r4(b["kwh_dia"] * 0.97)
    meta = r4(max(meta_mediana, piso_dia))
    proy = r4(meta * b["r"])
    r = r4(proy / meta)
    exceso = r4(max(0.0, proy - p.creg.bandas[1] * meta) * p.general.dias_mes)
    return {
        "aplica": True, "motivo_na": None,
        "metodo_meta": "ciclos_desde_oct2025" if desde_oct else "12_ciclos",
        "n_ciclos": 11 if desde_oct else 12, "dias_validos": 334 if desde_oct else 365,
        "meta_kwh_dia": meta, "piso_aplicado": meta_mediana < piso_dia,
        "banda_90_kwh_dia": r4(p.creg.bandas[0] * meta), "banda_110_kwh_dia": r4(p.creg.bandas[1] * meta),
        "consumo_dic_ene_obs_kwh_dia": r4(proy / b["tendencia"]), "tendencia": b["tendencia"],
        "metodo_proyeccion": "fallback_3m" if desde_oct else "interanual",
        "proyeccion_dic_ene_kwh_dia": proy, "r_proyectado": r, "exceso_kwh_mes": exceso,
        "tarifa_ref_cop_kwh": tarifa,
        "recargo_proyectado_cop_mes": r0(exceso * tarifa * p.creg.factor_recargo),
    }


# --- Recomendaciones (reglas de §7.9) ----------------------------------------------------
def _independiente(clave, m: dict, p, e: str) -> tuple[float, float]:
    """(kWh/mes, W a las 20 h) independientes del producto en el escenario e."""
    codigo, sub = clave
    if codigo == "EFICIENCIA":
        s = getattr(p.efectos.EFICIENCIA, e)
        return s * m["kwh_mes"], 1000 * s * m["kw_20h"]
    if sub == "RECAMBIO_EFICIENTE":
        f = getattr(p.efectos.RECAMBIO_EFICIENTE, e)
        kwh = min(f * m["perm_mes"], m["perm_mes"] * (1 - 1 / m["b_ratio"]))
        return kwh, 1000 * kwh / 720
    if sub == "MANTENIMIENTO_REACTIVA":
        return 0.0, 0.0
    if sub == "CENTRAL_VIRTUAL":
        return 0.0, m["w_evento"][e]
    solar = min(m["kwh_mes"] - p.creg.piso_subsistencia_kwh_mes,
                m["kwh_mes"] * m["diurna_pct"] / 100,
                p.solar.kwp_max * p.general.dias_mes * p.solar.kwh_por_kwp_dia)
    if codigo == "SOLAR":
        return solar, 0.0
    if codigo == "SOLAR_BATERIAS":
        return solar, 1000 * min(m["kw_20h"], p.solar.bateria_kwh_util / p.vpp.duracion_h)
    s = getattr(p.efectos.PREPAGO, e)  # PREPAGO
    return s * m["kwh_mes"], 1000 * s * m["kw_20h"]


def _cop_independiente(clave, m: dict, p, kwh: float, w: float) -> float:
    if clave[1] == "MANTENIMIENTO_REACTIVA":
        return m["reactiva_cop_12m"] / 12
    if clave[1] == "CENTRAL_VIRTUAL":
        return (w / 1000 * p.vpp.duracion_h * p.vpp.eventos_mes
                * p.mercado.precio_bolsa_ref_cop_kwh * p.vpp.fraccion_valor_hogar)
    return kwh * m["tarifa"]


def _senal(clave, m: dict, p, preventiva: bool) -> dict:
    rc = p.recomendador
    codigo, sub = clave
    if preventiva:
        return {"metrica": "b_ratio", "valor": m["b_ratio"], "referencia": rc.umbral_b_ratio,
                "unidad": "× mediana del segmento", "texto": "Diagnóstico preventivo (sin señal dominante)"}
    if sub == "RECAMBIO_EFICIENTE" or (codigo == "EFICIENCIA" and m["b_ratio"] >= rc.umbral_b_ratio):
        b = m["b_ratio"]
        return {"metrica": "b_ratio", "valor": b, "referencia": rc.umbral_b_ratio, "unidad": "× mediana del segmento",
                "texto": f"Consumo permanente {(b - 1) * 100:.0f} % sobre la mediana de su segmento "
                         f"({m['w_permanente']:.0f} W vs. {m['w_referencia_cb']:.0f} W)"}
    if codigo == "EFICIENCIA":
        mr = m["motores_rel"]
        return {"metrica": "motores_rel", "valor": mr, "referencia": rc.umbral_motores_rel,
                "unidad": "× mediana del segmento",
                "texto": f"Consumo de motores {(mr - 1) * 100:.0f} % sobre la mediana de su segmento"}
    if sub == "MANTENIMIENTO_REACTIVA":
        if m["reactiva_cop_12m"] > 0:
            return {"metrica": "reactiva_cop_12m", "valor": m["reactiva_cop_12m"], "referencia": 0.0, "unidad": "COP",
                    "texto": f"Cobro por energía reactiva de ${m['reactiva_cop_12m']:,.0f} en los últimos 12 meses"}
        return {"metrica": "horas_reactiva_pct", "valor": m["horas_reactiva_pct"],
                "referencia": rc.reactiva_horas_pct_min, "unidad": "%",
                "texto": f"{m['horas_reactiva_pct']:.0f} % de las horas con reactiva en exceso"}
    if sub == "CENTRAL_VIRTUAL":
        return {"metrica": "f_flex_pct", "valor": m["f_flex_pct"], "referencia": rc.umbral_f_pct, "unidad": "%",
                "texto": f"{m['f_flex_pct']:.0f} % de su consumo de 6–9 p. m. son motores desplazables "
                         f"({m['kw_flex'] * 1000:.0f} W)"}
    k = m["kwh_mes"]
    piso = p.creg.piso_subsistencia_kwh_mes
    if codigo == "SOLAR":
        return {"metrica": "kwh_mes", "valor": k, "referencia": rc.solar_kwh_mes_min, "unidad": "kWh/mes",
                "texto": f"{k:.0f} kWh/mes, {k - piso:.0f} sobre el bloque subsidiado; {m['diurna_pct']:.0f} % de día"}
    if codigo == "SOLAR_BATERIAS":
        return {"metrica": "kwh_mes", "valor": k, "referencia": rc.solar_kwh_mes_min, "unidad": "kWh/mes",
                "texto": f"{k:.0f} kWh/mes, {k - piso:.0f} sobre el bloque subsidiado; "
                         f"{m['e_punta_pct']:.0f} % entre 6 y 9 p. m."}
    if m["p_mora"] >= p.umbrales.p_rojo:  # PREPAGO
        return {"metrica": "p_mora", "valor": m["p_mora"], "referencia": p.umbrales.p_rojo, "unidad": "probabilidad",
                "texto": f"P(mora) de {m['p_mora']:.2f}"}
    return {"metrica": "cv_factura", "valor": m["cv_factura"], "referencia": rc.prepago_cv_min, "unidad": "CV",
            "texto": f"Facturas volátiles (CV {m['cv_factura']:.2f})"}


def _recomendaciones(m: dict, p) -> list[dict]:
    rc = p.recomendador
    con_iny = m["autogeneracion_pct"] > 0
    disparados = []
    if m["b_ratio"] >= rc.umbral_b_ratio or m["motores_rel"] >= rc.umbral_motores_rel:
        disparados.append(("EFICIENCIA", None))
    if m["b_ratio"] >= rc.umbral_b_ratio:
        disparados.append(("EPM_A_TU_PUERTA", "RECAMBIO_EFICIENTE"))
    if m["reactiva_cop_12m"] > 0 or m["horas_reactiva_pct"] >= rc.reactiva_horas_pct_min:
        disparados.append(("EPM_A_TU_PUERTA", "MANTENIMIENTO_REACTIVA"))
    if m["elegible"]:
        disparados.append(("SOLAR_COMUNITARIA", "CENTRAL_VIRTUAL"))
    solar = (m["kwh_mes"] >= rc.solar_kwh_mes_min and m["diurna_pct"] >= rc.solar_diurna_pct_min and not con_iny)
    baterias = (m["kwh_mes"] >= rc.solar_kwh_mes_min and m["e_punta_pct"] >= rc.baterias_e_pct_min
                and m["sp"] >= rc.baterias_sp_min and not con_iny)
    if baterias:
        disparados.append(("SOLAR_BATERIAS", None))  # regla 1: desplaza a SOLAR
    elif solar:
        disparados.append(("SOLAR", None))
    if (m["p_mora"] >= p.umbrales.p_rojo or m["cv_factura"] >= rc.prepago_cv_min) and not con_iny:
        disparados.append(("PREPAGO", None))
    preventiva = not disparados
    if preventiva:
        disparados = [("EFICIENCIA", None)]

    # Regla 2: prioridad por (kWh base × 5, W base, COP base), hasta 3.
    def orden(clave):
        kwh, w = _independiente(clave, m, p, "base")
        return (kwh * 5, w, _cop_independiente(clave, m, p, kwh, w))

    elegidos = sorted(disparados, key=orden, reverse=True)[:3]
    if m["id_service"] == "H05":
        elegidos = elegidos[:2]  # caso fijo de §6.10

    # Regla 4: impacto incremental por escenario, en orden de prioridad.
    impactos = {clave: {"kwh_mes": {}, "cop_mes": {}, "w_20h": {}} for clave in elegidos}
    for e in ESCENARIOS:
        kwh_rest, perm_rest, kw20_rest = m["kwh_mes"], m["perm_mes"], m["kw_20h"]
        for clave in elegidos:
            codigo, sub = clave
            if codigo in ("EFICIENCIA", "PREPAGO"):
                s = getattr(getattr(p.efectos, codigo), e)
                kwh, w = s * kwh_rest, 1000 * s * kw20_rest
            elif sub == "RECAMBIO_EFICIENTE":
                f = getattr(p.efectos.RECAMBIO_EFICIENTE, e)
                kwh = min(f * perm_rest, max(0.0, perm_rest - m["perm_mes"] / m["b_ratio"]))
                w = 1000 * kwh / 720
                perm_rest -= kwh
            elif codigo in ("SOLAR", "SOLAR_BATERIAS"):
                kwh_i, w_i = _independiente(clave, m, p, e)
                kwh, w = min(kwh_i, kwh_rest), min(w_i, 1000 * kw20_rest)
            else:  # Corrección Reactiva y Central Virtual: igual que el independiente
                kwh, w = _independiente(clave, m, p, e)
            if sub == "CENTRAL_VIRTUAL" or sub == "MANTENIMIENTO_REACTIVA":
                cop = _cop_independiente(clave, m, p, kwh, w)
            else:
                cop = kwh * m["tarifa"]
                kwh_rest -= kwh
                kw20_rest -= w / 1000
            impactos[clave]["kwh_mes"][e] = r4(max(kwh, 0.0))
            impactos[clave]["cop_mes"][e] = r0(max(cop, 0.0))
            impactos[clave]["w_20h"][e] = r4(max(w, 0.0))

    tipo = {(pr.codigo, pr.subproducto): pr.tipo_impacto for pr in PRODUCTOS}
    return [
        {
            "prioridad": i,
            "codigo": clave[0],
            "subproducto": clave[1],
            "nombre_display": reglas.nombre_display(*clave),
            "tipo_impacto": tipo[clave],
            "senal": _senal(clave, m, p, preventiva),
            "accion": ACCIONES[clave],
            "impacto": impactos[clave],
        }
        for i, clave in enumerate(elegidos, start=1)
    ]


def _hogares(rng: np.random.Generator, p) -> tuple[list[Hogar], Anclas]:
    bases = {i: _base_hogar(i, rng) for i in IDS}
    u = p.umbrales

    # Comparaciones dentro del segmento (§7.4) y anclas sobre los 22 (§7.8).
    for s, (_, hogares) in SEGMENTOS.items():
        w_ref = r4(np.median([bases[i]["w_permanente"] for i in hogares]))
        mot_med = float(np.median([bases[i]["motores_pct"] for i in hogares]))
        for i in hogares:
            bases[i]["w_referencia_cb"] = w_ref
            bases[i]["b_ratio"] = r4(bases[i]["w_permanente"] / w_ref)
            bases[i]["motores_rel"] = r4(bases[i]["motores_pct"] / mot_med)
    anclas = Anclas(**{
        k: tuple(r4(v) for v in np.percentile([bases[i][k] for i in IDS], [10, 90]))
        for k in ("b_ratio", "e_punta_pct", "f_flex_pct")
    })
    kwh_dias = [bases[i]["kwh_dia"] for i in IDS]
    t1, t2 = np.percentile(kwh_dias, [100 / 3, 200 / 3])

    filas = []
    for i in IDS:
        b = bases[i]
        meta = _meta_creg(b, p)
        p_mora = r4(b["p"])
        factura = b["factura"]
        recargo = meta["recargo_proyectado_cop_mes"]
        df_recargo = r4(recargo / factura) if factura > 0 else 0.0
        df_base = r4(reglas.delta_f(df_recargo, p.escenarios.alza_base))
        fact_proy = r0(reglas.factura_proyectada(factura, p.escenarios.alza_base, recargo))

        sem_meta = reglas.semaforo_meta(meta["r_proyectado"], u)
        sem_pago = reglas.semaforo_pago(p_mora, df_base, u)
        sem_final, motivo = reglas.semaforo_final(sem_meta, sem_pago)

        cb = r4(100 * (1 - _norm(b["b_ratio"], anclas.b_ratio)))
        pf = r4(100 * (0.7 * (1 - _norm(b["e_punta_pct"], anclas.e_punta_pct))
                       + 0.3 * _norm(b["f_flex_pct"], anclas.f_flex_pct)))
        r = meta["r_proyectado"]
        mm = None if r is None else r4(np.clip(100 * (1.20 - r) / 0.30, 0, 100))
        sp = r4(100 * (1 - p_mora))
        total, pesos = reglas.ice_total(cb, pf, mm, sp, p.ice.pesos)

        kw_flex, kw_ventana = b["kw_flex"], b["kw_ventana"]
        elegible = kw_flex >= p.recomendador.umbral_flex_kw and b["f_flex_pct"] >= p.recomendador.umbral_f_pct
        w_evento = {e: r4(1000 * min(kw_flex, getattr(p.escenarios.respuesta_vpp, e) * kw_ventana))
                    for e in ESCENARIOS}

        metricas = {
            "kwh_dia": b["kwh_dia"], "kwh_mes": b["kwh_mes"], "w_permanente": b["w_permanente"],
            "w_referencia_cb": b["w_referencia_cb"], "b_ratio": b["b_ratio"], "motores_rel": b["motores_rel"],
            "e_punta_pct": b["e_punta_pct"], "f_flex_pct": b["f_flex_pct"], "diurna_pct": b["diurna_pct"],
            "kw_20h": b["kw_20h"], "cv_factura": r4(b["cv"]), "prop_subsidio_pct": b["prop_subsidio_pct"],
            "reactiva_cop_12m": r0(b["reactiva"]), "horas_reactiva_pct": b["horas_reactiva_pct"],
        }
        m = {**metricas, "id_service": i, "perm_mes": b["usos_kwh_mes"]["permanente"],
             "tarifa": meta["tarifa_ref_cop_kwh"], "p_mora": p_mora, "sp": sp, "elegible": elegible,
             "kw_flex": kw_flex, "w_evento": w_evento, "autogeneracion_pct": b["autogeneracion_pct"]}

        desde_oct = i in SERIE_DESDE_OCT
        filas.append({
            "id_service": i,
            "segmento": {
                "id": b["seg_id"], "nombre": dict((a, n) for a, n, *_ in ARQUETIPOS)[b["arq"]],
                "arquetipo_dominante": b["arq"], "prop_arquetipos": b["prop"],
                "tercil_consumo": "bajo" if b["kwh_dia"] <= t1 else ("medio" if b["kwh_dia"] <= t2 else "alto"),
                "referencia_cb": "segmento",
            },
            "ice": {"total": r4(total), "ranking": 0, "cb": cb, "pf": pf, "mm": mm, "sp": sp,
                    "pesos_aplicados": {k: r4(v) for k, v in pesos.model_dump().items()}},
            "metricas": metricas,
            "semaforo": {"final": sem_final, "meta": sem_meta, "pago": sem_pago, "motivo": motivo},
            "meta_creg": meta,
            "pago": {
                "etiqueta_activa": p.mora.etiqueta_activa, "p_mora": p_mora, "p_mora_base": p_mora,
                "p_mora_severidad": r4(p_mora * 0.45), "modelo": "logistica_l2",
                "factura_ref_cop_mes": factura, "delta_f_recargo": df_recargo, "delta_f_base": df_base,
                "factura_proyectada_cop_mes": fact_proy, "cartera_expuesta_cop": r0(p_mora * fact_proy),
                "en_riesgo_base": reglas.en_riesgo(p_mora, df_base, u),
            },
            "usos": {"pct": b["usos_pct"], "kwh_mes": b["usos_kwh_mes"],
                     "autogeneracion_pct": b["autogeneracion_pct"], "inyeccion_kwh_mes": b["inyeccion_kwh_mes"],
                     "perfil_24h_kwh": b["perfil"]},
            "vpp": {"elegible": elegible, "kw_ventana": kw_ventana, "kw_flex": kw_flex, "w_evento": w_evento},
            "recomendaciones": _recomendaciones(m, p),
            "calidad": {
                "cobertura_18m_pct": r4(66.5 if desde_oct else 99.99), "huecos_internos_pct": 0.0,
                "duplicados_n": 0, "inicio_serie": "2025-10" if desde_oct else "2025-04", "fin_serie": "2026-09",
                "dias_completos_n": 364 if desde_oct else 546,
                "conciliacion_error_mediano_pct": b["conciliacion"],
                "ciclos_fuera_tolerancia_n": b["ciclos_fuera"], "nilm_cierre_ok": True,
            },
        })

    # Ranking: 1 = mayor ICE; empates por id_service (§7.8).
    orden = sorted(filas, key=lambda f: (-f["ice"]["total"], f["id_service"]))
    for k, f in enumerate(orden, start=1):
        f["ice"]["ranking"] = k
    return [Hogar.model_validate(f) for f in filas], anclas


# --- Archivos agregados --------------------------------------------------------------
def _fila_ice(h: Hogar) -> FilaIceTabla:
    productos = [r.nombre_display for r in sorted(h.recomendaciones, key=lambda r: r.prioridad)]
    productos += [None] * (3 - len(productos))
    return FilaIceTabla(
        id_service=h.id_service, segmento_id=h.segmento.id, segmento_nombre=h.segmento.nombre,
        ice=h.ice.total, ranking=h.ice.ranking, cb=h.ice.cb, pf=h.ice.pf, mm=h.ice.mm, sp=h.ice.sp,
        semaforo=h.semaforo.final, semaforo_meta=h.semaforo.meta, semaforo_pago=h.semaforo.pago,
        meta_aplica=h.meta_creg.aplica, meta_kwh_dia=h.meta_creg.meta_kwh_dia,
        r_proyectado=h.meta_creg.r_proyectado, p_mora=h.pago.p_mora, delta_f_base=h.pago.delta_f_base,
        uso_permanente_pct=h.usos.pct.permanente, uso_alta_potencia_pct=h.usos.pct.alta_potencia,
        uso_motores_pct=h.usos.pct.motores, uso_resto_pct=h.usos.pct.resto,
        autogeneracion_pct=h.usos.autogeneracion_pct, kw_flex_ventana=h.vpp.kw_flex,
        producto_1=productos[0], producto_2=productos[1], producto_3=productos[2],
    )


def _redondear_bloque(b: KpiBloque) -> KpiBloque:
    """§6.1: GWh, MW y MWh con 6 decimales; COP sin decimales; el resto con 4."""
    return KpiBloque(
        gwh_ahorrados=r6(b.gwh_ahorrados), mw_estructurales=r6(b.mw_estructurales),
        mw_evento_vpp=r6(b.mw_evento_vpp), mwh_evento_vpp=r6(b.mwh_evento_vpp),
        valor_evento_vpp_cop=r0(b.valor_evento_vpp_cop), cartera_expuesta_cop=r0(b.cartera_expuesta_cop),
        clientes_en_riesgo_n=b.clientes_en_riesgo_n, clientes_en_riesgo_pct=r4(b.clientes_en_riesgo_pct),
        equivalencias={"horas_demanda_nacional": r4(b.equivalencias.horas_demanda_nacional),
                       "dias_termica": r4(b.equivalencias.dias_termica)},
    )


def _kpis(hogares: list[Hogar], p) -> KpisNino:
    esc = p.escalas
    n = esc.muestra_22
    alza = p.escenarios.alza_base
    muestra = {e: reglas.kpis_bloque(hogares, e, alza, p) for e in ESCENARIOS}
    kpis = {
        "muestra_22": {e: _redondear_bloque(b) for e, b in muestra.items()},
        # por_100k y universo_epm escalan muestra_22 antes de su redondeo (§6.1).
        "por_100k": {e: _redondear_bloque(reglas.escalar(b, esc.por_100k, n)) for e, b in muestra.items()},
        "universo_epm": {e: _redondear_bloque(reglas.escalar(b, esc.universo_epm, n)) for e, b in muestra.items()},
    }

    sens_alza = []
    for alza_pct in p.escenarios.alza_pct:
        b = reglas.kpis_bloque(hogares, "base", alza_pct / 100.0, p)
        sens_alza.append({"alza_pct": alza_pct, "clientes_en_riesgo_n": b.clientes_en_riesgo_n,
                          "clientes_en_riesgo_pct": r4(b.clientes_en_riesgo_pct),
                          "cartera_expuesta_cop": r0(b.cartera_expuesta_cop)})

    sens_vpp = []
    for e in ESCENARIOS:
        respuesta = getattr(p.escenarios.respuesta_vpp, e)
        for participacion_pct in range(0, 101, 5):
            mw = reglas.mw_evento(hogares, participacion_pct / 100.0, respuesta)
            mw_100k = reglas.escalar(mw, esc.por_100k, n)
            sens_vpp.append({
                "participacion_pct": participacion_pct, "respuesta": e, "mw_evento_muestra": r6(mw),
                "mw_evento_por_100k": r6(mw_100k),
                "valor_evento_cop_por_100k": r0(mw_100k * p.vpp.duracion_h * 1000 * p.mercado.precio_bolsa_ref_cop_kwh),
            })

    aporte = []
    for pr in PRODUCTOS:
        clave = (pr.codigo, pr.subproducto)
        con = [h for h in hogares if any((r.codigo, r.subproducto) == clave for r in h.recomendaciones)]
        if not con:
            continue
        gwh, mw = {}, {}
        for e in ESCENARIOS:
            a = getattr(p.escenarios.adopcion, e)
            if pr.tipo_impacto == "evento":
                g, w = 0.0, reglas.mw_evento(con, a, getattr(p.escenarios.respuesta_vpp, e))
            else:
                recs = [r for h in con for r in h.recomendaciones if (r.codigo, r.subproducto) == clave]
                g = sum(getattr(r.impacto.kwh_mes, e) for r in recs) * p.ventanas.nino.meses * a / 1e6
                w = sum(getattr(r.impacto.w_20h, e) for r in recs) * a / 1e6
            gwh[e] = r6(reglas.escalar(g, esc.por_100k, n))
            mw[e] = r6(reglas.escalar(w, esc.por_100k, n))
        aporte.append({"codigo": pr.codigo, "subproducto": pr.subproducto, "nombre_display": pr.nombre_display,
                       "tipo_impacto": pr.tipo_impacto, "hogares_objetivo_n": len(con),
                       "gwh_por_100k": gwh, "mw_por_100k": mw})

    return KpisNino.model_validate({
        "ventana_nino": p.ventanas.nino.model_dump(), "escala_principal": "por_100k", "kpis": kpis,
        "sensibilidad_alza": sens_alza, "sensibilidad_vpp": sens_vpp, "aporte_por_producto": aporte,
    })


def _segmentos(hogares: list[Hogar]) -> SegmentosArchivo:
    por_id = {h.id_service: h for h in hogares}
    dias = {h.id_service: h.calidad.dias_completos_n for h in hogares}
    n_dias = {a: round(sum(por_id[i].segmento.prop_arquetipos.get(a, 0) * dias[i] for i in IDS))
              for a, *_ in ARQUETIPOS}
    n_curvas = sum(dias.values())
    # k = 4 elegido: la mayor silueta.
    k_evaluados = [{"k": k, "silueta": s} for k, s in zip(range(3, 9), [0.21, 0.27, 0.24, 0.22, 0.19, 0.18])]

    arquetipos = []
    for a, nombre, *_ in ARQUETIPOS:
        curva = [r4(v) for v in FORMAS[a]]
        arquetipos.append({"id": a, "nombre": nombre, "n_dias": n_dias[a],
                           "pct_dias": r4(100 * n_dias[a] / n_curvas), "hora_pico": int(np.argmax(FORMAS[a])),
                           "curva_norm_24h": curva})

    segmentos = []
    for s, (a, ids) in SEGMENTOS.items():
        totales = np.array([por_id[i].usos.perfil_24h_kwh.total for i in ids])
        segmentos.append({
            "id": s, "nombre": dict((x, n) for x, n, *_ in ARQUETIPOS)[a], "arquetipo": a, "hogares": ids,
            "n_hogares": len(ids), "curva_kwh_24h": [r4(v) for v in totales.mean(axis=0)],
            "kwh_dia_mediana": r4(np.median([por_id[i].metricas.kwh_dia for i in ids])),
            "w_permanente_mediana": r4(np.median([por_id[i].metricas.w_permanente for i in ids])),
        })

    curva_media = np.array([h.usos.perfil_24h_kwh.total for h in hogares]).mean(axis=0)
    estacional = 1 + 0.06 * np.sin(np.arange(18) * 2 * np.pi / 12)
    n_mes = [17 if m < "2025-10" else 22 for m in MESES]
    laboral = curva_media * np.where((np.arange(24) >= 9) & (np.arange(24) <= 16), 0.92, 1.02)
    no_laboral = curva_media * np.where((np.arange(24) >= 9) & (np.arange(24) <= 16), 1.15, 0.97)

    tabla = pd.DataFrame({
        "kwh_dia": [h.metricas.kwh_dia for h in hogares],
        "w_permanente": [h.metricas.w_permanente for h in hogares],
        "e_punta_pct": [h.metricas.e_punta_pct for h in hogares],
        "f_flex_pct": [h.metricas.f_flex_pct for h in hogares],
        "r_proyectado": [h.meta_creg.r_proyectado for h in hogares],
        "p_mora": [h.pago.p_mora for h in hogares],
        "prop_subsidio_pct": [h.metricas.prop_subsidio_pct for h in hogares],
        "ice": [h.ice.total for h in hogares],
    }, dtype=float)[VARIABLES_CORR]
    spearman = tabla.corr(method="spearman").to_numpy()  # eliminación por pares

    return SegmentosArchivo.model_validate({
        "metodo": {"unidad": "dia_hogar", "n_curvas": n_curvas, "k_evaluados": k_evaluados, "k_elegido": 4,
                   "silueta": 0.27, "estabilidad_ari_media": 0.86},
        "curva_referencia_reto": {"valle": {"hora": 4, "kwh": 0.12}, "pico": {"hora": 20, "kwh": 0.30}},
        "arquetipos": arquetipos,
        "segmentos": segmentos,
        "patrones_portafolio": {
            "meses": MESES, "n_hogares_mes": n_mes,
            "kwh_dia_promedio_mes": [r4(curva_media.sum() * f) for f in estacional],
            "heatmap_mes_hora_kwh": [[r4(v * f) for v in curva_media] for f in estacional],
            "laboral_24h": [r4(v) for v in laboral], "no_laboral_24h": [r4(v) for v in no_laboral],
        },
        "correlaciones": {"variables": VARIABLES_CORR,
                          "spearman": [[None if np.isnan(v) else r4(v) for v in fila] for fila in spearman]},
    })


def _validacion(hogares: list[Hogar], segmentos: SegmentosArchivo, anclas: Anclas, p) -> Validacion:
    from scipy.stats import spearmanr

    base = [h.ice.total for h in hogares]
    terciles = np.argsort(np.argsort(base)) * 3 // len(base)
    robustez = []
    for juego, pesos in p.ice.pesos_robustez:
        alt = [reglas.ice_total(h.ice.cb, h.ice.pf, h.ice.mm, h.ice.sp, pesos)[0] for h in hogares]
        t_alt = np.argsort(np.argsort(alt)) * 3 // len(alt)
        robustez.append({"juego": juego, "spearman": r4(spearmanr(base, alt).statistic),
                         "cambian_tercil_n": int((terciles != t_alt).sum())})

    pct_capa = {k: r4(np.mean([getattr(h.usos.pct, k) for h in hogares]))
                for k in ("permanente", "alta_potencia", "motores", "resto")}
    horas = [round(h.calidad.dias_completos_n * 24) for h in hogares]
    por_producto = {}
    for h in hogares:
        for r in h.recomendaciones:
            por_producto[r.nombre_display] = por_producto.get(r.nombre_display, 0) + 1
    variables = ["mora_previa", "atraso_previo_dias", "intereses_mora_cop",
                 "factura_relativa", "prop_subsidio", "pago_digital_previo"]
    coefs = [0.82, 0.41, 0.33, 0.18, -0.12, -0.25]

    return Validacion.model_validate({
        "etl": {"facturas_n": 330, "facturas_validas_n": 306, "ratio_dup_concepts": 3.0, "facturas_ratio_no_3_n": 0,
                "pct_facturas_suma_ok": 74.5, "ratio_dup_platform_payments": 3.0, "horas_n": sum(horas),
                "huecos_internos_pct": 0.0, "duplicados_n": 0, "join_dias_mora_ok_n": 30},
        "ciclos": {"desfase_L_dias": 3, "ciclos_n": sum(h.meta_creg.n_ciclos or 12 for h in hogares),
                   "error_mediano_pct": r4(np.median([h.calidad.conciliacion_error_mediano_pct for h in hogares])),
                   "pct_ciclos_bajo_5": 81.5,
                   "ciclos_fuera_n": sum(h.calidad.ciclos_fuera_tolerancia_n for h in hogares)},
        "nilm": {"max_error_cierre_kwh": 0.0, "valores_negativos_n": 0, "pct_energia_capa": pct_capa,
                 "pct_ap_en_franjas": 78.0, "pct_motores_madrugada": 6.5},
        "perfiles": {"k_evaluados": segmentos.metodo.model_dump()["k_evaluados"], "k_elegido": 4,
                     "silueta": segmentos.metodo.silueta, "ari_media": 0.86, "ari_min": 0.74},
        "linea_base": {"cvrmse_pct": 21.4, "sesgo_pct": -1.3, "dias_evaluados_n": 7820},
        "mora": {
            "etiquetas": {"base": {"n": 290, "positivos_n": 128, "tasa": r4(128 / 290)},
                          "severidad": {"n": 290, "positivos_n": 52, "tasa": r4(52 / 290),
                                        "por_condicion": {"atraso_30_n": 24, "dias_mora_n": 30,
                                                          "intereses_siguiente_n": 18}}},
            "censuradas_n": 16, "modelo_elegido": "logistica_l2", "variables": variables,
            "coeficientes": [{"variable": v, "coef": c, "odds_ratio": r4(np.exp(c))} for v, c in zip(variables, coefs)],
            "auc_logo": {"valor": 0.74, "ic95": (0.66, 0.81)},
            "auc_regla_base": {"valor": 0.67, "ic95": (0.59, 0.75)},
            "auc_temporal": 0.71, "brier": 0.198, "brier_regla_base": 0.221,
            "calibracion": [{"bin": k, "p_media": pm, "obs": ob, "n": 58}
                            for k, (pm, ob) in enumerate([(0.18, 0.16), (0.32, 0.35), (0.44, 0.42),
                                                          (0.56, 0.58), (0.71, 0.69)], start=1)],
            "auc_logo_severidad": 0.69,
            "umbrales": {"p_amarillo": p.umbrales.p_amarillo, "p_rojo": p.umbrales.p_rojo},
        },
        "ice": {"robustez": robustez, "anclas": anclas.model_dump()},
        "recomendador": {"por_producto_n": por_producto,
                         "hogares_con_3_n": sum(len(h.recomendaciones) == 3 for h in hogares)},
        "cobertura": {"pct_global": r4(np.mean([h.calidad.cobertura_18m_pct for h in hogares])),
                      "horas_min": min(horas), "horas_max": max(horas)},
    })


# --- Serialización (§6.1: UTF-8, JSON con indentación 2, CSV con «,» y punto decimal) ---
def _json(modelo) -> bytes:
    return (json.dumps(modelo.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _csv(filas: list[FilaIceTabla]) -> bytes:
    buf = io.StringIO()
    pd.DataFrame([f.model_dump() for f in filas]).to_csv(buf, index=False, lineterminator="\n")
    return buf.getvalue().encode("utf-8")


def _serializar(artefactos: Artefactos) -> dict[str, bytes]:
    """Bytes de los 6 archivos, en el orden de §6.1."""
    return {
        "manifest.json": _json(artefactos.manifest),
        "ice_tabla.csv": _csv(artefactos.ice_tabla),
        "hogares.json": _json(artefactos.hogares),
        "segmentos.json": _json(artefactos.segmentos),
        "kpis_nino.json": _json(artefactos.kpis_nino),
        "validacion.json": _json(artefactos.validacion),
    }


def _git_sha() -> str | None:
    try:
        salida = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo_root(),
                                capture_output=True, text=True, check=True)
        return salida.stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def generar_mock(seed: int = 42) -> Artefactos:
    rng = np.random.default_rng(seed)
    p = parametros_por_defecto()
    # Umbrales del mock (§6.2.1): 0,30 · 0,55.
    p = p.model_copy(update={"umbrales": p.umbrales.model_copy(update={"p_amarillo": 0.30, "p_rojo": 0.55})})

    hogares, anclas = _hogares(rng, p)
    p = p.model_copy(update={"ice": p.ice.model_copy(update={"anclas": anclas})})
    segmentos = _segmentos(hogares)
    datos = {
        "ice_tabla": [_fila_ice(h) for h in hogares],
        "hogares": HogaresArchivo(contract_version="1.0.0", hogares=hogares),
        "segmentos": segmentos,
        "kpis_nino": _kpis(hogares, p),
        "validacion": _validacion(hogares, segmentos, anclas, p),
    }
    registros = {
        "ice_tabla.csv": len(datos["ice_tabla"]),
        "hogares.json": len(hogares),
        "segmentos.json": len(segmentos.segmentos),
        "kpis_nino.json": 9,
        "validacion.json": len(Validacion.model_fields),
    }
    manifest = {
        "contract_version": "1.0.0", "modo": "mock", "generado_en": datetime.now().astimezone().isoformat(),
        "git_sha": _git_sha(), "semilla": seed, "fecha_corte": p.mora.corte.isoformat(), "n_hogares": len(hogares),
        "modulos": {m: "mock" for m in ("etl", "ciclos", "nilm", "perfiles", "linea_base", "meta_creg",
                                         "mora", "ice", "recomendador", "kpis")},
        "parametros": p.model_dump(mode="json"), "archivos": [], "advertencias": [ADVERTENCIA],
    }
    provisional = Artefactos(manifest=Manifest.model_validate(manifest), **datos)
    contenido = _serializar(provisional)
    manifest["archivos"] = [
        {"nombre": nombre, "sha256": hashlib.sha256(contenido[nombre]).hexdigest(),
         "bytes": len(contenido[nombre]), "registros": registros[nombre]}
        for nombre in registros
    ]
    return Artefactos(manifest=Manifest.model_validate(manifest), **datos)


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera artefactos sintéticos del contrato v1.0.0 (§6.10).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="artifacts/mock")
    args = parser.parse_args()

    out = Path(args.out)
    out = out if out.is_absolute() else repo_root() / out
    out.mkdir(parents=True, exist_ok=True)
    for nombre, contenido in _serializar(generar_mock(args.seed)).items():
        (out / nombre).write_bytes(contenido)
    print(f"Mock generado (semilla {args.seed}): 6 archivos en {out}")


if __name__ == "__main__":
    main()
