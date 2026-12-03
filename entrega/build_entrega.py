"""Entrega: Excel de resultados y FICHAS.md (docs/03 §9.1).

    python -m entrega.build_entrega               # lee artifacts/real/ y escribe en entrega/; falla si modo ≠ real
    python -m entrega.build_entrega --modo mock   # lee artifacts/mock/ y escribe en una carpeta temporal

Solo lee los 6 artefactos (validados con el bloque A); usa los valores del archivo, que están en el escenario
de la entrega (alza base), sin importar lo que se haya movido en los simuladores del dashboard.
"""
import argparse
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openpyxl.cell.cell import MergedCell
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from contract.parametros import repo_root
from contract.schemas import Artefactos
from contract.validate import validar_esquema

PRIMARIO = "0F766E"
FILA_ALTERNA = "F3F7F6"
TINTE = {"verde": "C8E6C9", "amarillo": "FDE9A6", "rojo": "F6C9C9"}  # fondos suaves pero visibles
TEXTO_SEMAFORO = {"verde": "2E7D32", "amarillo": "8A6A00", "rojo": "C62828"}
LIMITE_BYTES = 4 * 1024 * 1024  # ≤ 4 MB (§9.1 y §9.4)
TITULO = "ICE Meta · Índice de Comportamiento Energético"
EVENTO = "Hackatón Innóvate · Grupo EPM 2026"
ESCENARIOS = ("bajo", "base", "alto")
TEXTOS_LARGOS = ("Acción", "Señal", "Producto", "Valor", "Producto 1", "Producto 2", "Producto 3")  # ajuste de línea
ANCHO_PRODUCTO = 30  # productos con nombre_display completo (§6.3): ancho moderado + ajuste de línea


class ErrorEntrega(Exception):
    """Los artefactos no existen, no validan o no son del modo pedido."""


# --- Carga ------------------------------------------------------------------------------------------
def _carpeta_artefactos(modo: str) -> Path:
    load_dotenv(repo_root() / ".env", override=False)
    base = Path(os.environ.get("ICE_ARTIFACTS_DIR", "").strip() or "artifacts")
    base = base if base.is_absolute() else repo_root() / base
    return base / ("mock" if modo == "mock" else "real")


def cargar(modo: str) -> Artefactos:
    """Artefactos validados (bloque A). En modo real exige manifest.modo = real (§9.1)."""
    carpeta = _carpeta_artefactos(modo)
    art, fallas = validar_esquema(carpeta)
    if art is None:
        raise ErrorEntrega(f"Los artefactos de {carpeta} no pasan la validación: " + " | ".join(fallas["A"]))
    esperado = "mock" if modo == "mock" else "real"
    if art.manifest.modo != esperado:
        raise ErrorEntrega(f"{carpeta} tiene modo = {art.manifest.modo}; la entrega {modo} exige modo = {esperado}.")
    return art


# --- Tablas ---------------------------------------------------------------------------------------
COLUMNAS_ICE = {
    "id_service": "Hogar", "segmento_id": "Segmento", "segmento_nombre": "Nombre del segmento", "ice": "ICE",
    "ranking": "Ranking", "cb": "CB", "pf": "PF", "mm": "MM", "sp": "SP", "semaforo": "Semáforo",
    "semaforo_meta": "Semáforo meta", "semaforo_pago": "Semáforo pago", "meta_aplica": "Meta aplica",
    "meta_kwh_dia": "Meta (kWh/día)", "r_proyectado": "R proyectado", "p_mora": "P(mora)", "delta_f_base": "ΔF base",
    "uso_permanente_pct": "Permanente %", "uso_alta_potencia_pct": "Alta potencia %", "uso_motores_pct": "Motores %",
    "uso_resto_pct": "Resto %", "autogeneracion_pct": "Autogeneración %", "kw_flex_ventana": "kW flexibles",
    "producto_1": "Producto 1", "producto_2": "Producto 2", "producto_3": "Producto 3",
}


def _tabla_ice(art: Artefactos) -> pd.DataFrame:
    """Contenido de ice_tabla.csv (escenario base) con encabezados descriptivos; los valores no se alteran.

    El CSV descargable del dashboard sigue siendo el archivo tal cual; aquí solo cambian los nombres visibles.
    """
    df = pd.DataFrame([f.model_dump() for f in art.ice_tabla])
    for columna in ("semaforo", "semaforo_meta", "semaforo_pago"):
        df[columna] = df[columna].map(lambda c: "N/A" if c == "na" else c.capitalize())
    df["meta_aplica"] = df["meta_aplica"].map({True: "Sí", False: "No"})
    return df.rename(columns=COLUMNAS_ICE)


def _fichas(art: Artefactos) -> pd.DataFrame:
    """Una fila por recomendación, con base y rango bajo–alto de cada impacto (§9.1)."""
    filas = []
    for h in art.hogares.hogares:
        for r in sorted(h.recomendaciones, key=lambda r: r.prioridad):
            evento = r.tipo_impacto == "evento"
            i = r.impacto
            filas.append({
                "Hogar": h.id_service, "Prioridad": r.prioridad, "Producto": r.nombre_display,
                "Código": r.codigo, "Subproducto": r.subproducto or "", "Tipo de impacto": r.tipo_impacto,
                "Señal": r.senal.texto, "Acción": r.accion,
                "kWh/mes (base)": i.kwh_mes.base, "kWh/mes (bajo)": i.kwh_mes.bajo, "kWh/mes (alto)": i.kwh_mes.alto,
                # En las ofertas por evento el COP es una remuneración por participar, no un ahorro en la factura.
                "Concepto COP": "Remuneración por participación" if evento else "Ahorro en la factura",
                "COP/mes (base)": i.cop_mes.base, "COP/mes (bajo)": i.cop_mes.bajo, "COP/mes (alto)": i.cop_mes.alto,
                "Concepto W": ("W por evento" if evento else
                               f"W a las {art.manifest.parametros.ventanas.hora_mw:02d}:00 (estructural)"),
                "W (base)": i.w_20h.base, "W (bajo)": i.w_20h.bajo, "W (alto)": i.w_20h.alto,
            })
    return pd.DataFrame(filas)


def _kpis(art: Artefactos) -> pd.DataFrame:
    nombres = {"muestra_22": "Muestra (22 hogares)", "por_100k": "Por 100.000 hogares", "universo_epm": "Universo EPM"}
    filas = []
    for escala in ("muestra_22", "por_100k", "universo_epm"):
        for e in ESCENARIOS:
            k = getattr(getattr(art.kpis_nino.kpis, escala), e)
            filas.append({
                "Escala": nombres[escala], "Escenario": e, "GWh ahorrados": k.gwh_ahorrados,
                "MW estructurales": k.mw_estructurales, "MW por evento (central virtual)": k.mw_evento_vpp,
                "MWh por evento": k.mwh_evento_vpp, "Valor por evento (COP)": k.valor_evento_vpp_cop,
                "Cartera expuesta (COP)": k.cartera_expuesta_cop, "Clientes en riesgo (n)": k.clientes_en_riesgo_n,
                "Clientes en riesgo (%)": k.clientes_en_riesgo_pct,
                "Horas de demanda nacional": k.equivalencias.horas_demanda_nacional,
                "Días de generación térmica": k.equivalencias.dias_termica,
            })
    return pd.DataFrame(filas)


def _sensibilidad_alza(art: Artefactos) -> pd.DataFrame:
    return pd.DataFrame([{
        "Alza tarifaria (%)": s.alza_pct, "Clientes en riesgo (n)": s.clientes_en_riesgo_n,
        "Clientes en riesgo (%)": s.clientes_en_riesgo_pct, "Cartera expuesta (COP)": s.cartera_expuesta_cop,
    } for s in art.kpis_nino.sensibilidad_alza])


def _sensibilidad_vpp(art: Artefactos) -> pd.DataFrame:
    return pd.DataFrame([{
        "Participación (%)": s.participacion_pct, "Respuesta": s.respuesta, "MW por evento (muestra)": s.mw_evento_muestra,
        "MW por evento (por 100.000)": s.mw_evento_por_100k,
        "Valor por evento (COP, por 100.000)": s.valor_evento_cop_por_100k,
    } for s in art.kpis_nino.sensibilidad_vpp])


def _aplanar(datos, prefijo: str = "") -> list[tuple[str, object]]:
    """Diccionario anidado → filas (clave con puntos, valor). Los números se conservan como números."""
    filas = []
    if isinstance(datos, dict):
        for k, v in datos.items():
            filas += _aplanar(v, f"{prefijo}.{k}" if prefijo else str(k))
    elif isinstance(datos, list) and datos and isinstance(datos[0], dict):
        for n, v in enumerate(datos, start=1):
            filas += _aplanar(v, f"{prefijo}[{n}]")
    elif isinstance(datos, list):
        filas.append((prefijo, ", ".join(str(x) for x in datos)))  # listas: texto legible
    else:
        filas.append((prefijo, "" if datos is None else datos))  # escalares: número, booleano o texto
    return filas


GRUPOS_PARAMETROS = {
    "ice": "Pesos y anclas del ICE", "umbrales": "Umbrales del semáforo", "escenarios": "Escenarios",
    "efectos": "Efectos de los productos", "solar": "Solar", "creg": "Meta CREG", "mora": "Salud de pago (mora)",
    "nilm": "NILM", "ventanas": "Ventanas horarias", "perfiles": "Perfiles y segmentos", "linea_base": "Línea base",
    "recomendador": "Recomendador", "vpp": "Central virtual", "mercado": "Mercado", "escalas": "Escalas",
    "general": "General",
}
GRUPOS_VALIDACION = {
    "etl": "ETL · Procesamiento y limpieza de datos", "ciclos": "Ciclos · Conciliación de consumos y facturación",
    "nilm": "NILM · Descomposición energética", "perfiles": "Perfiles · Segmentación y evaluación de agrupamientos",
    "linea_base": "Línea base · Consumo de referencia", "mora": "Mora · Validación del modelo de riesgo de pago",
    "ice": "ICE · Robustez y anclas", "recomendador": "Recomendador · Productos asignados",
    "cobertura": "Cobertura · Series horarias",
}


def _supuestos(art: Artefactos) -> list[tuple[str, pd.DataFrame]]:
    """Parámetros agrupados por categoría (nombres técnicos intactos, para la trazabilidad)."""
    m = art.manifest
    grupos = [("Identificación y reproducibilidad", [
        ("contract_version", m.contract_version), ("modo", m.modo), ("generado_en", m.generado_en.isoformat()),
        ("git_sha", m.git_sha or ""), ("semilla", m.semilla), ("fecha_corte", m.fecha_corte.isoformat())])]
    por_grupo: dict[str, list] = {}
    for clave, valor in _aplanar(m.parametros.model_dump(mode="json")):
        por_grupo.setdefault(clave.split(".")[0], []).append((f"parametros.{clave}", valor))
    grupos += [(GRUPOS_PARAMETROS.get(g, g), filas) for g, filas in por_grupo.items()]
    grupos.append(("Advertencias", [(f"advertencia[{n}]", a) for n, a in enumerate(m.advertencias, start=1)]))
    return [(t, pd.DataFrame(f, columns=["Parámetro", "Valor"])) for t, f in grupos]


def _validacion(art: Artefactos) -> list[tuple[str, pd.DataFrame]]:
    """Métricas agrupadas por bloque, con su descripción (sin juicios de aprobado/rechazado)."""
    por_bloque: dict[str, list] = {}
    for clave, valor in _aplanar(art.validacion.model_dump(mode="json")):
        bloque, _, metrica = clave.partition(".")
        por_bloque.setdefault(bloque, []).append((metrica or bloque, valor))
    return [(GRUPOS_VALIDACION.get(b, b), pd.DataFrame(f, columns=["Métrica", "Valor"])) for b, f in por_bloque.items()]


# --- Excel ----------------------------------------------------------------------------------------
# Formatos de celda (no se redondean los datos: solo cambia cómo se muestran).
FORMATOS = {
    "ICE": "0.0", "CB": "0.0", "PF": "0.0", "MM": "0.0", "SP": "0.0", "R proyectado": "0.000",
    "P(mora)": "0.0%", "ΔF base": "0.0%", "Meta (kWh/día)": "0.00", "kW flexibles": "0.0000",
    "GWh ahorrados": "0.000000", "MW estructurales": "0.000000", "MW por evento (central virtual)": "0.000000",
    "MWh por evento": "0.000000", "MW por evento (muestra)": "0.000000", "MW por evento (por 100.000)": "0.000000",
    "Clientes en riesgo (n)": "#,##0", "Horas de demanda nacional": "0.00", "Días de generación térmica": "0.0000",
    "Participación (%)": '0" %"',
}
TITULOS_HOJA = {
    "Tabla_ICE": "Resultados del ICE por hogar", "Fichas": "Planes de mejora personalizados",
    "KPIs_El_Nino": "Impacto energético ante El Niño", "Sensibilidad": "Análisis de sensibilidad",
    "Supuestos": "Parámetros y supuestos del modelo", "Validacion": "Validación técnica y calidad de datos",
}
# Definición de §7.10: Σ sobre TODOS los hogares de P(mora) × factura proyectada.
NOTA_CARTERA = ("Cartera expuesta: suma, para todos los hogares, de la factura proyectada multiplicada por su "
                "probabilidad de mora (§7.10). No depende del criterio de riesgo tarifario; por eso puede ser mayor "
                "que cero aunque ningún cliente esté en riesgo.")
BORDE = Side(style="thin", color="E5E7EB")
SEPARADOR = Side(style="medium", color=PRIMARIO)
BASE_FONDO = "DCEFEC"  # resalta el escenario base


def _formato_numero(columna: str) -> str | None:
    if columna in FORMATOS:
        return FORMATOS[columna]
    if columna.startswith("kWh/mes"):
        return "0.00"
    if columna.startswith("W ("):
        return "0.0"
    if "COP" in columna:
        return '"$"#,##0'
    if columna.endswith(" %") or "(%)" in columna:
        return '0.0" %"'
    return None


def _banda(ws, ancho: int, art: Artefactos, hoja: str, subtitulo: str) -> tuple[int, int]:
    """Banda de marca, advertencia de datos sintéticos (si aplica), título y subtítulo.

    Devuelve (fila del encabezado de la tabla, primera fila después de la banda de marca).
    """
    marca = [("ICE Meta", 20, True, 32), ("Índice de Comportamiento Energético", 12, False, 20), (EVENTO, 10, False, 20)]
    for fila, (texto, tamano, negrita, alto) in enumerate(marca, start=1):
        ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=ancho)
        celda = ws.cell(row=fila, column=1, value=texto)
        celda.font = Font(bold=negrita, size=tamano, color="FFFFFF")
        celda.alignment = Alignment(vertical="center", indent=1)
        for columna in range(1, ancho + 1):
            ws.cell(row=fila, column=columna).fill = PatternFill("solid", fgColor=PRIMARIO)
        ws.row_dimensions[fila].height = alto
    fila = 4
    if art.manifest.modo == "mock":
        ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=ancho)
        celda = ws.cell(row=fila, column=1, value="⚠ DATOS SINTÉTICOS — NO VÁLIDOS PARA ENTREGA")
        celda.font = Font(bold=True, color="B45309")
        celda.alignment = Alignment(vertical="center", indent=1)
        for columna in range(1, ancho + 1):
            ws.cell(row=fila, column=columna).fill = PatternFill("solid", fgColor="FEF3C7")
        ws.row_dimensions[fila].height = 22
    fin_banda = fila + 1 if art.manifest.modo == "mock" else fila
    ws.cell(row=fila + 1, column=1, value=TITULOS_HOJA[hoja]).font = Font(bold=True, size=14, color=PRIMARIO)
    ws.cell(row=fila + 2, column=1, value=subtitulo).font = Font(size=10, color="6B7280")
    return fila + 4, fin_banda


def _encabezado_celda(celda, texto: str) -> None:
    if not isinstance(celda, MergedCell):  # en un rango combinado, solo la primera celda lleva texto
        celda.value = texto
    celda.font = Font(bold=True, color="FFFFFF")
    celda.fill = PatternFill("solid", fgColor=PRIMARIO)
    celda.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
    celda.border = Border(top=BORDE, bottom=BORDE, left=BORDE, right=BORDE)


def _valor(ws, fila: int, columna: int, valor, formato: str | None, alterna: bool, ajuste: bool = False,
           centrado: bool = False):
    if isinstance(valor, list):
        valor = ", ".join(map(str, valor))
    elif not isinstance(valor, str) and pd.isna(valor):
        valor = None
    celda = ws.cell(row=fila, column=columna, value=valor)
    celda.border = Border(top=BORDE, bottom=BORDE, left=BORDE, right=BORDE)
    if formato:
        celda.number_format = formato
    if alterna:
        celda.fill = PatternFill("solid", fgColor=FILA_ALTERNA)
    # Todo centrado verticalmente: los datos de una misma fila quedan alineados entre sí.
    celda.alignment = Alignment(wrap_text=ajuste, vertical="center", horizontal="center" if centrado else None)
    return celda


def _formato_validacion(metrica: str) -> str | None:
    """Formato según la unidad de cada métrica de validacion.json (no se multiplica: los _pct ya son 0–100)."""
    nombre = metrica.split(".")[-1].split("[")[0]
    if nombre.endswith("_n") or nombre.startswith("horas"):
        return "#,##0"
    if "error" in nombre and "pct" in nombre:
        return '0.00" %"'
    if "pct" in nombre:
        return '0.0" %"'
    if nombre in ("brier", "brier_regla_base"):
        return "0.000"
    if nombre in ("silueta", "ari_media", "ari_min", "auc_temporal", "auc_logo_severidad", "valor", "spearman",
                  "tasa", "coef", "odds_ratio", "p_media", "obs", "estabilidad_ari_media"):
        return "0.00"
    return None


def _alturas(ws, desde: int, hasta: int, minimo: float = 22) -> None:
    """Altura de cada fila según su texto real (líneas estimadas por el ancho de cada columna)."""
    for fila in range(desde, hasta + 1):
        lineas = 1
        for celda in ws[fila]:
            if isinstance(celda.value, str) and celda.alignment and celda.alignment.wrap_text:
                ancho = ws.column_dimensions[celda.column_letter].width or 10
                lineas = max(lineas, -(-len(celda.value) // max(int(ancho * 1.1), 1)))
        ws.row_dimensions[fila].height = max(minimo, 15 * lineas + 6)


def _tabla(ws, df: pd.DataFrame, fila: int, titulo: str | None = None, filtro: bool = True) -> int:
    """Bloque con título opcional, encabezado de marca, filas alternas, bordes y formatos. Devuelve la última fila."""
    if titulo:
        ws.cell(row=fila - 1, column=1, value=titulo).font = Font(bold=True, size=12, color=PRIMARIO)
    for j, columna in enumerate(df.columns, start=1):
        _encabezado_celda(ws.cell(row=fila, column=j), columna)
    ws.row_dimensions[fila].height = 34
    for i, registro in enumerate(df.itertuples(index=False), start=1):
        for j, valor in enumerate(registro, start=1):
            _valor(ws, fila + i, j, valor, _formato_numero(df.columns[j - 1]), i % 2 == 0,
                   ajuste=df.columns[j - 1] in TEXTOS_LARGOS)
    ultima = fila + len(df)
    if filtro and len(df):
        ws.auto_filter.ref = f"A{fila}:{get_column_letter(len(df.columns))}{ultima}"
    return ultima


def _tabla_fichas(ws, df: pd.DataFrame, fila: int) -> int:
    """Fichas con encabezados agrupados (energía, dinero, potencia), base en negrita y rangos en texto normal."""
    grupos = [("Ahorro energético · kWh/mes", ["kWh/mes (base)", "kWh/mes (bajo)", "kWh/mes (alto)"], "0.00"),
              ("Beneficio económico · COP/mes", ["Concepto COP", "COP/mes (base)", "COP/mes (bajo)", "COP/mes (alto)"],
               '"$"#,##0'),
              ("Reducción de potencia · W", ["Concepto W", "W (base)", "W (bajo)", "W (alto)"], "0.0")]
    fijas = [c for c in df.columns if not any(c in g[1] for g in grupos)]
    orden = fijas + [c for _, columnas, _ in grupos for c in columnas]
    df = df[orden]
    # Fila 1 del encabezado: solo los grupos (las columnas fijas quedan en blanco, con el color de marca).
    # Fila 2: todos los encabezados reales, sin combinar, que es donde vive el filtro.
    for j, columna in enumerate(fijas, start=1):
        _encabezado_celda(ws.cell(row=fila, column=j), "")
        _encabezado_celda(ws.cell(row=fila + 1, column=j), columna)
    j = len(fijas) + 1
    for titulo, columnas, _ in grupos:
        ws.merge_cells(start_row=fila, start_column=j, end_row=fila, end_column=j + len(columnas) - 1)
        for k, columna in enumerate(columnas):
            _encabezado_celda(ws.cell(row=fila, column=j + k), titulo)
            corto = "Concepto" if columna.startswith("Concepto") else columna.split("(")[-1].rstrip(")").capitalize()
            _encabezado_celda(ws.cell(row=fila + 1, column=j + k), corto)
        j += len(columnas)
    ws.row_dimensions[fila].height = 24
    ws.row_dimensions[fila + 1].height = 22
    formato = {c: f for _, columnas, f in grupos for c in columnas if not c.startswith("Concepto")}
    centradas = ("Hogar", "Prioridad", "Tipo de impacto")
    for i, registro in enumerate(df.itertuples(index=False), start=1):
        for j, (columna, valor) in enumerate(zip(df.columns, registro), start=1):
            celda = _valor(ws, fila + 1 + i, j, valor, formato.get(columna), i % 2 == 0,
                           ajuste=columna in TEXTOS_LARGOS or columna.startswith("Concepto"),
                           centrado=columna in centradas)
            if "(base)" in columna:
                celda.font = Font(bold=True)
                celda.fill = PatternFill("solid", fgColor=BASE_FONDO)
    ultima = fila + 1 + len(df)
    ws.auto_filter.ref = f"A{fila + 1}:{get_column_letter(len(df.columns))}{ultima}"
    return ultima


def _resaltar_filas(ws, fila_encabezado: int, ancho: int, filas: list[int]) -> None:
    """Escenario base: negrita y fondo suave en toda la fila."""
    for f in filas:
        for j in range(1, ancho + 1):
            celda = ws.cell(row=fila_encabezado + f, column=j)
            celda.font = Font(bold=True)
            celda.fill = PatternFill("solid", fgColor=BASE_FONDO)


def _separadores(ws, fila_encabezado: int, ancho: int, filas: list[int]) -> None:
    """Línea de separación (borde superior de marca) antes de cada fila indicada."""
    for f in filas:
        for j in range(1, ancho + 1):
            celda = ws.cell(row=fila_encabezado + f, column=j)
            celda.border = Border(top=SEPARADOR, bottom=BORDE, left=BORDE, right=BORDE)


def _tabla_agrupada(ws, grupos: list[tuple[str, pd.DataFrame]], fila: int) -> int:
    """Tabla de dos columnas con filas separadoras por categoría (Supuestos y Validacion)."""
    columnas = list(grupos[0][1].columns)
    for j, columna in enumerate(columnas, start=1):
        _encabezado_celda(ws.cell(row=fila, column=j), columna)
    ws.row_dimensions[fila].height = 28
    actual = fila
    for titulo, df in grupos:
        actual += 1
        for j in range(1, len(columnas) + 1):
            celda = ws.cell(row=actual, column=j, value=titulo if j == 1 else None)
            celda.font = Font(bold=True, color=PRIMARIO)
            celda.fill = PatternFill("solid", fgColor="EEF6F5")
            celda.border = Border(top=SEPARADOR, bottom=BORDE)
        for i, registro in enumerate(df.itertuples(index=False), start=1):
            actual += 1
            for j, valor in enumerate(registro, start=1):
                formato = _formato_validacion(registro[0]) if (j == 2 and columnas[0] == "Métrica") else None
                _valor(ws, actual, j, valor, formato, i % 2 == 0, ajuste=columnas[j - 1] == "Valor")
    ws.auto_filter.ref = f"A{fila}:{get_column_letter(len(columnas))}{actual}"
    return actual


def _como_tabla_excel(ws, nombre: str, fila_encabezado: int, df: pd.DataFrame) -> None:
    """Tabla independiente de Excel (filtro propio por bloque), sin estilo para conservar el formato de marca."""
    ref = f"A{fila_encabezado}:{get_column_letter(len(df.columns))}{fila_encabezado + len(df)}"
    ws.add_table(Table(displayName=nombre, ref=ref, tableStyleInfo=TableStyleInfo(showRowStripes=False)))


def _anchos(ws, fila_encabezado: int, maximo: int = 55) -> None:
    """Ancho según el contenido de la tabla (no la banda); los encabezados largos se ajustan en dos líneas."""
    for columna in ws.iter_cols(min_row=fila_encabezado):
        letra = get_column_letter(columna[0].column)
        valores = [len(str(c.value)) for c in columna[1:] if c.value is not None]
        encabezado = len(str(columna[0].value or ""))
        tope = ANCHO_PRODUCTO if str(columna[0].value or "").startswith("Producto") else maximo
        ws.column_dimensions[letra].width = min(max(11, max(valores, default=0) + 2, min(encabezado, 18) + 2), tope)


def _semaforos(ws, df: pd.DataFrame, fila_encabezado: int) -> None:
    """Semáforo con fondo suave y texto del color (en la celda, visible en cualquier visor); barras en el ICE."""
    ultima = fila_encabezado + len(df)
    for nombre in ("Semáforo", "Semáforo meta", "Semáforo pago"):
        columna = list(df.columns).index(nombre) + 1
        for fila in range(fila_encabezado + 1, ultima + 1):
            celda = ws.cell(row=fila, column=columna)
            color = str(celda.value or "").lower()
            if color in TINTE:
                celda.fill = PatternFill("solid", fgColor=TINTE[color])
                celda.font = Font(bold=True, color=TEXTO_SEMAFORO[color])
                celda.alignment = Alignment(horizontal="center", vertical="center")
    letra = get_column_letter(list(df.columns).index("ICE") + 1)
    ws.conditional_formatting.add(f"{letra}{fila_encabezado + 1}:{letra}{ultima}", DataBarRule(
        start_type="num", start_value=0, end_type="num", end_value=100, color="9FD3CD"))


def escribir_excel(art: Artefactos, ruta: Path) -> None:
    n = art.manifest.n_hogares
    p = art.manifest.parametros
    v = art.kpis_nino.ventana_nino
    alza_base = round(100 * p.escenarios.alza_base, 4)  # 0,20 × 100 = 20,000000000000004 sin redondear
    participacion_base = int(round(100 * p.escenarios.adopcion.base))
    ice, fichas, kpis = _tabla_ice(art), _fichas(art), _kpis(art)
    sens_alza, sens_vpp = _sensibilidad_alza(art), _sensibilidad_vpp(art)
    supuestos, validacion = _supuestos(art), _validacion(art)
    subtitulos = {
        "Tabla_ICE": f"{n} hogares · Escenario base (alza del {alza_base:.0f} %)",
        "Fichas": f"{len(fichas)} recomendaciones para {n} hogares · valor base y rango bajo–alto",
        "KPIs_El_Nino": f"Ventana El Niño {v.inicio} a {v.fin} ({v.meses} meses) · 3 escalas × 3 escenarios",
        "Sensibilidad": "Alza tarifaria (muestra) y participación en la central virtual",
        "Supuestos": f"Contrato de datos v{art.manifest.contract_version} · semilla {art.manifest.semilla}",
        "Validacion": "Métricas de calidad del pipeline y del modelo",
    }
    anchos = {"Tabla_ICE": len(ice.columns), "Fichas": len(fichas.columns), "KPIs_El_Nino": len(kpis.columns),
              "Sensibilidad": max(len(sens_alza.columns), len(sens_vpp.columns)), "Supuestos": 2, "Validacion": 2}
    with pd.ExcelWriter(ruta, engine="openpyxl") as escritor:
        libro = escritor.book
        for nombre in ("Tabla_ICE", "Fichas", "KPIs_El_Nino", "Sensibilidad", "Supuestos", "Validacion"):
            ws = libro.create_sheet(nombre)
            ws.sheet_view.showGridLines = False
            encabezado, fin_banda = _banda(ws, max(anchos[nombre], 6), art, nombre, subtitulos[nombre])
            congelar = f"A{encabezado + 1}"
            if nombre == "Tabla_ICE":
                fin = _tabla(ws, ice, encabezado)
                _semaforos(ws, ice, encabezado)
                for f in range(encabezado + 1, fin + 1):
                    ws.row_dimensions[f].height = 34  # altura uniforme (los productos caben en dos líneas)
                congelar = f"D{encabezado + 1}"  # Hogar, Segmento y Nombre del segmento fijos
            elif nombre == "Fichas":
                fin_fichas = _tabla_fichas(ws, fichas, encabezado)
                congelar = f"D{encabezado + 2}"  # Hogar, Prioridad y Producto fijos
                encabezado += 1
            elif nombre == "KPIs_El_Nino":
                fin = _tabla(ws, kpis, encabezado)
                _resaltar_filas(ws, encabezado, len(kpis.columns), [i + 1 for i, e in enumerate(kpis["Escenario"])
                                                                     if e == "base"])
                _separadores(ws, encabezado, len(kpis.columns), [4, 7])
                notas = [
                    f"Nota: «Por {_n(p.escalas.por_100k, 0)} hogares» y «Universo EPM» ({_n(p.escalas.universo_epm, 0)} "
                    f"hogares) escalan linealmente los resultados de la muestra de {n} hogares; son escenarios "
                    "ilustrativos, no predicciones de toda la población de EPM.",
                    NOTA_CARTERA,
                ]
                for k, nota in enumerate(notas):
                    ws.cell(row=fin + 2 + k, column=1, value=nota).font = Font(italic=True, size=10, color="6B7280")
            elif nombre == "Sensibilidad":
                # Dos tablas independientes en la misma hoja (la guía fija 6 hojas). Solo se fija la banda de marca,
                # para que el encabezado de la primera tabla no quede sobre la segunda.
                encabezado += 1
                fin = _tabla(ws, sens_alza, encabezado, f"Sensibilidad al alza tarifaria · muestra de {n} hogares",
                             filtro=False)
                _como_tabla_excel(ws, "SensibilidadAlza", encabezado, sens_alza)
                _resaltar_filas(ws, encabezado, len(sens_alza.columns),
                                [i + 1 for i, a in enumerate(sens_alza["Alza tarifaria (%)"]) if a == alza_base])
                tau = round(100 * p.umbrales.tau, 4)
                for i, a in enumerate(sens_alza["Alza tarifaria (%)"]):
                    if a == tau:  # umbral τ: explica el salto de clientes en riesgo
                        for j in range(1, len(sens_alza.columns) + 1):
                            celda = ws.cell(row=encabezado + i + 1, column=j)
                            celda.fill = PatternFill("solid", fgColor="FDECEC")
                            celda.font = Font(bold=True, color=TEXTO_SEMAFORO["rojo"])
                # Leyenda de los resaltados.
                leyenda = fin + 1
                ws.cell(row=leyenda, column=1).fill = PatternFill("solid", fgColor=BASE_FONDO)
                ws.cell(row=leyenda, column=1, value=f"Escenario base ({alza_base:.0f} %)".replace(".", ","))
                ws.cell(row=leyenda, column=2).fill = PatternFill("solid", fgColor="FDECEC")
                ws.cell(row=leyenda, column=2, value=f"Umbral del {tau:.0f} %")
                for j in (1, 2):
                    ws.cell(row=leyenda, column=j).font = Font(size=10, color="374151")
                ws.cell(row=fin + 2, column=1, value=NOTA_CARTERA).font = Font(italic=True, size=10, color="6B7280")
                inicio_vpp = fin + 6
                _tabla(ws, sens_vpp, inicio_vpp, "Sensibilidad de la central virtual", filtro=False)
                _como_tabla_excel(ws, "SensibilidadCentralVirtual", inicio_vpp, sens_vpp)
                cambios = [i + 1 for i in range(1, len(sens_vpp))
                           if sens_vpp["Respuesta"].iloc[i] != sens_vpp["Respuesta"].iloc[i - 1]]
                _separadores(ws, inicio_vpp, len(sens_vpp.columns), cambios)
                _resaltar_filas(ws, inicio_vpp, len(sens_vpp.columns),
                                [i + 1 for i, (pp, r) in enumerate(zip(sens_vpp["Participación (%)"], sens_vpp["Respuesta"]))
                                 if pp == participacion_base and r == "base"])
                congelar = f"A{fin_banda}"
            else:
                _tabla_agrupada(ws, supuestos if nombre == "Supuestos" else validacion, encabezado)
            ws.freeze_panes = congelar
            _anchos(ws, encabezado)
            if nombre == "Fichas":
                _alturas(ws, encabezado + 1, fin_fichas)  # según el texto real, tras fijar los anchos
            # Cada hoja abre desde el comienzo (celda A1).
            ws.sheet_view.topLeftCell = "A1"
            for seleccion in ws.sheet_view.selection:
                seleccion.activeCell = "A1"
                seleccion.sqref = "A1"
        if "Sheet" in libro.sheetnames:
            del libro["Sheet"]
        libro.active = 0  # el libro abre en Tabla_ICE


# --- FICHAS.md -------------------------------------------------------------------------------------
def _n(x: float, decimales: int) -> str:
    """Formato es-CO (punto de miles, coma decimal), igual que el dashboard."""
    return f"{x:,.{decimales}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def _pesos(x: float) -> str:
    return f"${_n(x, 0)}"


def escribir_fichas(art: Artefactos, ruta: Path) -> None:
    """Una sección por hogar (los 22, aunque no tengan recomendaciones)."""
    hora = art.manifest.parametros.ventanas.hora_mw
    lineas = [f"# Fichas por hogar · {TITULO}", "",
              f"{EVENTO} · modo {art.manifest.modo} · generado {art.manifest.generado_en:%Y-%m-%d %H:%M}", ""]
    if art.manifest.modo == "mock":
        lineas += ["> **DATOS SINTÉTICOS** — no corresponden a hogares reales.", ""]
    for h in art.hogares.hogares:
        m = h.meta_creg
        lineas += [f"## {h.id_service} · {h.segmento.nombre}", "",
                   f"- **Semáforo:** {h.semaforo.final} (motivo: {h.semaforo.motivo})",
                   f"- **ICE:** {_n(h.ice.total, 1)} / 100 (ranking {h.ice.ranking})"]
        if m.aplica:
            lineas.append(f"- **Meta frente a proyección:** meta {_n(m.meta_kwh_dia, 2)} kWh/día · proyección "
                          f"{_n(m.proyeccion_dic_ene_kwh_dia, 2)} kWh/día · R = {_n(m.r_proyectado, 2)}")
        else:
            motivo = ("autogenerador con créditos de energía" if m.motivo_na == "autogenerador_con_creditos"
                      else "menos de 180 días válidos")
            lineas.append(f"- **Meta frente a proyección:** N/A meta ({motivo})")
        lineas.append("")
        if not h.recomendaciones:
            lineas += ["*Sin recomendaciones.*", ""]
            continue
        lineas += ["| # | Producto | Acción | kWh/mes | COP/mes | W |", "|---|---|---|---|---|---|"]
        for r in sorted(h.recomendaciones, key=lambda r: r.prioridad):
            i = r.impacto
            evento = r.tipo_impacto == "evento"
            cop = (f"{_pesos(i.cop_mes.base)} ({_pesos(i.cop_mes.bajo)}–{_pesos(i.cop_mes.alto)}) · "
                   f"{'remuneración' if evento else 'ahorro'}")
            w = (f"{_n(i.w_20h.base, 1)} ({_n(i.w_20h.bajo, 1)}–{_n(i.w_20h.alto, 1)}) · "
                 f"{'por evento' if evento else f'a las {hora:02d}:00'}")
            lineas.append(f"| {r.prioridad} | {r.nombre_display} | {r.accion} | {_n(i.kwh_mes.base, 2)} "
                          f"({_n(i.kwh_mes.bajo, 2)}–{_n(i.kwh_mes.alto, 2)}) | {cop} | {w} |")
        lineas.append("")
    ruta.write_text("\n".join(lineas), encoding="utf-8")


# --- CLI -------------------------------------------------------------------------------------------
def construir(modo: str) -> Path:
    """Genera la entrega y devuelve la carpeta. El modo mock nunca escribe en entrega/."""
    art = cargar(modo)
    salida = repo_root() / "entrega" if modo == "real" else Path(tempfile.mkdtemp(prefix="ice_entrega_mock_"))
    excel = salida / "ICE_Meta_resultados.xlsx"
    escribir_excel(art, excel)
    escribir_fichas(art, salida / "FICHAS.md")
    if excel.stat().st_size > LIMITE_BYTES:
        raise ErrorEntrega(f"{excel.name} pesa {excel.stat().st_size:,} bytes; el límite es 4 MB.")
    return salida


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera el Excel de resultados y FICHAS.md (§9.1).")
    parser.add_argument("--modo", choices=("real", "mock"), default="real")
    args = parser.parse_args(argv)
    try:
        salida = construir(args.modo)
    except ErrorEntrega as e:
        print(f"Error: {e}")
        return 1
    print(f"Entrega {args.modo} generada en {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
