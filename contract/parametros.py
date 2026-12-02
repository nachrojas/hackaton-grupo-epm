"""Valores por defecto del contrato (docs/03 §6.2.1) y tabla de productos (§6.1)."""
from datetime import date
from pathlib import Path
from typing import NamedTuple

from contract.schemas import (
    Bootstrap,
    Creg,
    Efectos,
    Escalas,
    Escenarios,
    General,
    Mercado,
    Parametros,
    ParametrosIce,
    ParametrosLineaBase,
    ParametrosMora,
    ParametrosNilm,
    ParametrosPerfiles,
    ParametrosRecomendador,
    ParametrosVpp,
    Periodo,
    PesosRobustez,
    Pesos,
    PorEscenario,
    Solar,
    Umbrales,
    Ventanas,
    VentanaNino,
)


def repo_root() -> Path:
    """Devuelve la raíz del repositorio (carpeta que contiene pyproject.toml)."""
    return Path(__file__).resolve().parents[1]


class Producto(NamedTuple):
    codigo: str
    subproducto: str | None
    nombre_display: str
    tipo_impacto: str


# Combinaciones válidas (§6.1). Es el único lugar donde se definen.
PRODUCTOS: tuple[Producto, ...] = (
    Producto("EFICIENCIA", None, "EFICIENCIA · Diagnóstico Energético", "estructural"),
    Producto("EPM_A_TU_PUERTA", "RECAMBIO_EFICIENTE",
             "EPM_A_TU_PUERTA · Recambio Eficiente (Nevera A)", "estructural"),
    Producto("EPM_A_TU_PUERTA", "MANTENIMIENTO_REACTIVA",
             "EPM_A_TU_PUERTA · Corrección Reactiva", "estructural"),
    Producto("SOLAR_COMUNITARIA", "CENTRAL_VIRTUAL",
             "SOLAR_COMUNITARIA · Pico Cero EPM (Central Virtual)", "evento"),
    Producto("SOLAR", None, "SOLAR · Paneles en Techo", "estructural"),
    Producto("SOLAR_BATERIAS", None, "SOLAR_BATERIAS · Paneles + Baterías", "estructural"),
    Producto("PREPAGO", None, "PREPAGO · Energía Prepago", "estructural"),
)


def parametros_por_defecto() -> Parametros:
    """`p` del pipeline (§7.0) con los valores de §6.2.1.

    `ice.anclas` queda en None: se calculan sobre los 22 hogares (§7.8).
    `p_amarillo` y `p_rojo` arrancan en sus pisos (0,20 · 0,50); mora.py los
    reemplaza por los recalibrados (§7.7) y el mock usa 0,30 · 0,55.
    """
    return Parametros(
        ice=ParametrosIce(
            pesos=Pesos(cb=0.30, pf=0.25, mm=0.20, sp=0.25),
            anclas=None,
            pesos_robustez=PesosRobustez(
                iguales=Pesos(cb=0.25, pf=0.25, mm=0.25, sp=0.25),
                energia=Pesos(cb=0.35, pf=0.20, mm=0.30, sp=0.15),
                pago=Pesos(cb=0.20, pf=0.20, mm=0.15, sp=0.45),
            ),
        ),
        umbrales=Umbrales(
            r_verde=0.90,
            r_rojo=1.10,
            p_amarillo_min=0.20,
            p_rojo_min=0.50,
            p_amarillo=0.20,
            p_rojo=0.50,
            tau=0.25,
        ),
        escenarios=Escenarios(
            alza_base=0.20,
            # Grilla generada directo en _pct: k × 2,5 para k = 0…16 (0,0 a 40,0).
            alza_pct=[k * 2.5 for k in range(17)],
            adopcion=PorEscenario(bajo=0.05, base=0.10, alto=0.20),
            respuesta_vpp=PorEscenario(bajo=0.10, base=0.15, alto=0.20),
        ),
        efectos=Efectos(
            EFICIENCIA=PorEscenario(bajo=0.02, base=0.03, alto=0.045),
            RECAMBIO_EFICIENTE=PorEscenario(bajo=0.40, base=0.45, alto=0.50),
            PREPAGO=PorEscenario(bajo=0.07, base=0.10, alto=0.14),
            MANTENIMIENTO_REACTIVA=1.0,
        ),
        solar=Solar(kwh_por_kwp_dia=4.0, kwp_max=3.0, bateria_kwh_util=5.0),
        creg=Creg(
            piso_subsistencia_kwh_mes=130.0,
            factor_recargo=1.30,
            bandas=(0.90, 1.10),
            periodo_meta=Periodo(inicio=date(2025, 9, 1), fin=date(2026, 8, 31)),
            min_dias_meta=180,
        ),
        mora=ParametrosMora(
            etiqueta_activa="base",
            severidad_dias=30,
            corte=date(2026, 9, 14),
            corte_temporal=date(2026, 4, 1),
            bootstrap_reps=1000,
        ),
        nilm=ParametrosNilm(
            horas_base=[1, 2, 3, 4],
            cuantil_base=0.20,
            fp_motor=0.80,
            ap_z=3.0,
            ap_min_kwh=0.30,
        ),
        ventanas=Ventanas(
            punta=[18, 19, 20],
            hora_mw=20,
            diurna=list(range(9, 16)),  # 9–15 h
            temporada_ref=Periodo(inicio=date(2025, 12, 1), fin=date(2026, 1, 31)),
            nino=VentanaNino(inicio="2026-12", fin="2027-04", meses=5),
        ),
        perfiles=ParametrosPerfiles(
            k_rango=list(range(3, 9)),  # 3–8
            n_init=20,
            muestra_silueta=5000,
            bootstrap=Bootstrap(n=20, frac=0.80),
        ),
        linea_base=ParametrosLineaBase(dias_comparables=10),
        recomendador=ParametrosRecomendador(
            umbral_b_ratio=1.10,
            umbral_motores_rel=1.10,
            umbral_flex_kw=0.05,
            umbral_f_pct=10,
            solar_kwh_mes_min=195,
            solar_diurna_pct_min=30,
            baterias_e_pct_min=20,
            baterias_sp_min=60,
            prepago_cv_min=0.35,
            reactiva_horas_pct_min=5,
        ),
        vpp=ParametrosVpp(eventos_mes=8, duracion_h=3, fraccion_valor_hogar=0.50),
        mercado=Mercado(
            precio_bolsa_ref_cop_kwh=946.6,
            demanda_nacional_gwh_dia=262,
            termica_gwh_dia=100,
        ),
        escalas=Escalas(muestra_22=22, por_100k=100_000, universo_epm=2_620_000, principal="por_100k"),
        general=General(dias_mes=30),
    )
