"""Validador del contrato y auditoría del repositorio (docs/03 §6.9).

    python -m contract.validate validar <dir> [--publicacion]
    python -m contract.validate auditar-repo

Imprime solo un resumen. Código de salida 0 si todo pasa y 1 si algo falla.
Las reglas B se evalúan con `manifest.parametros`, nunca con constantes del código.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from contract import reglas
from contract.parametros import PRODUCTOS, repo_root
from contract.schemas import (
    Artefactos,
    FilaIceTabla,
    HogaresArchivo,
    KpiBloque,
    KpisNino,
    Manifest,
    SegmentosArchivo,
    Validacion,
)

ARCHIVOS = ("manifest.json", "ice_tabla.csv", "hogares.json", "segmentos.json", "kpis_nino.json", "validacion.json")
IDS = [f"H{i:02d}" for i in range(1, 23)]
ESCENARIOS = ("bajo", "base", "alto")
METRICAS_IMPACTO = ("kwh_mes", "cop_mes", "w_20h")
CAPAS = ("permanente", "alta_potencia", "motores", "resto")

Fallas = dict[str, list[str]]


# --- Utilidades ---------------------------------------------------------------------------
def _decimales(campo: str) -> int:
    """Decimales de §6.1: 6 en MW, MWh y GWh; 0 en COP; 4 en el resto."""
    if campo.startswith(("gwh", "mw")) or "_mw" in campo or "_gwh" in campo:
        return 6
    if "cop" in campo:
        return 0
    return 4


def _coincide(a: float, b: float, campo: str, f: float = 0.0) -> bool:
    """Tolerancia de B.6: |a − b| ≤ (1 + f) · 0,5 · 10^(−d) + 1e-9."""
    return abs(a - b) <= (1 + f) * 0.5 * 10 ** (-_decimales(campo)) + 1e-9


def _iguales(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and math.isclose(a, b, rel_tol=0, abs_tol=1e-9)
    return a == b


def _comparar_bloque(a: KpiBloque, b: KpiBloque, f: float, donde: str) -> list[str]:
    fallas = []
    if a.clientes_en_riesgo_n != b.clientes_en_riesgo_n:
        fallas.append(f"{donde}.clientes_en_riesgo_n {a.clientes_en_riesgo_n} ≠ {b.clientes_en_riesgo_n}")
    # clientes_en_riesgo_pct es intensiva: se compara sin escala.
    if not _coincide(a.clientes_en_riesgo_pct, b.clientes_en_riesgo_pct, "clientes_en_riesgo_pct"):
        fallas.append(f"{donde}.clientes_en_riesgo_pct {a.clientes_en_riesgo_pct} ≠ {b.clientes_en_riesgo_pct:.4f}")
    for campo in ("gwh_ahorrados", "mw_estructurales", "mw_evento_vpp", "mwh_evento_vpp",
                  "valor_evento_vpp_cop", "cartera_expuesta_cop"):
        va, vb = getattr(a, campo), getattr(b, campo)
        if not _coincide(va, vb, campo, f):
            fallas.append(f"{donde}.{campo} {va} ≠ {vb}")
    for campo in ("horas_demanda_nacional", "dias_termica"):
        va, vb = getattr(a.equivalencias, campo), getattr(b.equivalencias, campo)
        if not _coincide(va, vb, campo, f):
            fallas.append(f"{donde}.equivalencias.{campo} {va} ≠ {vb}")
    return fallas


# --- A · Esquema -----------------------------------------------------------------------------
def _leer_ice_tabla(ruta: Path) -> list[FilaIceTabla]:
    df = pd.read_csv(ruta, dtype={"id_service": str, "segmento_id": str})
    columnas = list(FilaIceTabla.model_fields)
    if list(df.columns) != columnas:
        raise ValueError("las columnas no coinciden con §6.3 (nombres u orden)")
    df = df.astype(object).where(df.notna(), None)
    return [FilaIceTabla.model_validate(fila) for fila in df.to_dict("records")]


def validar_esquema(directorio: Path) -> tuple[Artefactos | None, Fallas]:
    """Bloque A: lee los 6 archivos y los parsea con su modelo. Devuelve (artefactos o None, fallas)."""
    directorio = Path(directorio)
    fallas: Fallas = {"A": []}
    faltan = [n for n in ARCHIVOS if not (directorio / n).is_file()]
    if faltan:
        fallas["A"].append(f"faltan archivos: {', '.join(faltan)}")
        return None, fallas

    modelos = {"manifest.json": Manifest, "hogares.json": HogaresArchivo, "segmentos.json": SegmentosArchivo,
               "kpis_nino.json": KpisNino, "validacion.json": Validacion}
    leidos = {}
    for nombre in ARCHIVOS:
        try:
            if nombre == "ice_tabla.csv":
                leidos[nombre] = _leer_ice_tabla(directorio / nombre)
            else:
                texto = (directorio / nombre).read_text(encoding="utf-8")
                leidos[nombre] = modelos[nombre].model_validate_json(texto)
        except (ValidationError, ValueError) as e:
            primera = str(e).splitlines()[:3]
            fallas["A"].append(f"{nombre} no parsea con su modelo: {' | '.join(primera)}")
    if fallas["A"]:
        return None, fallas

    art = Artefactos(manifest=leidos["manifest.json"], ice_tabla=leidos["ice_tabla.csv"],
                     hogares=leidos["hogares.json"], segmentos=leidos["segmentos.json"],
                     kpis_nino=leidos["kpis_nino.json"], validacion=leidos["validacion.json"])
    for donde, version in (("manifest", art.manifest.contract_version), ("hogares", art.hogares.contract_version)):
        if version != "1.0.0":
            fallas["A"].append(f"{donde}.contract_version = {version!r}; se espera '1.0.0'")
    for donde, ids in (("hogares.json", [h.id_service for h in art.hogares.hogares]),
                       ("ice_tabla.csv", [f.id_service for f in art.ice_tabla])):
        if len(ids) != len(set(ids)) or sorted(ids) != IDS:
            fallas["A"].append(f"{donde}: los ids no son H01–H22 únicos")
        elif ids != IDS:
            fallas["A"].append(f"{donde}: no está ordenado por id_service")
    return (None if fallas["A"] else art), fallas


# --- B · Coherencia --------------------------------------------------------------------------
def _bloque_b(art: Artefactos, directorio: Path) -> Fallas:
    p = art.manifest.parametros
    u = p.umbrales
    alza = p.escenarios.alza_base
    hogares = art.hogares.hogares
    por_id = {h.id_service: h for h in hogares}
    f: Fallas = {f"B.{i}": [] for i in range(1, 11)}

    # B.1 · ice_tabla y hogares coinciden.
    for fila in art.ice_tabla:
        h = por_id[fila.id_service]
        productos = [r.nombre_display for r in sorted(h.recomendaciones, key=lambda r: r.prioridad)]
        productos += [None] * (3 - len(productos))
        pares = {
            "ice": (fila.ice, h.ice.total), "cb": (fila.cb, h.ice.cb), "pf": (fila.pf, h.ice.pf),
            "mm": (fila.mm, h.ice.mm), "sp": (fila.sp, h.ice.sp), "semaforo": (fila.semaforo, h.semaforo.final),
            "semaforo_meta": (fila.semaforo_meta, h.semaforo.meta),
            "semaforo_pago": (fila.semaforo_pago, h.semaforo.pago), "p_mora": (fila.p_mora, h.pago.p_mora),
            **{f"uso_{c}_pct": (getattr(fila, f"uso_{c}_pct"), getattr(h.usos.pct, c)) for c in CAPAS},
            **{f"producto_{i}": (getattr(fila, f"producto_{i}"), productos[i - 1]) for i in (1, 2, 3)},
        }
        for campo, (a, b) in pares.items():
            if not _iguales(a, b):
                f["B.1"].append(f"{fila.id_service}.{campo}: ice_tabla {a} ≠ hogares {b}")

    for h in hogares:
        i = h.id_service
        # B.2 · ICE total.
        total, _ = reglas.ice_total(h.ice.cb, h.ice.pf, h.ice.mm, h.ice.sp, p.ice.pesos)
        if abs(h.ice.total - total) > 0.05:
            f["B.2"].append(f"{i}: ice.total {h.ice.total} ≠ {total:.4f} (± 0,05)")

        # B.3 · Semáforos con alza_base y los umbrales de manifest.parametros.
        meta = reglas.semaforo_meta(h.meta_creg.r_proyectado, u)
        df_base = reglas.delta_f(h.pago.delta_f_recargo, alza)
        pago = reglas.semaforo_pago(h.pago.p_mora, df_base, u)
        final, motivo = reglas.semaforo_final(meta, pago)
        esperado = (final, meta, pago, motivo)
        actual = (h.semaforo.final, h.semaforo.meta, h.semaforo.pago, h.semaforo.motivo)
        if actual != esperado:
            f["B.3"].append(f"{i}: semáforo (final, meta, pago, motivo) {actual} ≠ {esperado}")
        if h.pago.en_riesgo_base != reglas.en_riesgo(h.pago.p_mora, df_base, u):
            f["B.3"].append(f"{i}: en_riesgo_base no coincide con reglas.en_riesgo")

        # B.4 · Capas NILM y usos.
        perfil = h.usos.perfil_24h_kwh
        for hora in range(24):
            capas = [getattr(perfil, c)[hora] for c in CAPAS]
            if abs(sum(capas) - perfil.total[hora]) > 1e-3:
                f["B.4"].append(f"{i}: a las {hora} h las 4 capas suman {sum(capas):.4f} ≠ total {perfil.total[hora]}")
            if min(capas) < 0:
                f["B.4"].append(f"{i}: capa negativa a las {hora} h")
        suma_pct = sum(getattr(h.usos.pct, c) for c in CAPAS)
        if abs(suma_pct - 100) > 0.1:
            f["B.4"].append(f"{i}: usos.pct suma {suma_pct:.4f} (100 ± 0,1)")

        # B.5 · Recomendaciones.
        recs = h.recomendaciones
        if not 1 <= len(recs) <= 3 or [r.prioridad for r in recs] != list(range(1, len(recs) + 1)):
            f["B.5"].append(f"{i}: se esperan 1–3 recomendaciones con prioridades consecutivas")
        tipos = {(pr.codigo, pr.subproducto): pr for pr in PRODUCTOS}
        for r in recs:
            pr = tipos.get((r.codigo, r.subproducto))
            if pr is None:
                f["B.5"].append(f"{i} P{r.prioridad}: combinación inválida ({r.codigo}, {r.subproducto})")
                continue
            if r.nombre_display != pr.nombre_display or r.tipo_impacto != pr.tipo_impacto:
                f["B.5"].append(f"{i} P{r.prioridad}: nombre_display o tipo_impacto distinto de §6.1")
            for m in METRICAS_IMPACTO:
                v = getattr(r.impacto, m)
                if min(v.bajo, v.base, v.alto) < 0:
                    f["B.5"].append(f"{i} P{r.prioridad}: impacto {m} negativo")
                if (r.prioridad == 1 or r.tipo_impacto == "evento") and not v.bajo <= v.base <= v.alto:
                    f["B.5"].append(f"{i} P{r.prioridad}: impacto {m} no cumple bajo ≤ base ≤ alto")
        for m in METRICAS_IMPACTO:
            est = [getattr(r.impacto, m) for r in recs if r.tipo_impacto == "estructural"]
            sb, sm, sa = (sum(getattr(v, e) for v in est) for e in ESCENARIOS)
            if not sb <= sm <= sa:
                f["B.5"].append(f"{i}: la suma estructural de {m} no cumple bajo ≤ base ≤ alto")

        # B.8 (parte por hogar) · prop_arquetipos suma 1.
        if abs(sum(h.segmento.prop_arquetipos.values()) - 1) > 1e-3:
            f["B.8"].append(f"{i}: prop_arquetipos no suma 1 ± 1e-3")

        # B.9 · Calidad.
        if h.calidad.huecos_internos_pct != 0 or h.calidad.duplicados_n != 0:
            f["B.9"].append(f"{i}: huecos_internos_pct y duplicados_n deben ser 0")

    # B.3 · Umbrales: en mock 0,30 · 0,55; en real y parcial, los recalibrados (§7.7).
    if art.manifest.modo == "mock":
        if (u.p_amarillo, u.p_rojo) != (0.30, 0.55):
            f["B.3"].append(f"umbrales del mock {u.p_amarillo} · {u.p_rojo}; se esperan 0,30 · 0,55")
    else:
        pa, pr = reglas.umbrales_recalibrados([h.pago.p_mora for h in hogares], u)
        if not (_coincide(u.p_amarillo, pa, "p_amarillo") and _coincide(u.p_rojo, pr, "p_rojo")):
            f["B.3"].append(f"umbrales {u.p_amarillo} · {u.p_rojo} ≠ recalibrados {pa:.4f} · {pr:.4f}")

    # B.6 · KPIs: muestra_22 recalculada; por_100k y universo_epm escalan la muestra.
    kpis = art.kpis_nino.kpis
    n = art.manifest.n_hogares
    escalas = {"por_100k": p.escalas.por_100k, "universo_epm": p.escalas.universo_epm}
    muestra = {e: reglas.kpis_bloque(hogares, e, alza, p) for e in ESCENARIOS}
    for e in ESCENARIOS:
        f["B.6"] += _comparar_bloque(getattr(kpis.muestra_22, e), muestra[e], 0.0, f"muestra_22.{e}")
        for escala, universo in escalas.items():
            esperado = reglas.escalar(muestra[e], universo, n)
            f["B.6"] += _comparar_bloque(getattr(getattr(kpis, escala), e), esperado, universo / n, f"{escala}.{e}")

    # B.7 · Sensibilidades.
    punto = [s for s in art.kpis_nino.sensibilidad_alza if _iguales(s.alza_pct, alza * 100)]
    if len(punto) != 1:
        f["B.7"].append(f"sensibilidad_alza no tiene un único punto en alza_pct = {alza * 100}")
    else:
        s, base = punto[0], kpis.muestra_22.base
        if (s.clientes_en_riesgo_n != base.clientes_en_riesgo_n
                or not _coincide(s.clientes_en_riesgo_pct, base.clientes_en_riesgo_pct, "clientes_en_riesgo_pct")
                or not _coincide(s.cartera_expuesta_cop, base.cartera_expuesta_cop, "cartera_expuesta_cop")):
            f["B.7"].append("sensibilidad_alza en alza_base no coincide con el KPI muestra/base")
    for s in art.kpis_nino.sensibilidad_vpp:
        mw = reglas.mw_evento(hogares, s.participacion_pct / 100, getattr(p.escenarios.respuesta_vpp, s.respuesta))
        if not _coincide(s.mw_evento_muestra, mw, "mw_evento_muestra"):
            f["B.7"].append(f"sensibilidad_vpp {s.participacion_pct} % · {s.respuesta}: {s.mw_evento_muestra} ≠ {mw:.6f}")

    # B.8 · Segmentos y arquetipos.
    seg = art.segmentos
    todos = [i for s in seg.segmentos for i in s.hogares]
    if len(todos) != len(set(todos)) or sorted(todos) != IDS:
        f["B.8"].append("los segmentos no son disjuntos o su unión no son los 22 hogares")
    for s in seg.segmentos:
        if s.n_hogares != len(s.hogares):
            f["B.8"].append(f"{s.id}: n_hogares {s.n_hogares} ≠ {len(s.hogares)}")
    for a in seg.arquetipos:
        if abs(sum(a.curva_norm_24h) - 1) > 2e-3:
            f["B.8"].append(f"{a.id}: curva_norm_24h suma {sum(a.curva_norm_24h):.4f} (1 ± 2e-3)")

    # B.10 · sha256 y bytes de manifest.archivos.
    listados = {a.nombre: a for a in art.manifest.archivos}
    if set(listados) != set(ARCHIVOS[1:]):
        f["B.10"].append("manifest.archivos no lista exactamente los otros 5 archivos")
    for nombre, a in listados.items():
        ruta = directorio / nombre
        if not ruta.is_file():
            continue
        contenido = ruta.read_bytes()
        if len(contenido) != a.bytes or hashlib.sha256(contenido).hexdigest() != a.sha256:
            f["B.10"].append(f"{nombre}: sha256 o bytes no coinciden con el manifest")
    return f


# --- C · Publicación -------------------------------------------------------------------------
_CLAVES_FECHA = re.compile(r"fecha|date|timestamp", re.IGNORECASE)
_LISTA_BLANCA = {"manifest.json": {"generado_en", "fecha_corte"}, "kpis_nino.json": {"ventana_nino"},
                 "segmentos.json": {"meses"}, "hogares.json": {"inicio_serie", "fin_serie"}}


def _claves(obj, ruta=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k, f"{ruta}.{k}" if ruta else k
            yield from _claves(v, f"{ruta}.{k}" if ruta else k)
    elif isinstance(obj, list):
        for v in obj:
            yield from _claves(v, ruta)


def _listas(obj, ruta=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _listas(v, f"{ruta}.{k}" if ruta else k)
    elif isinstance(obj, list):
        yield ruta, len(obj)
        for v in obj:
            yield from _listas(v, ruta)


def _bloque_c(art: Artefactos | None, directorio: Path) -> Fallas:
    f: Fallas = {f"C.{i}": [] for i in range(1, 5)}
    extra = sorted(p.name for p in directorio.iterdir() if p.name not in ARCHIVOS)
    if extra:
        f["C.1"].append(f"archivos de más: {', '.join(extra)}")

    for nombre in ARCHIVOS:
        ruta = directorio / nombre
        if not ruta.is_file():
            continue
        if ruta.stat().st_size >= 1_000_000:
            f["C.3"].append(f"{nombre} pesa {ruta.stat().st_size:,} bytes (< 1 MB)")
        if nombre == "ice_tabla.csv":
            columnas = pd.read_csv(ruta, nrows=0).columns
            f["C.2"] += [f"ice_tabla.csv: columna {c}" for c in columnas if _CLAVES_FECHA.search(c)]
            continue
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        blanca = _LISTA_BLANCA.get(nombre, set())
        f["C.2"] += [f"{nombre}: clave {ruta_clave}" for clave, ruta_clave in _claves(datos)
                     if _CLAVES_FECHA.search(clave) and clave not in blanca]
        if nombre == "hogares.json":
            for ruta_lista, largo in _listas(datos):
                if ruta_lista == "hogares":
                    continue  # la lista raíz de 22 hogares
                if largo != 24 and largo > 3:
                    f["C.2"].append(f"hogares.json: lista {ruta_lista} con {largo} elementos (24 o ≤ 3)")

    if art is not None and art.manifest.modo not in ("real", "parcial"):
        f["C.4"].append(f"modo = {art.manifest.modo}; para publicar debe ser real o parcial")
    return f


# --- API ---------------------------------------------------------------------------------------
def validar(directorio: Path, publicacion: bool = False) -> Fallas:
    """Valida A + B (y C con `publicacion` o en modo parcial). Devuelve las fallas por regla."""
    directorio = Path(directorio)
    art, fallas = validar_esquema(directorio)
    if art is not None:
        fallas |= _bloque_b(art, directorio)
    if publicacion or (art is not None and art.manifest.modo == "parcial"):
        fallas |= _bloque_c(art, directorio)
    return fallas


_CSV_PERMITIDOS = {"artifacts/mock/ice_tabla.csv", "artifacts/real/ice_tabla.csv"}


def _prohibida(ruta: str) -> bool:
    return (ruta.startswith("data/") or ruta.startswith("artifacts/interim/") or ruta.endswith((".zip", ".parquet"))
            or (ruta.endswith(".csv") and ruta not in _CSV_PERMITIDOS))


def auditar_repo() -> list[str]:
    """Rutas prohibidas en el índice o en el historial de Git (D)."""
    rutas = set()
    for comando in (["git", "ls-files"], ["git", "log", "--all", "--name-only", "--format="]):
        salida = subprocess.run(comando, cwd=repo_root(), capture_output=True, text=True, check=True).stdout
        rutas |= {r.strip() for r in salida.splitlines() if r.strip()}
    return sorted(r for r in rutas if _prohibida(r))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validador del contrato v1.0.0 (§6.9).")
    sub = parser.add_subparsers(dest="comando", required=True)
    v = sub.add_parser("validar", help="valida una carpeta de artefactos")
    v.add_argument("directorio")
    v.add_argument("--publicacion", action="store_true")
    sub.add_parser("auditar-repo", help="busca datos prohibidos en Git")
    args = parser.parse_args(argv)

    if args.comando == "auditar-repo":
        rutas = auditar_repo()
        print("OK" if not rutas else "\n".join(rutas))
        return 0 if not rutas else 1

    directorio = Path(args.directorio)
    directorio = directorio if directorio.is_absolute() else repo_root() / directorio
    fallas = validar(directorio, args.publicacion)
    for regla, mensajes in fallas.items():
        if mensajes:
            print(f"{regla}: FALLA ({len(mensajes)}) · {mensajes[0]}")
        else:
            print(f"{regla}: OK")
    total = sum(len(m) for m in fallas.values())
    print("Resultado: OK" if total == 0 else f"Resultado: FALLA ({total})")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
