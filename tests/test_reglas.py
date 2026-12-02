"""Pruebas de contract/reglas.py (docs/03 §6.8, T0.6)."""
import copy

import numpy as np
import pytest

from contract import reglas
from contract.parametros import PRODUCTOS, parametros_por_defecto
from contract.schemas import Equivalencias, Hogar, KpiBloque, Pesos

P = parametros_por_defecto()
# Umbrales del mock (§6.2.1): p_amarillo 0,30 · p_rojo 0,55 · tau 0,25 · r 0,90/1,10.
U = P.umbrales.model_copy(update={"p_amarillo": 0.30, "p_rojo": 0.55})
PESOS = P.ice.pesos

# --- Constructor de hogares para las pruebas (basado en el ejemplo H07 de §6.4) ---
_Z = [0.0] * 24


def _rec(prioridad, codigo, subproducto, tipo, kwh=(0, 0, 0), w=(0, 0, 0)):
    def esc(v):
        return {"bajo": v[0], "base": v[1], "alto": v[2]}

    return {
        "prioridad": prioridad, "codigo": codigo, "subproducto": subproducto,
        "nombre_display": reglas.nombre_display(codigo, subproducto), "tipo_impacto": tipo,
        "senal": {"metrica": "b_ratio", "valor": 1.0, "referencia": 1.1, "unidad": "x", "texto": "t"},
        "accion": "a",
        "impacto": {"kwh_mes": esc(kwh), "cop_mes": esc((0, 0, 0)), "w_20h": esc(w)},
    }


_BASE = {
    "id_service": "H07",
    "segmento": {"id": "S3", "nombre": "Pico nocturno", "arquetipo_dominante": "A3",
                 "prop_arquetipos": {"A3": 1.0}, "tercil_consumo": "alto", "referencia_cb": "segmento"},
    "ice": {"total": 42.34, "ranking": 1, "cb": 35.0, "pf": 48.2, "mm": 12.7, "sp": 69.0,
            "pesos_aplicados": {"cb": 0.30, "pf": 0.25, "mm": 0.20, "sp": 0.25}},
    "metricas": {"kwh_dia": 7.9, "kwh_mes": 237.0, "w_permanente": 130.0, "w_referencia_cb": 90.0,
                 "b_ratio": 1.4444, "motores_rel": 1.05, "e_punta_pct": 19.5, "f_flex_pct": 18.0,
                 "diurna_pct": 24.0, "kw_20h": 0.62, "cv_factura": 0.18, "prop_subsidio_pct": 9.8,
                 "reactiva_cop_12m": 0, "horas_reactiva_pct": 1.2},
    "semaforo": {"final": "rojo", "meta": "rojo", "pago": "rojo", "motivo": "ambos"},
    "meta_creg": {"aplica": True, "motivo_na": None, "metodo_meta": "12_ciclos", "n_ciclos": 12,
                  "dias_validos": 365, "meta_kwh_dia": 6.8, "piso_aplicado": False,
                  "banda_90_kwh_dia": 6.12, "banda_110_kwh_dia": 7.48,
                  "consumo_dic_ene_obs_kwh_dia": 7.6, "tendencia": 1.0395,
                  "metodo_proyeccion": "interanual", "proyeccion_dic_ene_kwh_dia": 7.9,
                  "r_proyectado": 1.1618, "exceso_kwh_mes": 12.6, "tarifa_ref_cop_kwh": 850,
                  "recargo_proyectado_cop_mes": 0.0},
    "pago": {"etiqueta_activa": "base", "p_mora": 0.31, "p_mora_base": 0.31, "p_mora_severidad": 0.12,
             "modelo": "logistica_l2", "factura_ref_cop_mes": 100000, "delta_f_recargo": 0.0,
             "delta_f_base": 0.20, "factura_proyectada_cop_mes": 120000,
             "cartera_expuesta_cop": 37200, "en_riesgo_base": False},
    "usos": {"pct": {"permanente": 40.0, "alta_potencia": 10.0, "motores": 10.0, "resto": 40.0},
             "kwh_mes": {"permanente": 94.8, "alta_potencia": 23.7, "motores": 23.7, "resto": 94.8},
             "autogeneracion_pct": 0.0, "inyeccion_kwh_mes": 0.0,
             "perfil_24h_kwh": {k: _Z for k in
                                ["permanente", "alta_potencia", "motores", "resto", "total", "inyeccion"]}},
    "vpp": {"elegible": True, "kw_ventana": 0.50, "kw_flex": 0.09,
            "w_evento": {"bajo": 50.0, "base": 75.0, "alto": 90.0}},
    "recomendaciones": [],
    "calidad": {"cobertura_18m_pct": 99.99, "huecos_internos_pct": 0.0, "duplicados_n": 0,
                "inicio_serie": "2025-04", "fin_serie": "2026-09", "dias_completos_n": 541,
                "conciliacion_error_mediano_pct": 3.1, "ciclos_fuera_tolerancia_n": 1,
                "nilm_cierre_ok": True},
}


def hogar(id_service="H07", recomendaciones=(), pago=None, vpp=None, recargo=0.0) -> Hogar:
    d = copy.deepcopy(_BASE)
    d["id_service"] = id_service
    d["recomendaciones"] = list(recomendaciones)
    d["pago"].update(pago or {})
    d["vpp"].update(vpp or {})
    d["meta_creg"]["recargo_proyectado_cop_mes"] = recargo
    return Hogar.model_validate(d)


# --- delta_f y factura_proyectada ---------------------------------------------
def test_delta_f_suma_recargo_y_alza():
    assert reglas.delta_f(0.096, 0.20) == pytest.approx(0.296)
    assert reglas.delta_f(0.0, 0.0) == 0.0


def test_factura_proyectada():
    assert reglas.factura_proyectada(145000, 0.20, 13923) == pytest.approx(187923)
    assert reglas.factura_proyectada(0, 0.20, 0) == 0


# --- semaforo_meta: empates en r_verde y r_rojo ---------------------------------
@pytest.mark.parametrize("r, esperado", [
    (None, "na"),
    (0.0, "verde"),
    (0.8999, "verde"),
    (0.90, "amarillo"),   # empate en r_verde: r < r_verde es falso
    (1.0, "amarillo"),
    (1.10, "amarillo"),   # empate en r_rojo: r ≤ r_rojo
    (1.1001, "rojo"),
])
def test_semaforo_meta(r, esperado):
    assert reglas.semaforo_meta(r, U) == esperado


# --- semaforo_pago: τ exacto y empates en p_amarillo y p_rojo ---------------------
@pytest.mark.parametrize("p, df, esperado", [
    (0.55, 0.0, "rojo"),        # empate en p_rojo
    (0.5499, 0.0, "amarillo"),
    (0.30, 0.25, "rojo"),       # empate en p_amarillo y τ exacto
    (0.30, 0.2499, "amarillo"),
    (0.2999, 0.25, "amarillo"), # solo τ exacto
    (0.2999, 0.2499, "verde"),
    (0.0, 0.0, "verde"),
    (0.90, 0.90, "rojo"),
])
def test_semaforo_pago(p, df, esperado):
    assert reglas.semaforo_pago(p, df, U) == esperado


def test_tau_exacto_via_delta_f():
    """ΔF = recargo + alza que cae justo en τ cuenta como ≥ τ."""
    df = reglas.delta_f(0.05, 0.20)
    assert reglas.en_riesgo(0.30, df, U) is True
    assert reglas.semaforo_pago(0.30, df, U) == "rojo"


@pytest.mark.parametrize("p, df, esperado", [
    (0.30, 0.25, True),     # empates en p_amarillo y τ
    (0.2999, 0.25, False),
    (0.30, 0.2499, False),
    (0.99, 0.0, False),     # p alto sin ΔF no es «en riesgo»
])
def test_en_riesgo(p, df, esperado):
    assert reglas.en_riesgo(p, df, U) is esperado


# --- semaforo_final ---------------------------------------------------------------
@pytest.mark.parametrize("meta, pago, color, motivo", [
    ("verde", "verde", "verde", "ninguno"),
    ("rojo", "verde", "rojo", "meta"),
    ("verde", "rojo", "rojo", "pago"),
    ("rojo", "amarillo", "rojo", "meta"),
    ("amarillo", "rojo", "rojo", "pago"),
    ("rojo", "rojo", "rojo", "ambos"),
    ("amarillo", "amarillo", "amarillo", "ambos"),
    ("na", "verde", "verde", "ninguno"),
    ("na", "amarillo", "amarillo", "pago"),
    ("na", "rojo", "rojo", "pago"),
])
def test_semaforo_final(meta, pago, color, motivo):
    assert reglas.semaforo_final(meta, pago) == (color, motivo)


# --- ice_total: con meta y con mm nulo ----------------------------------------------
def test_ice_total_con_meta():
    total, aplicados = reglas.ice_total(35.0, 48.2, 12.7, 69.0, PESOS)
    assert total == pytest.approx(42.34)  # ejemplo H07 de §6.4 (42,3)
    assert aplicados == PESOS


def test_ice_total_mm_nulo_reparte_pesos():
    total, aplicados = reglas.ice_total(40.0, 60.0, None, 80.0, PESOS)
    assert aplicados.cb == pytest.approx(0.375)
    assert aplicados.pf == pytest.approx(0.3125)
    assert aplicados.mm == 0.0
    assert aplicados.sp == pytest.approx(0.3125)
    assert sum(aplicados.model_dump().values()) == pytest.approx(1.0)
    assert total == pytest.approx(0.375 * 40 + 0.3125 * 60 + 0.3125 * 80)


def test_ice_total_mm_cero_no_es_nulo():
    """mm = 0 (meta muy excedida) sí cuenta con su peso; no se confunde con None."""
    total, aplicados = reglas.ice_total(100.0, 100.0, 0.0, 100.0, PESOS)
    assert aplicados == PESOS
    assert total == pytest.approx(80.0)


def test_ice_total_no_modifica_pesos_de_entrada():
    pesos = Pesos(cb=0.30, pf=0.25, mm=0.20, sp=0.25)
    reglas.ice_total(1, 1, None, 1, pesos)
    assert pesos == Pesos(cb=0.30, pf=0.25, mm=0.20, sp=0.25)


# --- umbrales_recalibrados ------------------------------------------------------------
def test_umbrales_recalibrados_usa_pisos():
    p = [0.01, 0.05, 0.10, 0.12, 0.15, 0.18]
    assert reglas.umbrales_recalibrados(p, P.umbrales) == (0.20, 0.50)


def test_umbrales_recalibrados_usa_cuantiles_lineales():
    p = np.linspace(0.10, 0.95, 22)
    pa, pr = reglas.umbrales_recalibrados(p, P.umbrales)
    assert pa == pytest.approx(np.quantile(p, 1 / 3))
    assert pr == pytest.approx(np.quantile(p, 2 / 3))
    assert pa > 0.20 and pr > 0.50


def test_umbrales_recalibrados_empate_p_rojo_igual_p_amarillo():
    """Si p_rojo ≤ p_amarillo → p_rojo = p_amarillo + 0,10."""
    pa, pr = reglas.umbrales_recalibrados([0.6] * 22, P.umbrales)
    assert pa == pytest.approx(0.6)
    assert pr == pytest.approx(0.7)


# --- nombre_display: combinaciones válidas e inválidas -------------------------------
@pytest.mark.parametrize("producto", PRODUCTOS)
def test_nombre_display_validas(producto):
    assert reglas.nombre_display(producto.codigo, producto.subproducto) == producto.nombre_display


@pytest.mark.parametrize("codigo, subproducto", [
    ("EFICIENCIA", "RECAMBIO_EFICIENTE"),
    ("EPM_A_TU_PUERTA", None),
    ("SOLAR_COMUNITARIA", None),
    ("SOLAR", "CENTRAL_VIRTUAL"),
    ("PREPAGO", "MANTENIMIENTO_REACTIVA"),
    ("NO_EXISTE", None),
])
def test_nombre_display_invalidas(codigo, subproducto):
    with pytest.raises(ValueError):
        reglas.nombre_display(codigo, subproducto)


def test_tabla_productos_tiene_7_combinaciones_unicas():
    assert len(PRODUCTOS) == 7
    assert len({(p.codigo, p.subproducto) for p in PRODUCTOS}) == 7
    assert sum(p.tipo_impacto == "evento" for p in PRODUCTOS) == 1


# --- mw_evento ----------------------------------------------------------------------
CV = _rec(1, "SOLAR_COMUNITARIA", "CENTRAL_VIRTUAL", "evento")
EF = _rec(1, "EFICIENCIA", None, "estructural", kwh=(2, 3, 4), w=(10, 20, 30))


def test_mw_evento_solo_cuenta_hogares_con_central_virtual():
    con_cv = hogar("H01", [CV], vpp={"kw_flex": 0.09, "kw_ventana": 0.50})
    sin_cv = hogar("H02", [EF], vpp={"kw_flex": 5.0, "kw_ventana": 5.0})
    # mín(0,09; 0,15 × 0,50 = 0,075) = 0,075 kW × 0,10 / 1000
    assert reglas.mw_evento([con_cv, sin_cv], 0.10, 0.15) == pytest.approx(0.075 * 0.10 / 1000)


def test_mw_evento_limitado_por_kw_flex():
    h = hogar("H01", [CV], vpp={"kw_flex": 0.05, "kw_ventana": 1.0})
    assert reglas.mw_evento([h], 1.0, 0.20) == pytest.approx(0.05 / 1000)


def test_mw_evento_sin_hogares():
    assert reglas.mw_evento([], 0.5, 0.15) == 0


# --- escalar -------------------------------------------------------------------------
def test_escalar_numero_y_conteo():
    assert reglas.escalar(2.2, 100_000) == pytest.approx(10_000.0)
    assert reglas.escalar(3, 100_000, es_conteo=True) == round(3 * 100_000 / 22)
    assert isinstance(reglas.escalar(3, 100_000, es_conteo=True), int)


def test_escalar_kpi_bloque_mantiene_pct():
    b = KpiBloque(
        gwh_ahorrados=0.001, mw_estructurales=0.0002, mw_evento_vpp=0.0001, mwh_evento_vpp=0.0003,
        valor_evento_vpp_cop=284.0, cartera_expuesta_cop=1_000_000.0,
        clientes_en_riesgo_n=7, clientes_en_riesgo_pct=31.8182,
        equivalencias=Equivalencias(horas_demanda_nacional=0.0001, dias_termica=0.00001),
    )
    e = reglas.escalar(b, 100_000)
    f = 100_000 / 22
    assert e.gwh_ahorrados == pytest.approx(0.001 * f)
    assert e.mw_estructurales == pytest.approx(0.0002 * f)
    assert e.mw_evento_vpp == pytest.approx(0.0001 * f)
    assert e.mwh_evento_vpp == pytest.approx(0.0003 * f)
    assert e.valor_evento_vpp_cop == pytest.approx(284.0 * f)
    assert e.cartera_expuesta_cop == pytest.approx(1_000_000.0 * f)
    assert e.clientes_en_riesgo_n == round(7 * f)
    assert e.clientes_en_riesgo_pct == 31.8182  # intensiva: idéntica
    assert e.equivalencias.horas_demanda_nacional == pytest.approx(0.0001 * f)
    assert e.equivalencias.dias_termica == pytest.approx(0.00001 * f)


# --- kpis_bloque (§7.10) ----------------------------------------------------------------
def test_kpis_bloque_calculo_completo():
    h1 = hogar("H01", [EF, _rec(2, "SOLAR_COMUNITARIA", "CENTRAL_VIRTUAL", "evento", w=(99, 99, 99))],
               pago={"p_mora": 0.40, "delta_f_recargo": 0.05, "factura_ref_cop_mes": 100_000},
               vpp={"kw_flex": 0.09, "kw_ventana": 0.50}, recargo=5_000)
    h2 = hogar("H02", [EF],
               pago={"p_mora": 0.10, "delta_f_recargo": 0.0, "factura_ref_cop_mes": 200_000})
    params = P.model_copy(update={"umbrales": U})
    b = reglas.kpis_bloque([h1, h2], "base", 0.20, params)

    a, r = 0.10, 0.15  # adopción y respuesta base
    # Solo impactos estructurales: 3 kWh y 20 W por hogar (la Central Virtual no suma aquí).
    assert b.gwh_ahorrados == pytest.approx((3 + 3) * 5 * a / 1e6)
    assert b.mw_estructurales == pytest.approx((20 + 20) * a / 1e6)
    mw = min(0.09, r * 0.50) * a / 1000
    assert b.mw_evento_vpp == pytest.approx(mw)
    assert b.mwh_evento_vpp == pytest.approx(mw * 3)
    assert b.valor_evento_vpp_cop == pytest.approx(mw * 3 * 1000 * 946.6)
    # H01: p 0,40 ≥ 0,30 y ΔF 0,25 ≥ τ → en riesgo; H02 no.
    assert b.clientes_en_riesgo_n == 1
    assert b.clientes_en_riesgo_pct == pytest.approx(100 / 22)
    assert b.cartera_expuesta_cop == pytest.approx(0.40 * (100_000 * 1.2 + 5_000) + 0.10 * 200_000 * 1.2)
    assert b.equivalencias.horas_demanda_nacional == pytest.approx(b.gwh_ahorrados * 24 / 262)
    assert b.equivalencias.dias_termica == pytest.approx(b.gwh_ahorrados / 100)


def test_kpis_bloque_riesgo_igual_en_los_3_escenarios():
    h = hogar("H01", [EF], pago={"p_mora": 0.40, "delta_f_recargo": 0.05})
    params = P.model_copy(update={"umbrales": U})
    n = {e: reglas.kpis_bloque([h], e, 0.20, params).clientes_en_riesgo_n for e in ("bajo", "base", "alto")}
    assert n == {"bajo": 1, "base": 1, "alto": 1}


def test_kpis_bloque_escenarios_ordenados():
    h = hogar("H01", [EF, CV], vpp={"kw_flex": 0.5, "kw_ventana": 1.0})
    params = P.model_copy(update={"umbrales": U})
    g = [reglas.kpis_bloque([h], e, 0.20, params) for e in ("bajo", "base", "alto")]
    assert g[0].gwh_ahorrados < g[1].gwh_ahorrados < g[2].gwh_ahorrados
    assert g[0].mw_evento_vpp < g[1].mw_evento_vpp < g[2].mw_evento_vpp


def test_kpis_bloque_alza_cambia_riesgo():
    """Sensibilidad: con alza 0 el hogar no llega a τ; con 20 % sí."""
    h = hogar("H01", [EF], pago={"p_mora": 0.40, "delta_f_recargo": 0.05})
    params = P.model_copy(update={"umbrales": U})
    assert reglas.kpis_bloque([h], "base", 0.0, params).clientes_en_riesgo_n == 0
    assert reglas.kpis_bloque([h], "base", 0.20, params).clientes_en_riesgo_n == 1
