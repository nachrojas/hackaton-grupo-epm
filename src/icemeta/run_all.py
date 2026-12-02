"""Orquestador del pipeline ICE Meta (docs/03 §7.0).

    python -m icemeta.run_all [--hasta ETAPA] [--parcial]

Cada etapa se importa en diferido: `--help` y las etapas ya construidas
funcionan aunque falten las posteriores. La consola solo muestra avance,
tiempos y métricas agregadas, nunca datos crudos ni secretos (§4.5).
"""

import argparse
import dataclasses
import importlib
import importlib.util
import logging
import random
import sys
import time
from typing import Any, Callable

from icemeta.config import Config, ErrorPipeline, cargar_config

ETAPAS: tuple[str, ...] = (
    "etl",
    "ciclos",
    "nilm",
    "perfiles",
    "linea_base",
    "meta_creg",
    "mora",
    "ice",
    "recomendador",
    "kpis",
    "export",
)

# Campos de `export.Resultados` (§7.0), además de `semilla`.
CAMPOS_RESULTADOS: tuple[str, ...] = (
    "datos",
    "ciclos",
    "reporte_ciclos",
    "capas",
    "perfiles",
    "linea_base",
    "metas",
    "mora",
    "indices",
    "planes",
    "hogares",
    "kpis",
    "p",
)

PAQUETE = "icemeta"
log = logging.getLogger("icemeta.run_all")

Estado = dict[str, Any]
Paso = Callable[[Estado, Config, str], None]


class EtapaNoDisponible(RuntimeError):
    """Una etapa, o algo que necesita, aún no existe en el repositorio."""


# --------------------------------------------------------------------------- utilidades


def _modulo_disponible(modulo: str) -> bool:
    nombre = f"{PAQUETE}.{modulo}"
    return nombre in sys.modules or importlib.util.find_spec(nombre) is not None


def _atributo(modulo: str, nombre: str) -> Any:
    """Importa `icemeta.<modulo>` en diferido y devuelve `nombre`, con errores claros."""
    ruta = f"{PAQUETE}.{modulo}"
    try:
        mod = importlib.import_module(ruta)
    except ImportError as exc:
        if exc.name == ruta:
            raise EtapaNoDisponible(f"Falta src/icemeta/{modulo}.py.") from None
        raise EtapaNoDisponible(f"{ruta} no se pudo importar: {exc}") from exc
    try:
        return getattr(mod, nombre)
    except AttributeError:
        raise EtapaNoDisponible(f"{ruta} aún no define '{nombre}' (docs/03 §7.0).") from None


def _parametros(obligatorio: bool = True) -> Any:
    """`p` de §7.0: `contract.parametros.parametros_por_defecto()` (T0.5).

    Si T0.5 aún no existe, devuelve None cuando `p` no es obligatorio (ciclos no lo
    usa) y lanza EtapaNoDisponible cuando lo es.
    """
    try:
        from contract.parametros import parametros_por_defecto
    except ImportError as exc:
        if not obligatorio:
            log.info("Sin contract.parametros.parametros_por_defecto() (T0.5): ciclos corre con p = None.")
            return None
        raise EtapaNoDisponible(
            "Falta contract.parametros.parametros_por_defecto() (T0.5, docs/03 §6.2.1); "
            f"sin él solo se puede correr hasta --hasta ciclos. Detalle: {exc}"
        ) from exc
    return parametros_por_defecto()


def _fijar_semilla(seed: int) -> None:
    random.seed(seed)
    try:
        import numpy as np
    except ImportError:
        return
    np.random.seed(seed)


def _guardar_interim(cfg: Config, nombre: str, tabla: Any) -> None:
    """Las etapas son puras: el orquestador guarda sus tablas en artifacts/interim/ (§7.0)."""
    tabla.to_parquet(cfg.interim_dir / f"{nombre}.parquet", index=False)


def _resumen(metricas: dict[str, Any]) -> str:
    return ", ".join(f"{k}={round(v, 4) if isinstance(v, float) else v}" for k, v in metricas.items())


# ------------------------------------------------------------ etapas (firmas de §7.0)


def _etl(e: Estado, cfg: Config, modo: str) -> None:
    datos = _atributo("etl", "cargar")(cfg.data_dir)
    e["datos"] = datos
    for nombre in _atributo("etl", "TABLAS_INTERIM"):  # §7.1, punto 13
        _guardar_interim(cfg, nombre, getattr(datos, nombre))
    log.info("ETL: %s", _resumen(datos.validacion["etl"]))


def _ciclos(e: Estado, cfg: Config, modo: str) -> None:
    construir = _atributo("ciclos", "construir")
    conciliar = _atributo("ciclos", "conciliar")
    e["ciclos"] = construir(e["datos"], e["p"])
    e["reporte_ciclos"] = conciliar(e["ciclos"], e["datos"], e["p"])
    _guardar_interim(cfg, "ciclos", e["ciclos"].tabla)
    # §7.2: L* y conciliación, solo agregados.
    log.info("Conciliación: %s", _resumen(dataclasses.asdict(e["reporte_ciclos"])))


def _nilm(e: Estado, cfg: Config, modo: str) -> None:
    e["capas"] = _atributo("nilm", "descomponer")(e["datos"], e["p"])


def _perfiles(e: Estado, cfg: Config, modo: str) -> None:
    e["perfiles"] = _atributo("perfiles", "segmentar")(e["datos"], e["capas"], e["p"])


def _linea_base(e: Estado, cfg: Config, modo: str) -> None:
    e["linea_base"] = _atributo("linea_base", "calcular")(e["datos"], e["capas"], e["p"])


def _meta_creg(e: Estado, cfg: Config, modo: str) -> None:
    e["metas"] = _atributo("meta_creg", "calcular")(e["datos"], e["ciclos"], e["p"])


def _mora(e: Estado, cfg: Config, modo: str) -> None:
    # --parcial no llega aquí: el respaldo con regla_base es interno de mora.py (§7.7, §7.11).
    e["mora"] = _atributo("mora", "modelar")(e["datos"], e["p"])


def _ice(e: Estado, cfg: Config, modo: str) -> None:
    calcular = _atributo("ice", "calcular")
    e["indices"] = calcular(e["capas"], e["perfiles"], e["metas"], e["mora"], e["p"])


def _recomendador(e: Estado, cfg: Config, modo: str) -> None:
    recomendar = _atributo("recomendador", "recomendar")
    e["planes"] = recomendar(
        e["datos"], e["capas"], e["perfiles"], e["linea_base"],
        e["metas"], e["mora"], e["indices"], e["p"],
    )


def _kpis(e: Estado, cfg: Config, modo: str) -> None:
    construir_hogares = _atributo("export", "construir_hogares")
    calcular = _atributo("kpis", "calcular")
    e["hogares"] = construir_hogares(
        e["datos"], e["ciclos"], e["capas"], e["perfiles"], e["linea_base"],
        e["metas"], e["mora"], e["indices"], e["planes"], e["p"],
    )
    e["kpis"] = calcular(e["hogares"], e["p"])


def _export(e: Estado, cfg: Config, modo: str) -> None:
    Resultados = _atributo("export", "Resultados")
    exportar = _atributo("export", "exportar")
    resultados = Resultados(**{campo: e[campo] for campo in CAMPOS_RESULTADOS}, semilla=cfg.seed)
    e["ruta_export"] = exportar(resultados, cfg.real_dir, modo)
    log.info("Artefactos (modo %s) en %s", modo, e["ruta_export"])


_PASOS: dict[str, Paso] = {
    "etl": _etl,
    "ciclos": _ciclos,
    "nilm": _nilm,
    "perfiles": _perfiles,
    "linea_base": _linea_base,
    "meta_creg": _meta_creg,
    "mora": _mora,
    "ice": _ice,
    "recomendador": _recomendador,
    "kpis": _kpis,
    "export": _export,
}

# Módulos que necesita cada etapa: `kpis` también usa export.construir_hogares.
_MODULOS: dict[str, tuple[str, ...]] = {etapa: (etapa,) for etapa in ETAPAS} | {
    "kpis": ("kpis", "export")
}


def _verificar_modulos(etapas: tuple[str, ...]) -> None:
    """Falla rápido, antes de tocar disco, si falta el módulo de alguna etapa pedida."""
    faltantes = [
        (etapa, modulo)
        for etapa in etapas
        for modulo in _MODULOS[etapa]
        if not _modulo_disponible(modulo)
    ]
    if faltantes:
        etapa, modulo = faltantes[0]
        pendientes = ", ".join(dict.fromkeys(m for _, m in faltantes))
        raise EtapaNoDisponible(
            f"La etapa '{etapa}' aún no está implementada: falta src/icemeta/{modulo}.py. "
            f"Módulos pendientes hasta '{etapas[-1]}': {pendientes}."
        )


# --------------------------------------------------------------------------- orquestador


def ejecutar(hasta: str = "export", parcial: bool = False, config: Config | None = None) -> Estado:
    """Corre las etapas desde `etl` hasta `hasta` (incluida) y devuelve sus resultados."""
    if hasta not in ETAPAS:
        raise ValueError(f"Etapa desconocida: {hasta!r}. Opciones: {', '.join(ETAPAS)}.")
    etapas = ETAPAS[: ETAPAS.index(hasta) + 1]
    _verificar_modulos(etapas)
    if config is None:
        config = cargar_config()
    modo = "parcial" if parcial else "real"
    if parcial and hasta != "export":
        log.warning("--parcial solo afecta a la etapa export; con --hasta %s no tiene efecto.", hasta)

    estado: Estado = {}
    if len(etapas) > 1:
        # p solo es obligatorio más allá de ciclos, que no lo usa (§7.0).
        estado["p"] = _parametros(obligatorio=len(etapas) > 2)
    config.interim_dir.mkdir(parents=True, exist_ok=True)
    _fijar_semilla(config.seed)

    log.info("Pipeline ICE Meta: %d etapa(s), de etl a %s.", len(etapas), hasta)
    inicio = time.perf_counter()
    for i, etapa in enumerate(etapas, start=1):
        log.info("[%d/%d] %s...", i, len(etapas), etapa)
        t0 = time.perf_counter()
        _PASOS[etapa](estado, config, modo)
        log.info("[%d/%d] %s listo en %.1f s", i, len(etapas), etapa, time.perf_counter() - t0)
    log.info("Pipeline completado hasta '%s' en %.1f s.", hasta, time.perf_counter() - inicio)
    return estado


# --------------------------------------------------------------------------------- CLI


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m icemeta.run_all",
        description="Pipeline ICE Meta (docs/03 §7.0): corre las etapas en orden desde etl.",
        epilog="Etapas en orden: " + ", ".join(ETAPAS) + ".",
    )
    parser.add_argument(
        "--hasta",
        choices=ETAPAS,
        default="export",
        metavar="ETAPA",
        help="última etapa a ejecutar, incluida (por defecto: export)",
    )
    parser.add_argument(
        "--parcial",
        action="store_true",
        help="export preliminar con modo=parcial en artifacts/real (docs/03 §7.11, punto 3)",
    )
    return parser


def _consola_utf8() -> None:
    """Salida en UTF-8 aunque la consola esté redirigida (en Windows sería cp1252)."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv: list[str] | None = None) -> int:
    _consola_utf8()
    args = construir_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S"
    )
    try:
        config = cargar_config()
    except ValueError as exc:
        log.error("Configuración inválida: %s", exc)
        return 1
    try:
        ejecutar(hasta=args.hasta, parcial=args.parcial, config=config)
    except (EtapaNoDisponible, ErrorPipeline) as exc:  # un ValueError ajeno sigue con su traceback
        log.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
