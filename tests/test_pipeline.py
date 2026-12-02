"""Pruebas del pipeline: configuración y orquestador (T1.1, docs/03 §4.2 y §7.0),
ETL (T1.2, §7.1) y ciclos (T1.3, §7.2).

Todas las escrituras van a carpetas temporales. Las pruebas del orquestador
simulan las etapas con módulos falsos y las de ETL y ciclos usan datos
sintéticos inventados. Solo las pruebas con el fixture `datos_reales` leen
data/ y únicamente comparan agregados; se omiten si los CSV no están (solo
existen en el equipo de Ignacio).
"""

import csv
import logging
import os
import random
import subprocess
import sys
import types
from dataclasses import FrozenInstanceError, asdict, dataclass, fields

import numpy as np
import pandas as pd
import pytest

import contract.parametros
from contract.parametros import repo_root
from icemeta import ciclos as ciclos_mod
from icemeta import config as config_mod
from icemeta import etl, run_all
from icemeta.config import Config, ErrorPipeline, cargar_config

RAIZ = repo_root()
CLAVES_ICE = ("ICE_DATA_MODE", "ICE_ARTIFACTS_DIR", "ICE_DATA_DIR", "ICE_SEED", "ICE_DEMO_HOGAR")


@pytest.fixture
def sin_entorno(monkeypatch):
    """Quita las variables ICE_* y las restaura al terminar, aunque un .env las cree."""
    for clave in CLAVES_ICE:
        monkeypatch.setenv(clave, "")  # registra el valor original para restaurarlo
        monkeypatch.delenv(clave)


@pytest.fixture
def sin_dotenv(monkeypatch, sin_entorno):
    """Además ignora un .env local del desarrollador."""
    monkeypatch.setattr(config_mod, "_cargar_dotenv", lambda: None)


@pytest.fixture
def cfg(tmp_path):
    """Config en una carpeta temporal: las pruebas del orquestador no tocan el repositorio."""
    artefactos = tmp_path / "artifacts"
    return Config(
        data_dir=tmp_path / "data",
        artifacts_dir=artefactos,
        interim_dir=artefactos / "interim",
        real_dir=artefactos / "real",
        mock_dir=artefactos / "mock",
        seed=123,
        data_mode="auto",
        demo_hogar=None,
    )


# ------------------------------------------------------------------------- config.py


def test_config_valores_por_defecto(sin_dotenv):
    c = cargar_config()
    assert c.data_dir == RAIZ / "data"
    assert c.artifacts_dir == RAIZ / "artifacts"
    assert c.interim_dir == RAIZ / "artifacts" / "interim"
    assert c.real_dir == RAIZ / "artifacts" / "real"
    assert c.mock_dir == RAIZ / "artifacts" / "mock"
    assert c.seed == 42 and isinstance(c.seed, int)
    assert c.data_mode == "auto"
    assert c.demo_hogar is None


def test_config_variables_de_entorno_sobrescriben(sin_dotenv, monkeypatch, tmp_path):
    monkeypatch.setenv("ICE_DATA_DIR", str(tmp_path / "crudos"))  # absoluta: se respeta
    monkeypatch.setenv("ICE_ARTIFACTS_DIR", "otros/artefactos")  # relativa: desde la raíz
    monkeypatch.setenv("ICE_SEED", "7")
    monkeypatch.setenv("ICE_DATA_MODE", "mock")
    monkeypatch.setenv("ICE_DEMO_HOGAR", "H07")
    c = cargar_config()
    assert c.data_dir == tmp_path / "crudos"
    assert c.artifacts_dir == RAIZ / "otros" / "artefactos"
    assert c.interim_dir == c.artifacts_dir / "interim"
    assert c.real_dir == c.artifacts_dir / "real"
    assert c.mock_dir == c.artifacts_dir / "mock"
    assert (c.seed, c.data_mode, c.demo_hogar) == (7, "mock", "H07")


def test_config_resuelve_desde_repo_root_y_no_desde_cwd(sin_dotenv, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    c = cargar_config()
    assert (RAIZ / "pyproject.toml").is_file()
    assert c.data_dir.is_absolute()
    assert c.data_dir == RAIZ / "data"
    assert c.artifacts_dir == RAIZ / "artifacts"


def test_dotenv_se_lee_desde_repo_root_y_el_entorno_manda(sin_entorno, monkeypatch, tmp_path):
    raiz_falsa = tmp_path / "repo"
    raiz_falsa.mkdir()
    (raiz_falsa / ".env").write_text(
        "ICE_SEED=99\nICE_DATA_DIR=crudos\nICE_DATA_MODE=mock\n", encoding="utf-8"
    )
    otra = tmp_path / "otra"
    otra.mkdir()
    (otra / ".env").write_text("ICE_SEED=1\n", encoding="utf-8")  # señuelo en el cwd
    monkeypatch.setattr(config_mod, "repo_root", lambda: raiz_falsa)
    monkeypatch.chdir(otra)
    monkeypatch.setenv("ICE_DATA_MODE", "real")
    c = cargar_config()
    assert c.seed == 99
    assert c.data_dir == raiz_falsa / "crudos"
    assert c.data_mode == "real"


def test_dotenv_ausente_no_falla(sin_entorno, monkeypatch, tmp_path):
    monkeypatch.setattr(config_mod, "repo_root", lambda: tmp_path)
    c = cargar_config()
    assert c.seed == 42
    assert c.data_dir == tmp_path / "data"


@pytest.mark.parametrize("clave, valor", [("ICE_SEED", "cuarenta"), ("ICE_DATA_MODE", "produccion")])
def test_config_valor_invalido_falla_con_mensaje_claro(sin_dotenv, monkeypatch, clave, valor):
    monkeypatch.setenv(clave, valor)
    with pytest.raises(ValueError, match=clave):
        cargar_config()


def test_config_es_inmutable(sin_dotenv):
    with pytest.raises(FrozenInstanceError):
        cargar_config().seed = 1


# ------------------------------------------------------------------------ run_all.py

ORDEN_LLAMADAS = (
    "etl.cargar",
    "ciclos.construir",
    "ciclos.conciliar",
    "nilm.descomponer",
    "perfiles.segmentar",
    "linea_base.calcular",
    "meta_creg.calcular",
    "mora.modelar",
    "ice.calcular",
    "recomendador.recomendar",
    "export.construir_hogares",
    "kpis.calcular",
    "export.exportar",
)
# Llamadas acumuladas al terminar cada etapa.
LLAMADAS_HASTA = {
    "etl": 1,
    "ciclos": 3,
    "nilm": 4,
    "perfiles": 5,
    "linea_base": 6,
    "meta_creg": 7,
    "mora": 8,
    "ice": 9,
    "recomendador": 10,
    "kpis": 12,
    "export": 13,
}


@dataclass
class _ReporteFalso:
    """Doble de ReporteCiclos: run_all lo registra con dataclasses.asdict."""

    desfase_L_dias: int = 2
    error_mediano_pct: float = 3.14159


class _TablaFalsa:
    """Doble de DataFrame: anota dónde lo guardaría run_all."""

    def __init__(self):
        self.guardada = []

    def to_parquet(self, ruta, index=True):
        self.guardada.append((ruta, index))


# Lo que run_all lee de las etapas etl y ciclos; el resto de etapas devuelve textos.
DATOS_FALSOS = types.SimpleNamespace(validacion={"etl": {"horas_n": 1}})
CICLOS_FALSOS = types.SimpleNamespace(tabla=types.SimpleNamespace(to_parquet=lambda ruta, index=True: None))
REPORTE_FALSO = _ReporteFalso()


def _instalar_etapas_falsas(monkeypatch) -> dict[str, tuple]:
    """Registra módulos `icemeta.<etapa>` falsos que anotan sus argumentos en orden."""
    llamadas: dict[str, tuple] = {}

    def falsa(clave, retorno):
        def funcion(*args):
            llamadas[clave] = args
            return retorno

        return funcion

    modulos = {
        "etl": {"cargar": falsa("etl.cargar", DATOS_FALSOS), "TABLAS_INTERIM": ()},
        "ciclos": {
            "construir": falsa("ciclos.construir", CICLOS_FALSOS),
            "conciliar": falsa("ciclos.conciliar", REPORTE_FALSO),
        },
        "nilm": {"descomponer": falsa("nilm.descomponer", "CAPAS")},
        "perfiles": {"segmentar": falsa("perfiles.segmentar", "PERFILES")},
        "linea_base": {"calcular": falsa("linea_base.calcular", "LINEA_BASE")},
        "meta_creg": {"calcular": falsa("meta_creg.calcular", "METAS")},
        "mora": {"modelar": falsa("mora.modelar", "MORA")},
        "ice": {"calcular": falsa("ice.calcular", "INDICES")},
        "recomendador": {"recomendar": falsa("recomendador.recomendar", "PLANES")},
        "kpis": {"calcular": falsa("kpis.calcular", "KPIS")},
        "export": {
            "construir_hogares": falsa("export.construir_hogares", "HOGARES"),
            "Resultados": lambda **campos: campos,
            "exportar": falsa("export.exportar", "RUTA"),
        },
    }
    for etapa, atributos in modulos.items():
        modulo = types.ModuleType(f"icemeta.{etapa}")
        for nombre, valor in atributos.items():
            setattr(modulo, nombre, valor)
        monkeypatch.setitem(sys.modules, f"icemeta.{etapa}", modulo)
    monkeypatch.setattr(contract.parametros, "parametros_por_defecto", lambda: "P", raising=False)
    return llamadas


def test_etapas_en_orden_exacto():
    assert run_all.ETAPAS == (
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
    assert tuple(run_all._PASOS) == run_all.ETAPAS


@pytest.mark.parametrize("parcial, modo", [(False, "real"), (True, "parcial")])
def test_cableado_completo_segun_firmas_de_7_0(monkeypatch, cfg, parcial, modo):
    llamadas = _instalar_etapas_falsas(monkeypatch)
    estado = run_all.ejecutar(hasta="export", parcial=parcial, config=cfg)

    datos, ciclos = DATOS_FALSOS, CICLOS_FALSOS
    assert tuple(llamadas) == ORDEN_LLAMADAS
    assert llamadas["etl.cargar"] == (cfg.data_dir,)
    assert llamadas["ciclos.construir"] == (datos, "P")
    assert llamadas["ciclos.conciliar"] == (ciclos, datos, "P")
    assert llamadas["nilm.descomponer"] == (datos, "P")
    assert llamadas["perfiles.segmentar"] == (datos, "CAPAS", "P")
    assert llamadas["linea_base.calcular"] == (datos, "CAPAS", "P")
    assert llamadas["meta_creg.calcular"] == (datos, ciclos, "P")
    assert llamadas["mora.modelar"] == (datos, "P")
    assert llamadas["ice.calcular"] == ("CAPAS", "PERFILES", "METAS", "MORA", "P")
    assert llamadas["recomendador.recomendar"] == (
        datos, "CAPAS", "PERFILES", "LINEA_BASE", "METAS", "MORA", "INDICES", "P",
    )
    assert llamadas["export.construir_hogares"] == (
        datos, ciclos, "CAPAS", "PERFILES", "LINEA_BASE", "METAS", "MORA", "INDICES", "PLANES", "P",
    )
    assert llamadas["kpis.calcular"] == ("HOGARES", "P")

    resultados, out_dir, modo_recibido = llamadas["export.exportar"]
    assert out_dir == cfg.real_dir
    assert modo_recibido == modo
    assert resultados == {
        "datos": datos,
        "ciclos": ciclos,
        "reporte_ciclos": REPORTE_FALSO,
        "capas": "CAPAS",
        "perfiles": "PERFILES",
        "linea_base": "LINEA_BASE",
        "metas": "METAS",
        "mora": "MORA",
        "indices": "INDICES",
        "planes": "PLANES",
        "hogares": "HOGARES",
        "kpis": "KPIS",
        "p": "P",
        "semilla": 123,
    }
    assert estado["ruta_export"] == "RUTA"
    assert cfg.interim_dir.is_dir()


@pytest.mark.parametrize("hasta", run_all.ETAPAS)
def test_hasta_corta_en_la_etapa_pedida(monkeypatch, cfg, hasta):
    llamadas = _instalar_etapas_falsas(monkeypatch)
    run_all.ejecutar(hasta=hasta, config=cfg)
    assert tuple(llamadas) == ORDEN_LLAMADAS[: LLAMADAS_HASTA[hasta]]


@pytest.mark.parametrize("valor", ["facturas", "ETL"])
def test_hasta_invalido_se_rechaza(cfg, capsys, valor):
    with pytest.raises(SystemExit) as salida:
        run_all.main(["--hasta", valor])
    assert salida.value.code == 2
    assert "--hasta" in capsys.readouterr().err
    with pytest.raises(ValueError, match="Etapa desconocida"):
        run_all.ejecutar(hasta=valor, config=cfg)
    assert not cfg.interim_dir.exists()


def test_etapa_no_implementada_error_controlado(monkeypatch, cfg):
    monkeypatch.setattr(run_all, "_modulo_disponible", lambda modulo: modulo != "nilm")
    with pytest.raises(run_all.EtapaNoDisponible, match=r"'nilm'.*src/icemeta/nilm\.py"):
        run_all.ejecutar(hasta="perfiles", config=cfg)
    assert not cfg.interim_dir.exists()  # falla antes de tocar disco


def test_cli_etapa_no_implementada_sale_con_codigo_1(monkeypatch, cfg, caplog):
    monkeypatch.setattr(run_all, "_modulo_disponible", lambda modulo: False)
    monkeypatch.setattr(run_all, "cargar_config", lambda: cfg)
    assert run_all.main(["--hasta", "etl"]) == 1
    assert "La etapa 'etl' aún no está implementada" in caplog.text


def test_cli_error_de_dominio_sale_con_codigo_1(monkeypatch, cfg, caplog):
    """main() registra un ErrorPipeline y sale con 1; un ValueError ajeno no se oculta."""
    assert issubclass(etl.ErrorETL, ErrorPipeline) and issubclass(ciclos_mod.ErrorCiclos, ErrorPipeline)
    assert issubclass(ErrorPipeline, ValueError)
    modulo = types.ModuleType("icemeta.etl")
    modulo.TABLAS_INTERIM = ()
    monkeypatch.setitem(sys.modules, "icemeta.etl", modulo)
    monkeypatch.setattr(run_all, "cargar_config", lambda: cfg)

    def falla_con(error):
        def cargar(data_dir):
            raise error

        return cargar

    modulo.cargar = falla_con(etl.ErrorETL("La ETL no cumple docs/03 §7.1: 3 horas faltantes."))
    assert run_all.main(["--hasta", "etl"]) == 1
    assert "3 horas faltantes" in caplog.text

    modulo.cargar = falla_con(ValueError("fallo inesperado de una librería"))
    with pytest.raises(ValueError, match="inesperado"):
        run_all.main(["--hasta", "etl"])


def test_hasta_etl_no_necesita_parametros_de_t05(monkeypatch, cfg):
    _instalar_etapas_falsas(monkeypatch)
    monkeypatch.delattr(contract.parametros, "parametros_por_defecto", raising=False)
    assert run_all.ejecutar(hasta="etl", config=cfg) == {"datos": DATOS_FALSOS}


def test_sin_parametros_de_t05_falla_claro_antes_de_correr(monkeypatch, cfg):
    """Sin T0.5, `--hasta nilm` falla antes de correr y tocar disco; `--hasta ciclos` corre con p = None."""
    llamadas = _instalar_etapas_falsas(monkeypatch)
    monkeypatch.delattr(contract.parametros, "parametros_por_defecto", raising=False)
    with pytest.raises(run_all.EtapaNoDisponible, match=r"parametros_por_defecto.*--hasta ciclos"):
        run_all.ejecutar(hasta="nilm", config=cfg)
    assert llamadas == {}
    assert not cfg.interim_dir.exists()

    estado = run_all.ejecutar(hasta="ciclos", config=cfg)
    assert estado["p"] is None
    assert llamadas["ciclos.construir"] == (DATOS_FALSOS, None)
    assert llamadas["ciclos.conciliar"] == (CICLOS_FALSOS, DATOS_FALSOS, None)


def test_fija_la_semilla_global(monkeypatch, cfg):
    _instalar_etapas_falsas(monkeypatch)
    run_all.ejecutar(hasta="etl", config=cfg)
    assert random.random() == random.Random(123).random()
    assert np.random.random() == np.random.RandomState(123).random_sample()


def _entorno_subproceso() -> dict[str, str]:
    env = dict(os.environ)
    rutas = [str(RAIZ), str(RAIZ / "src"), env.get("PYTHONPATH", "")]
    env["PYTHONPATH"] = os.pathsep.join(r for r in rutas if r)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _python(*args: str, cwd) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        env=_entorno_subproceso(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )


def test_help_desde_otra_carpeta_sale_con_0(tmp_path):
    proc = _python("-m", "icemeta.run_all", "--help", cwd=tmp_path)
    assert proc.returncode == 0, proc.stderr
    assert "--hasta" in proc.stdout and "--parcial" in proc.stdout
    assert all(etapa in proc.stdout for etapa in run_all.ETAPAS)


def test_t11_no_importa_pandas_ni_sklearn(tmp_path):
    codigo = (
        "import sys, icemeta.config, icemeta.run_all; "
        "print([m for m in ('pandas', 'sklearn') if m in sys.modules])"
    )
    proc = _python("-c", codigo, cwd=tmp_path)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "[]"


def test_run_all_guarda_tablas_intermedias_del_etl(monkeypatch, cfg):
    guardadas = []

    class TablaFalsa:
        def __init__(self, nombre):
            self.nombre = nombre

        def to_parquet(self, ruta, index=True):
            guardadas.append((self.nombre, ruta, index))

    datos = types.SimpleNamespace(
        consumos=TablaFalsa("consumos"),
        facturas=TablaFalsa("facturas"),
        validacion={"etl": {"horas_n": 1}},
    )
    modulo = types.ModuleType("icemeta.etl")
    modulo.cargar = lambda data_dir: datos
    modulo.TABLAS_INTERIM = ("consumos", "facturas")
    monkeypatch.setitem(sys.modules, "icemeta.etl", modulo)

    run_all.ejecutar(hasta="etl", config=cfg)
    assert guardadas == [
        ("consumos", cfg.interim_dir / "consumos.parquet", False),
        ("facturas", cfg.interim_dir / "facturas.parquet", False),
    ]


# ---------------------------------------------------------------------------- etl.py

ACTIVA = ("Energía activa", 100.0, 800.0, 80000.0, "A1")
ALUMBRADO = ("Alumbrado público", 1.0, 5000.0, 5000.0, None)
REACTIVA = ("Energía reactiva en exceso", 10.0, 500.0, 5000.0, "R1")
PRIVADO = ("CONCEPTO_PRIVADO_XYZ", 7.0, 11.0, 123457.0, "Z9")  # no debe aparecer en errores
PAGO = {"date": "2025-10-20", "method": "pse", "payment_Value": 85000}


def _conceptos(*items, veces=3):
    """Literal de lista como en facturas.csv: la lista completa repetida `veces` veces."""
    return repr([dict(zip(etl.CLAVE_CONCEPTO, item)) for item in items] * veces)


def _horas(id_service, desde, hasta):
    return [
        [id_service, t.strftime("%Y-%m-%d %H:%M:%S"), 0.5, 0.0, 0.1, 0.0, 0.0, 0.0,
         1.0, 0.0, 0.0, 120.0, 0.0, 0.0]
        for t in pd.date_range(desde, hasta, freq="h")
    ]


def _tablas_sinteticas():
    """Datos inventados con el esquema de docs/01 §6.D (no son datos de EPM).

    H01: 2025-12-07 22:00 a 2025-12-09 01:00 (domingo parcial, lunes festivo
    completo, martes parcial). H02: el lunes 2025-12-08 completo. Facturas de H01:
    una Pagada, una Pendiente (en dias_mora) y una Cancelada con el mismo
    vencimiento que la Pendiente, que no debe cruzar con la mora.
    """
    return {
        "consumos.csv": _horas("H01", "2025-12-07 22:00", "2025-12-09 01:00")
        + _horas("H02", "2025-12-08 00:00", "2025-12-08 23:00"),
        "facturas.csv": [
            ["H01", "C01", "2025-10-13", "2025-10-21", "2025-10-20", "Pagada", 85000,
             _conceptos(ACTIVA, ALUMBRADO), repr([PAGO] * 3)],
            ["H01", "C01", "2025-11-12", "2025-11-20", "", "Pendiente", 85000,
             _conceptos(ACTIVA, REACTIVA), "[]"],
            ["H01", "C01", "2025-11-12", "2025-11-20", "", "Cancelada", 1, _conceptos(ACTIVA), ""],
        ],
        "dias_mora.csv": [["F0001", "2025-11-20", 30]],
        "fecha_pago.csv": [["F0001", "H01"], ["F0002", "H02"]],
    }


def _escribir(carpeta, tablas):
    for nombre, filas in tablas.items():
        with (carpeta / nombre).open("w", newline="", encoding="utf-8") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(list(etl.COLUMNAS[nombre]))
            escritor.writerows(filas)
    return carpeta


def test_etl_sintetico_cumple_7_1(tmp_path):
    datos = etl.cargar(_escribir(tmp_path, _tablas_sinteticas()))
    assert datos.validacion["etl"] == {
        "facturas_n": 3,
        "facturas_validas_n": 2,
        "ratio_dup_concepts": 3.0,
        "facturas_ratio_no_3_n": 0,
        "pct_facturas_suma_ok": 100.0,
        "ratio_dup_platform_payments": 3.0,
        "horas_n": 52,
        "huecos_internos_pct": 0.0,
        "duplicados_n": 0,
        "join_dias_mora_ok_n": 1,
    }
    assert all(isinstance(getattr(datos, t), pd.DataFrame) for t in etl.TABLAS_INTERIM)
    assert len(datos.conceptos) == 5  # 2 + 2 + 1 ítems reales
    assert datos.facturas["cargos_cop"].tolist() == [85000.0, 85000.0, 80000.0]
    assert datos.facturas["valida"].tolist() == [True, True, False]
    assert len(datos.pagos) == 1  # triplicados → deduplicados
    assert datos.facturas["dias_mora"].notna().tolist() == [False, True, False]
    assert datos.facturas.loc[1, "dias_mora"] == 30
    assert {"concepts", "platform_payments"}.isdisjoint(datos.facturas.columns)


def test_etl_columnas_derivadas_dias_completos_y_calidad(tmp_path):
    datos = etl.cargar(_escribir(tmp_path, _tablas_sinteticas()))
    h01 = datos.consumos[datos.consumos["id_service"] == "H01"]
    por_dia = h01.groupby("fecha").agg(
        laboral=("laboral", "first"), completo=("dia_completo", "first"), horas=("hora", "size")
    )
    assert por_dia["laboral"].tolist() == [False, False, True]  # domingo, festivo, martes
    assert por_dia["completo"].tolist() == [False, True, False]
    assert por_dia["horas"].tolist() == [2, 24, 2]
    assert set(h01["mes"]) == {"2025-12"}
    assert h01["hora"].between(0, 23).all()

    calidad = datos.calidad.set_index("id_service")
    assert calidad.loc["H01", "cobertura_18m_pct"] == 100.0
    assert calidad.loc["H02", "cobertura_18m_pct"] == pytest.approx(100 * 24 / 28)
    assert calidad["huecos_internos_pct"].tolist() == [0.0, 0.0]
    assert calidad["dias_completos_n"].tolist() == [1, 1]
    assert (calidad.loc["H01", "inicio_serie"], calidad.loc["H01", "fin_serie"]) == ("2025-12", "2025-12")
    assert datos.validacion["cobertura"] == {
        "pct_global": pytest.approx(100 * 52 / 56),
        "horas_min": 24,
        "horas_max": 28,
    }


def test_etl_platform_payments_sin_triplicar_se_dejan(tmp_path):
    tablas = _tablas_sinteticas()
    otro = {"date": "2025-10-21", "method": "pse", "payment_Value": 1000}
    tablas["facturas.csv"][0][8] = repr([PAGO, otro])
    datos = etl.cargar(_escribir(tmp_path, tablas))
    assert datos.validacion["etl"]["ratio_dup_platform_payments"] == 1.0
    assert len(datos.pagos) == 2


def test_etl_item_real_repetido_no_es_falso_error(tmp_path):
    """Un ítem real repetido (6 copias = 2 ítems × 3) deduplica a 2 filas con ratio 3,0 (§7.1, punto 3)."""
    tablas = _tablas_sinteticas()
    tablas["facturas.csv"][0][6] = 90000  # 80.000 de activa + 2 × 5.000 de alumbrado
    tablas["facturas.csv"][0][7] = _conceptos(ACTIVA, ALUMBRADO, ALUMBRADO)
    datos = etl.cargar(_escribir(tmp_path, tablas))
    m = datos.validacion["etl"]
    assert (m["ratio_dup_concepts"], m["facturas_ratio_no_3_n"]) == (3.0, 0)
    alumbrado = datos.conceptos[datos.conceptos["concept"] == ALUMBRADO[0]]
    assert alumbrado["id_factura"].tolist() == [0, 0]


def _conceptos_no_multiplo(t):
    t["facturas.csv"][0][7] = repr(
        [dict(zip(etl.CLAVE_CONCEPTO, PRIVADO))] * 2 + [dict(zip(etl.CLAVE_CONCEPTO, ACTIVA))] * 3
    )


def _lista_ilegible(t):
    t["facturas.csv"][0][7] = "[{'concept': CONCEPTO_PRIVADO_XYZ, 'total': 123457}]"


def _sumas_descuadradas(t):
    for fila in t["facturas.csv"][:2]:
        fila[6] = 1


def _mora_sin_cruce(t):
    t["dias_mora.csv"][0][1] = "2025-11-21"


def _hueco(t):
    del t["consumos.csv"][10]


def _hora_duplicada(t):
    t["consumos.csv"].append(list(t["consumos.csv"][10]))


def _estado_desconocido(t):
    t["facturas.csv"][0][5] = "pagada"


def _total_vacio(t):
    t["facturas.csv"][0][7] = repr([dict(zip(etl.CLAVE_CONCEPTO, PRIVADO), total=None)] * 3)


def _pago_sin_valor(t):
    t["facturas.csv"][0][8] = repr([{"date": "2025-10-20", "method": "pse", "payment_value": 123457}] * 3)


def _concepto_desconocido(t):
    t["facturas.csv"][0][7] = _conceptos(ACTIVA, PRIVADO)


def _hogar_sin_serie(t):
    t["consumos.csv"] = [fila for fila in t["consumos.csv"] if fila[0] != "H01"]


@pytest.mark.parametrize(
    "alterar, patron",
    [
        (_conceptos_no_multiplo, "múltiplo de 3"),
        (_lista_ilegible, "ast.literal_eval"),
        (_sumas_descuadradas, r"pct_facturas_suma_ok = 0\.0"),
        (_mora_sin_cruce, "join_dias_mora_ok_n = 0/1"),
        (_hueco, "horas faltantes"),
        (_hora_duplicada, "horas duplicadas"),
        (_estado_desconocido, "1 facturas con state fuera de Pagada/Pendiente/Cancelada"),
        (_total_vacio, r"concepts\.total: 1 valores vacíos o no numéricos"),
        (_pago_sin_valor, r"platform_payments\.payment_Value: 1 valores vacíos o no numéricos"),
        (_concepto_desconocido, "1 ítems de concepts con un concepto fuera de docs/01"),
        (_hogar_sin_serie, "1 hogares con facturas válidas sin serie horaria"),
    ],
)
def test_etl_exigencias_fallan_solo_con_agregados(tmp_path, alterar, patron):
    tablas = _tablas_sinteticas()
    alterar(tablas)
    with pytest.raises(etl.ErrorETL, match=patron) as error:
        etl.cargar(_escribir(tmp_path, tablas))
    mensaje = str(error.value)
    assert "CONCEPTO_PRIVADO_XYZ" not in mensaje and "123457" not in mensaje


def test_etl_archivo_faltante(tmp_path):
    carpeta = _escribir(tmp_path, _tablas_sinteticas())
    (carpeta / "fecha_pago.csv").unlink()
    with pytest.raises(etl.ErrorETL, match="Falta fecha_pago.csv"):
        etl.cargar(carpeta)


@pytest.fixture(scope="module")
def datos_reales():
    data_dir = cargar_config().data_dir
    if not all((data_dir / nombre).is_file() for nombre in etl.COLUMNAS):
        pytest.skip("Sin los CSV de EPM en ICE_DATA_DIR (solo están en el equipo de Ignacio).")
    return etl.cargar(data_dir)


def test_etl_datos_reales_cumple_t12(datos_reales):
    """Checklist de T1.2 sobre los datos reales; solo compara agregados.

    Los tamaños de tabla se cuentan fuera del assert: si la prueba falla, pytest
    muestra el número y no la tabla (regla de datos EPM).
    """
    m = datos_reales.validacion["etl"]
    assert m["facturas_n"] == 345
    assert m["facturas_validas_n"] == 318
    assert m["ratio_dup_concepts"] == 3.0
    assert m["facturas_ratio_no_3_n"] == 0
    assert m["pct_facturas_suma_ok"] >= 70.0
    assert m["horas_n"] == 249_450
    assert m["huecos_internos_pct"] == 0.0
    assert m["duplicados_n"] == 0
    assert m["join_dias_mora_ok_n"] == 32
    hogares_n = len(datos_reales.calidad)
    assert hogares_n == 22


# ------------------------------------------------------------------------- ciclos.py

INICIO = pd.Timestamp("2025-01-01")


def _serie_diaria(semilla, dias=160, inicio=INICIO):
    """kWh por día inventados (no son datos de EPM)."""
    valores = np.random.default_rng(semilla).uniform(5.0, 15.0, dias)
    return pd.Series(valores, index=pd.date_range(inicio, periods=dias, freq="D"))


def _horario(id_service, diaria):
    """Consumo horario con las columnas que deja la ETL: cada día repartido en 24 horas."""
    horas = pd.date_range(diaria.index[0], periods=24 * len(diaria), freq="h")
    consumos = pd.DataFrame(
        {"id_service": id_service, "date": horas, "cons": np.repeat(diaria.to_numpy() / 24.0, 24)}
    )
    consumos["fecha"] = consumos["date"].dt.normalize()
    consumos["dia_completo"] = True
    return consumos


def _kwh_ventana(diaria, previa, fecha, L):
    """Σ kWh de los días en (previa − L, fecha − L]."""
    desde = pd.Timestamp(previa) - pd.Timedelta(days=L - 1)
    hasta = pd.Timestamp(fecha) - pd.Timedelta(days=L)
    return float(diaria.loc[desde:hasta].sum())


class _Facturacion:
    """Facturas y conceptos sintéticos con las columnas que deja la ETL."""

    def __init__(self):
        self.facturas, self.conceptos = [], []

    def factura(self, id_service, fecha, kwh=None, valida=True):
        id_factura = len(self.facturas)
        self.facturas.append(
            {"id_factura": id_factura, "id_service": id_service, "date": pd.Timestamp(fecha), "valida": valida}
        )
        if kwh is not None:
            self.item(id_factura, id_service, "Energía activa", kwh, 800.0, kwh * 800.0)
        return id_factura

    def item(self, id_factura, id_service, concepto, quantity, unit_value, total):
        self.conceptos.append(
            {"id_factura": id_factura, "id_service": id_service, "concept": concepto,
             "quantity": quantity, "unit_value": unit_value, "total": total}
        )

    def datos(self, *consumos):
        return etl.Datos(
            consumos=pd.concat(consumos, ignore_index=True),
            facturas=pd.DataFrame(self.facturas),
            conceptos=pd.DataFrame(self.conceptos),
            pagos=pd.DataFrame(),
            calidad=pd.DataFrame(),
            validacion={},
        )


def _escenario_ciclos():
    """H01: serie completa y facturas cada 30 días que cuadran con la AMI en L = 3.

    H02: serie desde el 2025-02-24; su primer ciclo nunca está cubierto y el segundo
    solo con L ≤ 6, así que queda fuera del conjunto común aunque se cubra en L*.
    """
    h01 = _serie_diaria(1)
    h02 = _serie_diaria(2, dias=106, inicio=pd.Timestamp("2025-02-24"))
    f = _Facturacion()
    fechas = ["2025-02-15", "2025-03-17", "2025-04-16", "2025-05-16"]  # ids 0–3
    f.factura("H01", fechas[0], kwh=300.0)
    for previa, fecha in zip(fechas, fechas[1:]):
        f.factura("H01", fecha, kwh=_kwh_ventana(h01, previa, fecha, 3))
    f.factura("H01", "2025-04-01", kwh=999.0, valida=False)  # id 4, Cancelada: no forma ciclo
    for concepto, total in [
        ("Ajuste energía activa", 40000.0),  # no suma kWh facturados
        ("Subsidios", -10000.0),
        ("Intereses mora", 1500.0),
        ("Contribución", 2000.0),
        ("Energía reactiva en exceso", 300.0),
        ("Energía reactiva en exceso", 200.0),
    ]:
        f.item(1, "H01", concepto, 50.0, total / 50.0, total)

    fechas = ["2025-02-10", "2025-03-01", "2025-03-31", "2025-04-30"]  # ids 5–8
    f.factura("H02", fechas[0], kwh=300.0)
    f.factura("H02", fechas[1], kwh=300.0)
    for previa, fecha in zip(fechas[1:], fechas[2:]):
        f.factura("H02", fecha, kwh=_kwh_ventana(h02, previa, fecha, 3))
    return f.datos(_horario("H01", h01), _horario("H02", h02)), h01


def test_ciclos_elige_L_y_concilia_sobre_el_conjunto_comun():
    datos, _ = _escenario_ciclos()
    resultado = ciclos_mod.construir(datos, None)
    t = resultado.tabla
    assert resultado.desfase_L_dias == 3
    assert t["id_factura"].tolist() == [1, 2, 3, 6, 7, 8]
    assert t["dias_ciclo"].tolist() == [30, 30, 30, 19, 30, 30]
    assert t["en_conjunto_comun"].tolist() == [True, True, True, False, False, True]
    assert t["fuera_de_cobertura"].tolist() == [False, False, False, True, False, False]
    assert t["error_pct"].isna().tolist() == [False, False, False, True, False, False]
    assert t["error_pct"].abs().max() < 1e-9
    assert (t.loc[0, "inicio_ventana"], t.loc[0, "fin_ventana"]) == (
        pd.Timestamp("2025-02-12"),
        pd.Timestamp("2025-03-14"),
    )
    assert asdict(ciclos_mod.conciliar(resultado, datos, None)) == {
        "desfase_L_dias": 3,
        "ciclos_n": 4,
        "error_mediano_pct": pytest.approx(0.0, abs=1e-9),
        "pct_ciclos_bajo_5": 100.0,
        "ciclos_fuera_n": 0,
    }


def test_ciclos_campos_por_ciclo():
    datos, h01 = _escenario_ciclos()
    fila = ciclos_mod.construir(datos, None).tabla.iloc[0]
    kwh = _kwh_ventana(h01, "2025-02-15", "2025-03-17", 3)
    assert fila["kwh_fact"] == pytest.approx(kwh)  # sin los 50 kWh del ajuste
    assert fila["tarifa_cop_kwh"] == pytest.approx(800.0)
    assert fila["subsidio_cop"] == -10000.0
    assert fila["reactiva_exceso_cop"] == 500.0
    assert fila["intereses_mora_cop"] == 1500.0
    assert fila["contribucion_cop"] == 2000.0
    assert fila["prop_subsidio"] == pytest.approx(10000.0 / (kwh * 800.0))


def test_ciclos_empate_elige_el_menor_L_y_sin_energia_activa_no_concilia():
    diaria = pd.Series(12.0, index=pd.date_range(INICIO, periods=160, freq="D"))  # 0,5 kWh/h exactos
    f = _Facturacion()
    for fecha in ["2025-02-15", "2025-03-17", "2025-04-16"]:
        f.factura("H01", fecha, kwh=360.0)
    f.factura("H01", "2025-05-16")  # sin Energía activa: kwh_fact = 0
    resultado = ciclos_mod.construir(f.datos(_horario("H01", diaria)), None)
    assert resultado.desfase_L_dias == 0
    assert resultado.tabla["kwh_fact"].tolist() == [360.0, 360.0, 0.0]
    assert resultado.tabla["en_conjunto_comun"].tolist() == [True, True, False]
    assert ciclos_mod.conciliar(resultado, None, None).ciclos_n == 2


def test_ciclos_sin_ciclos_conciliables_falla_con_mensaje_claro():
    diaria = pd.Series(12.0, index=pd.date_range(INICIO, periods=10, freq="D"))
    f = _Facturacion()
    f.factura("H01", "2025-03-01", kwh=360.0)
    f.factura("H01", "2025-03-31", kwh=360.0)
    patron = r"Ningún ciclo.*ciclos: 1; con kwh_fact > 0: 1; con serie AMI completa en algún L: 0"
    with pytest.raises(ciclos_mod.ErrorCiclos, match=patron):
        ciclos_mod.construir(f.datos(_horario("H01", diaria)), None)


def test_ciclos_L_se_elige_sobre_el_conjunto_comun():
    """§7.2: cuatro ciclos difíciles (error −67 %) que solo se concilian con L ≤ 6 no
    arrastran la elección de L. Con un conjunto distinto por L se elegiría un L > 6."""
    h01 = _serie_diaria(1)
    f = _Facturacion()
    fechas = ["2025-02-15", "2025-03-17", "2025-04-16", "2025-05-16"]
    f.factura("H01", fechas[0], kwh=300.0)
    for previa, fecha in zip(fechas, fechas[1:]):
        f.factura("H01", fecha, kwh=_kwh_ventana(h01, previa, fecha, 3))
    consumos = [_horario("H01", h01)]
    for semilla, hogar in enumerate(["H02", "H03", "H04", "H05"], start=2):
        diaria = _serie_diaria(semilla, inicio=pd.Timestamp("2025-03-01"))
        f.factura(hogar, "2025-03-06", kwh=300.0)  # ventana (03-06 − L, 04-05 − L]: cubierta si L ≤ 6
        f.factura(hogar, "2025-04-05", kwh=3 * _kwh_ventana(diaria, "2025-03-06", "2025-04-05", 3))
        consumos.append(_horario(hogar, diaria))
    resultado = ciclos_mod.construir(f.datos(*consumos), None)
    assert resultado.desfase_L_dias == 3
    assert resultado.tabla["en_conjunto_comun"].tolist() == [True] * 3 + [False] * 4


def test_ciclos_dia_incompleto_en_la_ventana_queda_fuera_de_cobertura():
    """Un día sin sus 24 horas dentro de la ventana deja el ciclo sin conciliar (§7.1.11, §7.2)."""
    diaria = pd.Series(12.0, index=pd.date_range(INICIO, periods=160, freq="D"))
    dia = pd.Timestamp("2025-03-19")  # dentro de la ventana del 2.º ciclo con todo L ∈ {0…25}
    consumos = _horario("H01", diaria)
    consumos = consumos[consumos["date"] != dia + pd.Timedelta(hours=5)]  # le falta una hora
    consumos.loc[consumos["fecha"] == dia, "dia_completo"] = False
    f = _Facturacion()
    for fecha in ["2025-02-15", "2025-03-17", "2025-04-16", "2025-05-16"]:
        f.factura("H01", fecha, kwh=360.0)
    tabla = ciclos_mod.construir(f.datos(consumos), None).tabla
    assert tabla["fuera_de_cobertura"].tolist() == [False, True, False]
    assert tabla["en_conjunto_comun"].tolist() == [True, False, True]


def test_conceptos_de_ciclos_estan_en_el_vocabulario_del_etl():
    """Los nombres que busca ciclos existen en el vocabulario de concepts que exige la ETL."""
    assert {ciclos_mod.ENERGIA_ACTIVA, *ciclos_mod.CONCEPTOS_COP.values()} <= etl.CONCEPTOS_CONOCIDOS


def test_repr_de_datos_y_ciclos_no_muestra_filas():
    """Un assert de pytest o una celda del notebook que muestre Datos o Ciclos solo ve formas."""
    datos, _ = _escenario_ciclos()
    ciclos = ciclos_mod.construir(datos, None)
    assert "consumos=(6384, 5)" in repr(datos)
    assert repr(ciclos) == f"Ciclos(desfase_L_dias=3, tabla=(6, {len(ciclos_mod.COLUMNAS)}))"
    for texto in (repr(datos), repr(ciclos)):
        assert "H01" not in texto and "2025" not in texto


def test_reporte_ciclos_tiene_los_campos_de_validacion():
    assert [c.name for c in fields(ciclos_mod.ReporteCiclos)] == [
        "desfase_L_dias",
        "ciclos_n",
        "error_mediano_pct",
        "pct_ciclos_bajo_5",
        "ciclos_fuera_n",
    ]


def test_run_all_guarda_ciclos_y_reporta_la_conciliacion(monkeypatch, cfg, caplog):
    _instalar_etapas_falsas(monkeypatch)
    tabla = _TablaFalsa()
    modulo = sys.modules["icemeta.ciclos"]
    modulo.construir = lambda datos, p: types.SimpleNamespace(tabla=tabla)
    modulo.conciliar = lambda ciclos, datos, p: _ReporteFalso()
    caplog.set_level(logging.INFO, logger="icemeta.run_all")
    run_all.ejecutar(hasta="ciclos", config=cfg)
    assert tabla.guardada == [(cfg.interim_dir / "ciclos.parquet", False)]
    assert "Conciliación: desfase_L_dias=2, error_mediano_pct=3.1416" in caplog.text


@pytest.mark.parametrize(
    "construir, conciliar, error",
    [
        (lambda datos, p: types.SimpleNamespace(), lambda c, d, p: _ReporteFalso(), AttributeError),
        (lambda datos, p: CICLOS_FALSOS, lambda c, d, p: {"desfase_L_dias": 2}, TypeError),
    ],
)
def test_run_all_falla_si_ciclos_no_entrega_tabla_o_reporte(monkeypatch, cfg, construir, conciliar, error):
    """Sin tabla o sin ReporteCiclos, run_all falla en vez de omitir el parquet o el log."""
    _instalar_etapas_falsas(monkeypatch)
    modulo = sys.modules["icemeta.ciclos"]
    modulo.construir, modulo.conciliar = construir, conciliar
    with pytest.raises(error):
        run_all.ejecutar(hasta="ciclos", config=cfg)


def test_run_all_hasta_ciclos_con_etapas_reales(monkeypatch, cfg, caplog):
    """T1.1 + T1.2 + T1.3 de punta a punta con run_all, etl y ciclos reales y datos inventados."""
    tablas = _tablas_sinteticas()
    tablas["consumos.csv"] = _horas("H01", "2025-09-01 00:00", "2025-12-31 23:00")  # cubre el ciclo con todo L
    cfg.data_dir.mkdir()
    _escribir(cfg.data_dir, tablas)
    monkeypatch.delattr(contract.parametros, "parametros_por_defecto", raising=False)  # corre sin T0.5
    caplog.set_level(logging.INFO, logger="icemeta.run_all")

    estado = run_all.ejecutar(hasta="ciclos", config=cfg)

    assert sorted(ruta.name for ruta in cfg.interim_dir.iterdir()) == [
        "ciclos.parquet", "conceptos.parquet", "consumos.parquet", "facturas.parquet", "pagos.parquet",
    ]
    assert estado["p"] is None
    assert estado["reporte_ciclos"].ciclos_n == 1
    assert "ETL: facturas_n=3," in caplog.text
    assert "Conciliación: desfase_L_dias=" in caplog.text


def test_ciclos_datos_reales(datos_reales):
    """Conciliación con los datos reales: fija los agregados verificados (solo agregados).

    El tamaño de la tabla se cuenta fuera del assert: si falla, pytest no imprime filas.
    """
    resultado = ciclos_mod.construir(datos_reales, None)
    reporte = ciclos_mod.conciliar(resultado, datos_reales, None)
    ciclos_n = len(resultado.tabla)
    assert ciclos_n == 296  # 318 facturas válidas − la primera de cada hogar
    assert (reporte.desfase_L_dias, reporte.ciclos_n, reporte.ciclos_fuera_n) == (13, 295, 212)
    assert reporte.error_mediano_pct == pytest.approx(8.0665, abs=1e-3)
