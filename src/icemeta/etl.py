"""ETL del pipeline ICE Meta (docs/03 §7.1).

Lee los CSV de EPM con tipos explícitos (docs/01 §6.D), deduplica `concepts`,
cruza la mora y verifica la continuidad horaria sin interpolar. `cargar` es una
función pura: no escribe en disco (run_all guarda TABLAS_INTERIM en
artifacts/interim/) y sus errores solo describen agregados, nunca filas ni
valores de los datos (regla de datos EPM).
"""

import ast
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import holidays
import numpy as np
import pandas as pd

from icemeta.config import ErrorPipeline

# Tablas que run_all guarda como artifacts/interim/<nombre>.parquet (§7.1, punto 13).
TABLAS_INTERIM = ("consumos", "facturas", "conceptos", "pagos")

ESTADOS_VALIDOS = ("Pagada", "Pendiente")
ESTADOS_CONOCIDOS = (*ESTADOS_VALIDOS, "Cancelada")  # docs/01 §6.D
# Vocabulario de `concepts` (docs/01 §6.D): un nombre distinto sumaría 0 sin avisar.
CONCEPTOS_CONOCIDOS = frozenset({
    "Energía activa", "Subsidios", "Contribución", "Alumbrado público", "Impuesto seguridad",
    "Intereses mora", "Energía reactiva en exceso", "Excedentes autogeneración Exc1",
    "Excedentes autogeneración Exc2", "Comercialización excedentes autogeneración",
    "Ajuste energía activa", "Ajuste subsidios", "Ajuste energía reactiva en exceso",
    "Ajuste alumbrado público", "Ajuste de contribución", "Ajuste interes por mora", "Saldo a favor",
})
CLAVE_CONCEPTO = ("concept", "quantity", "unit_value", "total", "asic_code")
CLAVE_PAGO = ("date", "method", "payment_Value")
FACTOR_DUPLICACION = 3
TOLERANCIA_SUMA_COP = 1.0
PCT_SUMA_OK_MIN = 70.0
ANIOS_FESTIVOS = [2025, 2026]
FORMATO_HORA = "%Y-%m-%d %H:%M:%S"
FORMATO_DIA = "%Y-%m-%d"

_TEXTO, _NUMERO = str, "float64"
# Columnas y tipos de lectura (docs/01 §6.D). Las fechas se leen como texto y se
# convierten con formato explícito.
COLUMNAS: dict[str, dict[str, Any]] = {
    "consumos.csv": {
        "id_service": _TEXTO,
        "date": _TEXTO,
        **dict.fromkeys(
            ["cons", "injec", "reactive_in", "reactive_in_ex", "reactive_cap", "reactive_ex",
             "ia", "ib", "ic", "va", "vb", "vc"],
            _NUMERO,
        ),
    },
    "facturas.csv": {
        "id_service": _TEXTO,
        "id_account": _TEXTO,
        "date": _TEXTO,
        "date_expiration": _TEXTO,
        "date_payment": _TEXTO,
        "state": _TEXTO,
        "payment_value": _NUMERO,
        "concepts": _TEXTO,
        "platform_payments": _TEXTO,
    },
    "dias_mora.csv": {"id_bill": _TEXTO, "due_date": _TEXTO, "days": "int64"},
    "fecha_pago.csv": {"id_bill": _TEXTO, "id_service": _TEXTO},
}
# Únicas columnas que pueden venir vacías (docs/01 §6.D).
_PUEDEN_FALTAR = {"date_payment", "platform_payments"}


class ErrorETL(ErrorPipeline):
    """Los datos no cumplen docs/01 §6.D o una exigencia de §7.1. El mensaje solo lleva agregados."""


@dataclass(repr=False)
class Datos:
    """Salida de la ETL. Dataclass interna: no forma parte del contrato (§7.0)."""

    consumos: pd.DataFrame  # una fila por hora y hogar + fecha, hora, mes, laboral, dia_completo
    facturas: pd.DataFrame  # una fila por factura + id_factura, valida, cargos_cop, id_bill, dias_mora
    conceptos: pd.DataFrame  # una fila por ítem real de `concepts` (deduplicado)
    pagos: pd.DataFrame  # una fila por ítem de `platform_payments`
    calidad: pd.DataFrame  # una fila por hogar: campos de la ETL del bloque `calidad` (§6.4) + horas_n
    validacion: dict[str, dict[str, Any]]  # bloques `etl` y `cobertura` de validacion.json (§6.7)

    def __repr__(self) -> str:
        # Solo formas: el repr por defecto mostraría filas de EPM en un assert o en el notebook.
        formas = ", ".join(f"{t}={getattr(self, t).shape}" for t in (*TABLAS_INTERIM, "calidad"))
        return f"Datos({formas})"


def cargar(data_dir: Path) -> Datos:
    """Lee, deduplica, cruza y valida los datos de EPM (§7.1).

    Lanza ErrorETL si un archivo no cumple docs/01 §6.D o si falla alguna
    exigencia de §7.1; el mensaje solo contiene conteos y porcentajes.
    """
    data_dir = Path(data_dir)
    consumos = _leer(data_dir, "consumos.csv")
    facturas = _leer(data_dir, "facturas.csv")
    dias_mora = _leer(data_dir, "dias_mora.csv")
    fecha_pago = _leer(data_dir, "fecha_pago.csv")

    facturas, conceptos, pagos, m_facturas = _procesar_facturas(facturas)
    facturas, m_mora = _cruzar_mora(facturas, dias_mora, fecha_pago)
    consumos, calidad, m_consumos = _procesar_consumos(consumos)

    etl = {
        "facturas_n": m_facturas["facturas_n"],
        "facturas_validas_n": m_facturas["facturas_validas_n"],
        "ratio_dup_concepts": m_facturas["ratio_dup_concepts"],
        "facturas_ratio_no_3_n": m_facturas["facturas_ratio_no_3_n"],
        "pct_facturas_suma_ok": m_facturas["pct_facturas_suma_ok"],
        "ratio_dup_platform_payments": m_facturas["ratio_dup_platform_payments"],
        "horas_n": m_consumos["horas_n"],
        "huecos_internos_pct": m_consumos["huecos_internos_pct"],
        "duplicados_n": m_consumos["duplicados_n"],
        "join_dias_mora_ok_n": m_mora["join_dias_mora_ok_n"],
    }
    # Sin serie horaria, los ciclos del hogar quedarían fuera de la conciliación sin avisar.
    sin_serie = set(facturas.loc[facturas["valida"], "id_service"]) - set(consumos["id_service"])
    _exigir(etl, {**m_facturas, **m_mora, **m_consumos, "hogares_sin_serie_n": len(sin_serie)})
    return Datos(
        consumos=consumos,
        facturas=facturas,
        conceptos=conceptos,
        pagos=pagos,
        calidad=calidad,
        validacion={"etl": etl, "cobertura": m_consumos["cobertura"]},
    )


# ------------------------------------------------------------------------------ lectura


def _leer(data_dir: Path, nombre: str) -> pd.DataFrame:
    """Lee un CSV con los tipos de docs/01 §6.D; los errores no muestran valores."""
    ruta = data_dir / nombre
    if not ruta.is_file():
        raise ErrorETL(f"Falta {nombre} en la carpeta de datos (ICE_DATA_DIR).")
    tipos = COLUMNAS[nombre]
    try:
        encabezado = set(pd.read_csv(ruta, nrows=0).columns)
    except (ValueError, OSError) as exc:
        raise ErrorETL(f"{nombre}: no se pudo leer el encabezado ({type(exc).__name__}).") from None
    faltan = [c for c in tipos if c not in encabezado]
    if faltan:
        raise ErrorETL(f"{nombre}: faltan las columnas {faltan} (docs/01 §6.D).")
    try:
        df = pd.read_csv(ruta, usecols=list(tipos), dtype=tipos)[list(tipos)]
    except (ValueError, TypeError, OSError) as exc:
        raise ErrorETL(
            f"{nombre}: algún valor no cumple los tipos de docs/01 §6.D ({type(exc).__name__})."
        ) from None
    if df.empty:
        raise ErrorETL(f"{nombre} no tiene filas.")
    nulos = {c: int(n) for c, n in df.isna().sum().items() if n and c not in _PUEDEN_FALTAR}
    if nulos:
        raise ErrorETL(f"{nombre}: valores vacíos no permitidos por columna {nulos}.")
    return df


def _a_fechas(df: pd.DataFrame, columnas: list[str], formato: str, origen: str) -> None:
    for col in columnas:
        fechas = pd.to_datetime(df[col], format=formato, errors="coerce")
        malas = int((fechas.isna() & df[col].notna()).sum())
        if malas:
            raise ErrorETL(f"{origen}.{col}: {malas} valores no cumplen el formato {formato}.")
        df[col] = fechas


def _a_numeros(df: pd.DataFrame, columnas: list[str], origen: str) -> None:
    """Convierte a float; un valor vacío o no numérico detiene la ETL (sumaría 0 sin avisar)."""
    for col in columnas:
        numeros = pd.to_numeric(df[col], errors="coerce")
        malos = int(numeros.isna().sum())
        if malos:
            raise ErrorETL(f"{origen}.{col}: {malos} valores vacíos o no numéricos.")
        df[col] = numeros.astype("float64")


def _listas(textos: pd.Series, campo: str) -> list[list[dict]]:
    """Interpreta cada celda con ast.literal_eval (nunca json.loads); vacío → lista vacía."""
    listas: list[list[dict]] = []
    ilegibles = 0
    for texto in textos:
        if pd.isna(texto) or not str(texto).strip():
            listas.append([])
            continue
        try:
            valor = ast.literal_eval(str(texto))
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            valor = None
        if isinstance(valor, list) and all(isinstance(item, dict) for item in valor):
            listas.append(valor)
        else:
            ilegibles += 1
            listas.append([])
    if ilegibles:
        raise ErrorETL(f"facturas.{campo}: {ilegibles} filas no se pudieron leer con ast.literal_eval.")
    return listas


# ----------------------------------------------------------------------------- facturas


def _deduplicar(
    listas: list[list[dict]], clave: tuple[str, ...]
) -> tuple[list[list[dict]], list[tuple[int, int, bool]]]:
    """Ítems reales por factura (conteo // 3 copias de cada ítem idéntico según `clave`) y,
    por factura, (ítems crudos, ítems reales, todos los conteos son múltiplo de 3).

    Un ítem real repetido (6 copias = 2 ítems reales) conserva crudos == 3 × reales.
    """
    reales: list[list[dict]] = []
    resumen: list[tuple[int, int, bool]] = []
    for items in listas:
        conteo: Counter = Counter()
        primero: dict[tuple, dict] = {}
        try:
            for item in items:
                k = tuple(item.get(c) for c in clave)
                conteo[k] += 1
                primero.setdefault(k, item)
        except TypeError:
            raise ErrorETL(f"facturas: ítems con valores no comparables en la clave {clave}.") from None
        reales.append([primero[k] for k, n in conteo.items() for _ in range(n // FACTOR_DUPLICACION)])
        multiplos = all(n % FACTOR_DUPLICACION == 0 for n in conteo.values())
        resumen.append((len(items), len(reales[-1]), multiplos))
    return reales, resumen


def _tabla_items(facturas: pd.DataFrame, listas: list[list[dict]], campos: tuple[str, ...]) -> pd.DataFrame:
    filas = [
        (id_factura, id_service, *(item.get(c) for c in campos))
        for id_factura, id_service, items in zip(facturas["id_factura"], facturas["id_service"], listas)
        for item in items
    ]
    tabla = pd.DataFrame(filas, columns=["id_factura", "id_service", *campos])
    tabla["id_factura"] = tabla["id_factura"].astype("int64")
    tabla["id_service"] = tabla["id_service"].astype(str)
    return tabla


def _procesar_facturas(facturas: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    f = facturas.reset_index(drop=True)
    f.insert(0, "id_factura", np.arange(len(f), dtype="int64"))  # fila en facturas.csv (base 0)
    _a_fechas(f, ["date", "date_expiration", "date_payment"], FORMATO_DIA, "facturas")
    f["valida"] = f["state"].isin(ESTADOS_VALIDOS)

    # concepts (puntos 2–4): multiplicidad real = conteo / 3 y ratio exacto 3,0.
    reales, resumen = _deduplicar(_listas(f["concepts"], "concepts"), CLAVE_CONCEPTO)
    conceptos = _tabla_items(f, reales, CLAVE_CONCEPTO)
    _a_numeros(conceptos, ["quantity", "unit_value", "total"], "concepts")
    conceptos_desconocidos = int((~conceptos["concept"].isin(CONCEPTOS_CONOCIDOS)).sum())
    conceptos["concept"] = conceptos["concept"].astype("string")
    conceptos["asic_code"] = conceptos["asic_code"].astype("string")
    cargos = conceptos.groupby("id_factura")["total"].sum()
    f["cargos_cop"] = f["id_factura"].map(cargos).fillna(0.0)
    crudos = sum(r[0] for r in resumen)

    # platform_payments (punto 5): mismo ratio; se deduplica solo si cada pago viene ×3.
    listas_pagos = _listas(f["platform_payments"], "platform_payments")
    reales_pagos, resumen_pagos = _deduplicar(listas_pagos, CLAVE_PAGO)
    con_pagos = [r for r in resumen_pagos if r[0]]
    crudos_p = sum(r[0] for r in con_pagos)
    deduplicar_pagos = bool(con_pagos) and all(multiplos for *_, multiplos in con_pagos)
    pagos = _tabla_items(f, reales_pagos if deduplicar_pagos else listas_pagos, CLAVE_PAGO)
    _a_numeros(pagos, ["payment_Value"], "platform_payments")
    pagos["date"] = pagos["date"].astype("string")
    pagos["method"] = pagos["method"].astype("string")

    validas = f["valida"]
    suma_ok = (f["cargos_cop"] - f["payment_value"]).abs() <= TOLERANCIA_SUMA_COP
    # Ratio = ítems crudos / ítems resultantes: 3,0 si se deduplica; 1,0 si no viene repetido.
    metricas = {
        "facturas_n": int(len(f)),
        "facturas_validas_n": int(validas.sum()),
        "ratio_dup_concepts": crudos / len(conceptos) if len(conceptos) else float("nan"),
        "facturas_ratio_no_3_n": sum(
            1 for c, r, _ in resumen if r == 0 or c != FACTOR_DUPLICACION * r
        ),
        "pct_facturas_suma_ok": 100.0 * float(suma_ok[validas].mean()) if validas.any() else 0.0,
        "ratio_dup_platform_payments": crudos_p / len(pagos) if len(pagos) else float("nan"),
        "conceptos_no_multiplo_3_n": sum(1 for *_, multiplos in resumen if not multiplos),
        "conceptos_desconocidos_n": conceptos_desconocidos,
        "estados_desconocidos_n": int((~f["state"].isin(ESTADOS_CONOCIDOS)).sum()),
    }
    columnas = [
        "id_factura", "id_service", "id_account", "date", "date_expiration", "date_payment",
        "state", "payment_value", "valida", "cargos_cop",
    ]
    return f[columnas], conceptos, pagos, metricas


def _cruzar_mora(
    facturas: pd.DataFrame, dias_mora: pd.DataFrame, fecha_pago: pd.DataFrame
) -> tuple[pd.DataFrame, dict]:
    """dias_mora ⋈ fecha_pago (id_bill) ⋈ facturas válidas (id_service, due_date = date_expiration)."""
    _a_fechas(dias_mora, ["due_date"], FORMATO_DIA, "dias_mora")
    puente = fecha_pago[~fecha_pago["id_bill"].duplicated(keep=False)]
    mora = dias_mora.merge(puente, on="id_bill", how="inner")
    validas = facturas.loc[facturas["valida"], ["id_factura", "id_service", "date_expiration"]]
    cruce = mora.merge(
        validas,
        left_on=["id_service", "due_date"],
        right_on=["id_service", "date_expiration"],
        how="inner",
    )
    # Solo cuentan los cruces 1 a 1: cada id_bill con una factura y cada factura con un id_bill.
    cruce = cruce[~cruce["id_bill"].duplicated(keep=False) & ~cruce["id_factura"].duplicated(keep=False)]
    por_factura = cruce.set_index("id_factura")
    facturas = facturas.assign(
        id_bill=facturas["id_factura"].map(por_factura["id_bill"]).astype("string"),
        dias_mora=facturas["id_factura"].map(por_factura["days"]).astype("Int64"),
    )
    return facturas, {"join_dias_mora_ok_n": int(len(cruce)), "dias_mora_n": int(len(dias_mora))}


# ----------------------------------------------------------------------------- consumos


def _procesar_consumos(consumos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    _a_fechas(consumos, ["date"], FORMATO_HORA, "consumos")
    fuera_de_hora = int(((consumos["date"].dt.minute != 0) | (consumos["date"].dt.second != 0)).sum())
    c = consumos.sort_values(["id_service", "date"]).reset_index(drop=True)

    # Continuidad por hogar (punto 9): nunca se interpola ni se remuestrea.
    por_hogar = c.groupby("id_service")["date"]
    inicio, fin = por_hogar.min(), por_hogar.max()
    esperadas = (fin - inicio) // pd.Timedelta(hours=1) + 1
    unicas = por_hogar.nunique()
    duplicados = por_hogar.size() - unicas
    huecos = esperadas - unicas

    # Columnas derivadas (punto 10) y días completos (punto 11).
    festivos = pd.to_datetime(sorted(holidays.Colombia(years=ANIOS_FESTIVOS)))
    c["fecha"] = c["date"].dt.normalize()
    c["hora"] = c["date"].dt.hour
    c["mes"] = c["date"].dt.strftime("%Y-%m")
    c["laboral"] = (c["date"].dt.day_of_week < 5) & ~c["fecha"].isin(festivos)
    c["dia_completo"] = c.groupby(["id_service", "fecha"])["hora"].transform("nunique").eq(24)

    dias = c.drop_duplicates(["id_service", "fecha"])[["id_service", "fecha", "dia_completo"]]
    por_dia = dias.groupby("id_service")["fecha"]
    extremo = dias["fecha"].eq(por_dia.transform("min")) | dias["fecha"].eq(por_dia.transform("max"))

    # Cobertura (punto 12) y bloque `calidad` por hogar.
    horas_ventana = int((c["date"].max() - c["date"].min()) // pd.Timedelta(hours=1)) + 1
    completos = dias.loc[dias["dia_completo"]].groupby("id_service").size()
    calidad = (
        pd.DataFrame(
            {
                "horas_n": unicas,
                "cobertura_18m_pct": 100.0 * unicas / horas_ventana,
                "huecos_internos_pct": 100.0 * huecos / esperadas,
                "duplicados_n": duplicados,
                "inicio_serie": inicio.dt.strftime("%Y-%m"),
                "fin_serie": fin.dt.strftime("%Y-%m"),
                "dias_completos_n": completos.reindex(unicas.index, fill_value=0),
            }
        )
        .rename_axis("id_service")
        .reset_index()
    )
    metricas = {
        "horas_n": int(len(c)),
        "huecos_n": int(huecos.sum()),
        "huecos_internos_pct": 100.0 * float(huecos.sum()) / float(esperadas.sum()),
        "duplicados_n": int(duplicados.sum()),
        "fuera_de_hora_n": fuera_de_hora,
        "dias_incompletos_internos_n": int((~dias["dia_completo"] & ~extremo).sum()),
        "cobertura": {
            "pct_global": 100.0 * float(unicas.sum()) / (len(unicas) * horas_ventana),
            "horas_min": int(unicas.min()),
            "horas_max": int(unicas.max()),
        },
    }
    return c, calidad, metricas


# ---------------------------------------------------------------------------- exigencias


def _exigir(etl: dict, m: dict) -> None:
    """Exigencias de §7.1; reúne todas las fallas en un solo error con agregados."""
    fallas = []
    if m["estados_desconocidos_n"]:
        estados = "/".join(ESTADOS_CONOCIDOS)
        fallas.append(f"{m['estados_desconocidos_n']} facturas con state fuera de {estados} (docs/01 §6.D)")
    if m["conceptos_desconocidos_n"]:
        fallas.append(
            f"{m['conceptos_desconocidos_n']} ítems de concepts con un concepto fuera de docs/01 §6.D"
        )
    if m["hogares_sin_serie_n"]:
        fallas.append(f"{m['hogares_sin_serie_n']} hogares con facturas válidas sin serie horaria en consumos")
    if m["conceptos_no_multiplo_3_n"]:
        fallas.append(
            f"{m['conceptos_no_multiplo_3_n']} facturas con ítems de concepts repetidos "
            "un número de veces que no es múltiplo de 3"
        )
    if etl["facturas_ratio_no_3_n"]:
        fallas.append(f"facturas_ratio_no_3_n = {etl['facturas_ratio_no_3_n']} (se exige 0)")
    if not etl["pct_facturas_suma_ok"] >= PCT_SUMA_OK_MIN:
        fallas.append(
            f"pct_facturas_suma_ok = {etl['pct_facturas_suma_ok']:.1f} (se exige >= {PCT_SUMA_OK_MIN})"
        )
    if etl["join_dias_mora_ok_n"] != m["dias_mora_n"]:
        total = m["dias_mora_n"]
        fallas.append(f"join_dias_mora_ok_n = {etl['join_dias_mora_ok_n']}/{total} (se exige {total}/{total})")
    if m["huecos_n"]:
        fallas.append(f"{m['huecos_n']} horas faltantes en las series (se exige 0; prohibido interpolar)")
    if etl["duplicados_n"]:
        fallas.append(f"{etl['duplicados_n']} horas duplicadas (se exige 0)")
    if m["fuera_de_hora_n"]:
        fallas.append(f"{m['fuera_de_hora_n']} lecturas que no caen en hora en punto")
    if m["dias_incompletos_internos_n"]:
        fallas.append(
            f"{m['dias_incompletos_internos_n']} días incompletos fuera de los extremos de las series"
        )
    if fallas:
        raise ErrorETL("La ETL no cumple docs/03 §7.1: " + "; ".join(fallas) + ".")
