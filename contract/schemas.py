"""Modelos Pydantic v2 del contrato de datos v1.0.0 (docs/03 §6.2–6.7).

Aquí se valida la forma de cada archivo (bloque A de `validate`): campos, tipos,
enumeraciones, patrones de ids, longitudes fijas y rangos de un solo campo.
Las reglas que cruzan campos o archivos (sumas, coherencia, publicación) viven
en `contract.validate` (bloques B y C).
"""
from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

CONTRACT_VERSION = "1.0.0"

# Los 6 archivos de artifacts/<modo>/ (§6.1).
ARCHIVOS = (
    "manifest.json",
    "ice_tabla.csv",
    "hogares.json",
    "segmentos.json",
    "kpis_nino.json",
    "validacion.json",
)


class Modelo(BaseModel):
    """Base común: rechaza campos que el contrato no define."""

    model_config = ConfigDict(extra="forbid")


# --- Enumeraciones (§6.1) ---------------------------------------------------
Color = Literal["verde", "amarillo", "rojo"]
ColorMeta = Literal["verde", "amarillo", "rojo", "na"]
Escala = Literal["muestra_22", "por_100k", "universo_epm"]
Escenario = Literal["bajo", "base", "alto"]
Modo = Literal["mock", "parcial", "real"]
Fuente = Literal["real", "mock"]
Etiqueta = Literal["base", "severidad"]
Codigo = Literal[
    "EFICIENCIA", "SOLAR", "SOLAR_COMUNITARIA", "SOLAR_BATERIAS", "EPM_A_TU_PUERTA", "PREPAGO"
]
Subproducto = Literal["RECAMBIO_EFICIENTE", "MANTENIMIENTO_REACTIVA", "CENTRAL_VIRTUAL"]
TipoImpacto = Literal["estructural", "evento"]

# --- Tipos con restricción ----------------------------------------------------
IdHogar = Annotated[str, Field(pattern=r"^H(0[1-9]|1[0-9]|2[0-2])$")]
IdSegmento = Annotated[str, Field(pattern=r"^S[1-9]$")]
IdArquetipo = Annotated[str, Field(pattern=r"^A[1-9]$")]
Mes = Annotated[str, Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]  # AAAA-MM
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Pct = Annotated[float, Field(ge=0, le=100)]
Prob = Annotated[float, Field(ge=0, le=1)]
Hora = Annotated[int, Field(ge=0, le=23)]
Lista24 = Annotated[list[float], Field(min_length=24, max_length=24)]


def _lista(tipo, n: int):
    """Lista de longitud exacta `n`."""
    return Annotated[list[tipo], Field(min_length=n, max_length=n)]


# --- Bloques reutilizables ----------------------------------------------------
class PorEscenario(Modelo):
    bajo: float
    base: float
    alto: float


class Pesos(Modelo):
    cb: float
    pf: float
    mm: float
    sp: float


class Capas(Modelo):
    """Las 4 capas NILM (§7.3)."""

    permanente: float
    alta_potencia: float
    motores: float
    resto: float


class Periodo(Modelo):
    inicio: date
    fin: date


class VentanaNino(Modelo):
    inicio: Mes
    fin: Mes
    meses: int


class KEvaluado(Modelo):
    k: int
    silueta: float


class Anclas(Modelo):
    """[P10, P90] de cada métrica sobre los 22 hogares (§7.8)."""

    b_ratio: tuple[float, float]
    e_punta_pct: tuple[float, float]
    f_flex_pct: tuple[float, float]


# --- 6.2.1 Parámetros ----------------------------------------------------------
class PesosRobustez(Modelo):
    iguales: Pesos
    energia: Pesos
    pago: Pesos


class ParametrosIce(Modelo):
    pesos: Pesos
    anclas: Anclas | None = None  # las calcula ice.py (o el mock) sobre los 22 hogares
    pesos_robustez: PesosRobustez


class Umbrales(Modelo):
    r_verde: float
    r_rojo: float
    p_amarillo_min: float
    p_rojo_min: float
    p_amarillo: float
    p_rojo: float
    tau: float


class Escenarios(Modelo):
    alza_base: float
    alza_pct: list[float]
    adopcion: PorEscenario
    respuesta_vpp: PorEscenario


class Efectos(Modelo):
    EFICIENCIA: PorEscenario
    RECAMBIO_EFICIENTE: PorEscenario
    PREPAGO: PorEscenario
    MANTENIMIENTO_REACTIVA: float


class Solar(Modelo):
    kwh_por_kwp_dia: float
    kwp_max: float
    bateria_kwh_util: float


class Creg(Modelo):
    piso_subsistencia_kwh_mes: float
    factor_recargo: float
    bandas: tuple[float, float]
    periodo_meta: Periodo
    min_dias_meta: int


class ParametrosMora(Modelo):
    etiqueta_activa: Etiqueta
    severidad_dias: int
    corte: date
    corte_temporal: date
    bootstrap_reps: int


class ParametrosNilm(Modelo):
    horas_base: list[int]
    cuantil_base: float
    fp_motor: float
    ap_z: float
    ap_min_kwh: float


class Ventanas(Modelo):
    punta: list[Hora]
    hora_mw: Hora
    diurna: list[Hora]
    temporada_ref: Periodo
    nino: VentanaNino


class Bootstrap(Modelo):
    n: int
    frac: float


class ParametrosPerfiles(Modelo):
    k_rango: list[int]
    n_init: int
    muestra_silueta: int
    bootstrap: Bootstrap


class ParametrosLineaBase(Modelo):
    dias_comparables: int


class ParametrosRecomendador(Modelo):
    umbral_b_ratio: float
    umbral_motores_rel: float
    umbral_flex_kw: float
    umbral_f_pct: float
    solar_kwh_mes_min: float
    solar_diurna_pct_min: float
    baterias_e_pct_min: float
    baterias_sp_min: float
    prepago_cv_min: float
    reactiva_horas_pct_min: float


class ParametrosVpp(Modelo):
    eventos_mes: int
    duracion_h: float
    fraccion_valor_hogar: float


class Mercado(Modelo):
    precio_bolsa_ref_cop_kwh: float
    demanda_nacional_gwh_dia: float
    termica_gwh_dia: float


class Escalas(Modelo):
    muestra_22: int
    por_100k: int
    universo_epm: int
    principal: Escala


class General(Modelo):
    dias_mes: int


class Parametros(Modelo):
    """`p` del pipeline y `manifest.parametros` (§6.2.1)."""

    ice: ParametrosIce
    umbrales: Umbrales
    escenarios: Escenarios
    efectos: Efectos
    solar: Solar
    creg: Creg
    mora: ParametrosMora
    nilm: ParametrosNilm
    ventanas: Ventanas
    perfiles: ParametrosPerfiles
    linea_base: ParametrosLineaBase
    recomendador: ParametrosRecomendador
    vpp: ParametrosVpp
    mercado: Mercado
    escalas: Escalas
    general: General


# --- 6.2 manifest.json -------------------------------------------------------
class Modulos(Modelo):
    etl: Fuente
    ciclos: Fuente
    nilm: Fuente
    perfiles: Fuente
    linea_base: Fuente
    meta_creg: Fuente
    mora: Fuente
    ice: Fuente
    recomendador: Fuente
    kpis: Fuente


class ArchivoManifest(Modelo):
    nombre: str
    sha256: Sha256
    bytes: Annotated[int, Field(ge=0)]
    registros: Annotated[int, Field(ge=0)]


class Manifest(Modelo):
    contract_version: str
    modo: Modo
    generado_en: AwareDatetime
    git_sha: str | None
    semilla: int
    fecha_corte: date
    n_hogares: int
    modulos: Modulos
    parametros: Parametros
    archivos: list[ArchivoManifest]
    advertencias: list[str]


# --- 6.3 ice_tabla.csv (una fila; el orden de los campos es el de las columnas) ---
class FilaIceTabla(Modelo):
    id_service: IdHogar
    segmento_id: IdSegmento
    segmento_nombre: str
    ice: Pct
    ranking: Annotated[int, Field(ge=1, le=22)]
    cb: Pct
    pf: Pct
    mm: Pct | None
    sp: Pct
    semaforo: Color
    semaforo_meta: ColorMeta
    semaforo_pago: Color
    meta_aplica: bool
    meta_kwh_dia: float | None
    r_proyectado: float | None
    p_mora: Prob
    delta_f_base: float
    uso_permanente_pct: float
    uso_alta_potencia_pct: float
    uso_motores_pct: float
    uso_resto_pct: float
    autogeneracion_pct: float
    kw_flex_ventana: float
    producto_1: str | None
    producto_2: str | None
    producto_3: str | None


COLUMNAS_ICE_TABLA = tuple(FilaIceTabla.model_fields)


# --- 6.4 hogares.json --------------------------------------------------------
class Segmento(Modelo):
    id: IdSegmento
    nombre: str
    arquetipo_dominante: IdArquetipo
    prop_arquetipos: dict[IdArquetipo, float]
    tercil_consumo: Literal["bajo", "medio", "alto"]
    referencia_cb: Literal["segmento", "global"]


class Ice(Modelo):
    total: Pct
    ranking: Annotated[int, Field(ge=1, le=22)]
    cb: Pct
    pf: Pct
    mm: Pct | None
    sp: Pct
    pesos_aplicados: Pesos


class Metricas(Modelo):
    kwh_dia: float
    kwh_mes: float
    w_permanente: float
    w_referencia_cb: float
    b_ratio: float
    motores_rel: float
    e_punta_pct: Pct
    f_flex_pct: Pct
    diurna_pct: Pct
    kw_20h: float
    cv_factura: float
    prop_subsidio_pct: Pct
    reactiva_cop_12m: float
    horas_reactiva_pct: float


class Semaforo(Modelo):
    final: Color
    meta: ColorMeta
    pago: Color
    motivo: Literal["meta", "pago", "ambos", "ninguno"]


class MetaCreg(Modelo):
    aplica: bool
    motivo_na: Literal["autogenerador_con_creditos", "sin_180_dias"] | None
    metodo_meta: Literal["12_ciclos", "ciclos_desde_oct2025"] | None
    n_ciclos: int | None
    dias_validos: int | None
    meta_kwh_dia: float | None
    piso_aplicado: bool
    banda_90_kwh_dia: float | None
    banda_110_kwh_dia: float | None
    consumo_dic_ene_obs_kwh_dia: float
    tendencia: float
    metodo_proyeccion: Literal["interanual", "fallback_3m"]
    proyeccion_dic_ene_kwh_dia: float
    r_proyectado: float | None
    exceso_kwh_mes: float
    tarifa_ref_cop_kwh: float
    recargo_proyectado_cop_mes: float


class Pago(Modelo):
    etiqueta_activa: Etiqueta
    p_mora: Prob
    p_mora_base: Prob
    p_mora_severidad: Prob
    modelo: Literal["logistica_l2", "regla_base"]
    factura_ref_cop_mes: Annotated[float, Field(ge=0)]
    delta_f_recargo: float
    delta_f_base: float
    factura_proyectada_cop_mes: float
    cartera_expuesta_cop: float
    en_riesgo_base: bool


class Perfil24h(Modelo):
    permanente: Lista24
    alta_potencia: Lista24
    motores: Lista24
    resto: Lista24
    total: Lista24
    inyeccion: Lista24


class Usos(Modelo):
    pct: Capas
    kwh_mes: Capas
    autogeneracion_pct: float
    inyeccion_kwh_mes: float
    perfil_24h_kwh: Perfil24h


class Vpp(Modelo):
    elegible: bool
    kw_ventana: float
    kw_flex: float
    w_evento: PorEscenario


class Senal(Modelo):
    metrica: str
    valor: float | None  # None en «Diagnóstico preventivo (sin señal dominante)» (§7.9)
    referencia: float | None
    unidad: str
    texto: str


class Impacto(Modelo):
    kwh_mes: PorEscenario
    cop_mes: PorEscenario
    w_20h: PorEscenario


class Recomendacion(Modelo):
    prioridad: Annotated[int, Field(ge=1, le=3)]
    codigo: Codigo
    subproducto: Subproducto | None
    nombre_display: str
    tipo_impacto: TipoImpacto
    senal: Senal
    accion: str
    impacto: Impacto


class Calidad(Modelo):
    cobertura_18m_pct: float
    huecos_internos_pct: float
    duplicados_n: int
    inicio_serie: Mes
    fin_serie: Mes
    dias_completos_n: int
    conciliacion_error_mediano_pct: float
    ciclos_fuera_tolerancia_n: int
    nilm_cierre_ok: bool


class Hogar(Modelo):
    id_service: IdHogar
    segmento: Segmento
    ice: Ice
    metricas: Metricas
    semaforo: Semaforo
    meta_creg: MetaCreg
    pago: Pago
    usos: Usos
    vpp: Vpp
    recomendaciones: list[Recomendacion]
    calidad: Calidad


class HogaresArchivo(Modelo):
    contract_version: str
    hogares: list[Hogar]


# --- 6.5 segmentos.json ------------------------------------------------------
class MetodoSegmentacion(Modelo):
    unidad: Literal["dia_hogar"]
    n_curvas: int
    k_evaluados: list[KEvaluado]
    k_elegido: int
    silueta: float
    estabilidad_ari_media: float


class PuntoReferencia(Modelo):
    hora: Hora
    kwh: float


class CurvaReferenciaReto(Modelo):
    """Referencia fija del reto: valle 0,12 kWh a las 4 h y pico 0,30 kWh a las 20 h."""

    valle: PuntoReferencia = PuntoReferencia(hora=4, kwh=0.12)
    pico: PuntoReferencia = PuntoReferencia(hora=20, kwh=0.30)


class Arquetipo(Modelo):
    id: IdArquetipo
    nombre: str
    n_dias: int
    pct_dias: float
    hora_pico: Hora
    curva_norm_24h: Lista24


class SegmentoDetalle(Modelo):
    id: IdSegmento
    nombre: str
    arquetipo: IdArquetipo
    hogares: list[IdHogar]
    n_hogares: int
    curva_kwh_24h: Lista24
    kwh_dia_mediana: float
    w_permanente_mediana: float


class PatronesPortafolio(Modelo):
    meses: _lista(Mes, 18)
    n_hogares_mes: _lista(int, 18)
    kwh_dia_promedio_mes: _lista(float, 18)
    heatmap_mes_hora_kwh: _lista(Lista24, 18)
    laboral_24h: Lista24
    no_laboral_24h: Lista24


class Correlaciones(Modelo):
    variables: _lista(str, 8)
    spearman: _lista(_lista(float | None, 8), 8)


class SegmentosArchivo(Modelo):
    metodo: MetodoSegmentacion
    curva_referencia_reto: CurvaReferenciaReto
    arquetipos: list[Arquetipo]
    segmentos: list[SegmentoDetalle]
    patrones_portafolio: PatronesPortafolio
    correlaciones: Correlaciones


# --- 6.6 kpis_nino.json ------------------------------------------------------
class Equivalencias(Modelo):
    horas_demanda_nacional: float
    dias_termica: float


class KpiBloque(Modelo):
    gwh_ahorrados: float
    mw_estructurales: float
    mw_evento_vpp: float
    mwh_evento_vpp: float
    valor_evento_vpp_cop: float
    cartera_expuesta_cop: float
    clientes_en_riesgo_n: int
    clientes_en_riesgo_pct: float
    equivalencias: Equivalencias


class KpisPorEscenario(Modelo):
    bajo: KpiBloque
    base: KpiBloque
    alto: KpiBloque


class KpisPorEscala(Modelo):
    muestra_22: KpisPorEscenario
    por_100k: KpisPorEscenario
    universo_epm: KpisPorEscenario


class PuntoSensibilidadAlza(Modelo):
    alza_pct: float
    clientes_en_riesgo_n: int
    clientes_en_riesgo_pct: float
    cartera_expuesta_cop: float


class PuntoSensibilidadVpp(Modelo):
    participacion_pct: int
    respuesta: Escenario
    mw_evento_muestra: float
    mw_evento_por_100k: float
    valor_evento_cop_por_100k: float


class AporteProducto(Modelo):
    codigo: Codigo
    subproducto: Subproducto | None
    nombre_display: str
    tipo_impacto: TipoImpacto
    hogares_objetivo_n: int
    gwh_por_100k: PorEscenario
    mw_por_100k: PorEscenario


class KpisNino(Modelo):
    ventana_nino: VentanaNino
    escala_principal: Literal["por_100k"]
    kpis: KpisPorEscala
    sensibilidad_alza: _lista(PuntoSensibilidadAlza, 17)
    sensibilidad_vpp: _lista(PuntoSensibilidadVpp, 63)
    aporte_por_producto: list[AporteProducto]


# --- 6.7 validacion.json -----------------------------------------------------
class ValidacionEtl(Modelo):
    facturas_n: int
    facturas_validas_n: int
    ratio_dup_concepts: float
    facturas_ratio_no_3_n: int
    pct_facturas_suma_ok: float
    ratio_dup_platform_payments: float
    horas_n: int
    huecos_internos_pct: float
    duplicados_n: int
    join_dias_mora_ok_n: int


class ValidacionCiclos(Modelo):
    desfase_L_dias: int
    ciclos_n: int
    error_mediano_pct: float
    pct_ciclos_bajo_5: float
    ciclos_fuera_n: int


class ValidacionNilm(Modelo):
    max_error_cierre_kwh: float
    valores_negativos_n: int
    pct_energia_capa: Capas
    pct_ap_en_franjas: float
    pct_motores_madrugada: float


class ValidacionPerfiles(Modelo):
    k_evaluados: list[KEvaluado]
    k_elegido: int
    silueta: float
    ari_media: float
    ari_min: float


class ValidacionLineaBase(Modelo):
    cvrmse_pct: float
    sesgo_pct: float
    dias_evaluados_n: int


class EtiquetaResumen(Modelo):
    n: int
    positivos_n: int
    tasa: float


class PorCondicion(Modelo):
    atraso_30_n: int
    dias_mora_n: int
    intereses_siguiente_n: int


class EtiquetaSeveridad(EtiquetaResumen):
    por_condicion: PorCondicion


class Etiquetas(Modelo):
    base: EtiquetaResumen
    severidad: EtiquetaSeveridad


class Coeficiente(Modelo):
    variable: str
    coef: float
    odds_ratio: float


class AucConIc(Modelo):
    valor: float
    ic95: tuple[float, float]


class BinCalibracion(Modelo):
    bin: int
    p_media: float
    obs: float
    n: int


class UmbralesMora(Modelo):
    p_amarillo: float
    p_rojo: float


class ValidacionMora(Modelo):
    etiquetas: Etiquetas
    censuradas_n: int
    modelo_elegido: Literal["logistica_l2", "regla_base"]
    variables: _lista(str, 6)
    coeficientes: list[Coeficiente]
    auc_logo: AucConIc
    auc_regla_base: AucConIc
    auc_temporal: float
    brier: float
    brier_regla_base: float
    calibracion: list[BinCalibracion]
    auc_logo_severidad: float
    umbrales: UmbralesMora


class Robustez(Modelo):
    juego: Literal["iguales", "energia", "pago"]
    spearman: float
    cambian_tercil_n: int


class ValidacionIce(Modelo):
    robustez: list[Robustez]
    anclas: Anclas


class ValidacionRecomendador(Modelo):
    por_producto_n: dict[str, int]
    hogares_con_3_n: int


class ValidacionCobertura(Modelo):
    pct_global: float
    horas_min: int
    horas_max: int


class Validacion(Modelo):
    etl: ValidacionEtl
    ciclos: ValidacionCiclos
    nilm: ValidacionNilm
    perfiles: ValidacionPerfiles
    linea_base: ValidacionLineaBase
    mora: ValidacionMora
    ice: ValidacionIce
    recomendador: ValidacionRecomendador
    cobertura: ValidacionCobertura


# --- Conjunto de los 6 archivos (§6.10 generar_mock, §8.1 carga.cargar) ---------
class Artefactos(Modelo):
    manifest: Manifest
    ice_tabla: list[FilaIceTabla]
    hogares: HogaresArchivo
    segmentos: SegmentosArchivo
    kpis_nino: KpisNino
    validacion: Validacion
