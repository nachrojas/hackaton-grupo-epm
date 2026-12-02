"""Pruebas del pipeline: configuración y orquestador (T1.1, docs/03 §4.2 y §7.0) y ETL (T1.2, §7.1).

Todas las escrituras van a carpetas temporales. Las pruebas del orquestador
simulan las etapas con módulos falsos y las de la ETL usan datos sintéticos
inventados. Solo `test_etl_datos_reales_cumple_t12` lee data/ y únicamente
compara agregados; se omite si los CSV no están (solo existen en el equipo de Ignacio).
"""

import csv
import os
import random
import subprocess
import sys
import types
from dataclasses import FrozenInstanceError

import pandas as pd
import pytest

import contract.parametros
from contract.parametros import repo_root
from icemeta import config as config_mod
from icemeta import etl, run_all
from icemeta.config import Config, cargar_config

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


def _instalar_etapas_falsas(monkeypatch) -> dict[str, tuple]:
    """Registra módulos `icemeta.<etapa>` falsos que anotan sus argumentos en orden."""
    llamadas: dict[str, tuple] = {}

    def falsa(clave, retorno):
        def funcion(*args):
            llamadas[clave] = args
            return retorno

        return funcion

    modulos = {
        "etl": {"cargar": falsa("etl.cargar", "DATOS"), "TABLAS_INTERIM": ()},
        "ciclos": {
            "construir": falsa("ciclos.construir", "CICLOS"),
            "conciliar": falsa("ciclos.conciliar", "REPORTE"),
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

    assert tuple(llamadas) == ORDEN_LLAMADAS
    assert llamadas["etl.cargar"] == (cfg.data_dir,)
    assert llamadas["ciclos.construir"] == ("DATOS", "P")
    assert llamadas["ciclos.conciliar"] == ("CICLOS", "DATOS", "P")
    assert llamadas["nilm.descomponer"] == ("DATOS", "P")
    assert llamadas["perfiles.segmentar"] == ("DATOS", "CAPAS", "P")
    assert llamadas["linea_base.calcular"] == ("DATOS", "CAPAS", "P")
    assert llamadas["meta_creg.calcular"] == ("DATOS", "CICLOS", "P")
    assert llamadas["mora.modelar"] == ("DATOS", "P")
    assert llamadas["ice.calcular"] == ("CAPAS", "PERFILES", "METAS", "MORA", "P")
    assert llamadas["recomendador.recomendar"] == (
        "DATOS", "CAPAS", "PERFILES", "LINEA_BASE", "METAS", "MORA", "INDICES", "P",
    )
    assert llamadas["export.construir_hogares"] == (
        "DATOS", "CAPAS", "PERFILES", "LINEA_BASE", "METAS", "MORA", "INDICES", "PLANES", "P",
    )
    assert llamadas["kpis.calcular"] == ("HOGARES", "P")

    resultados, out_dir, modo_recibido = llamadas["export.exportar"]
    assert out_dir == cfg.real_dir
    assert modo_recibido == modo
    assert resultados == {
        "datos": "DATOS",
        "ciclos": "CICLOS",
        "reporte_ciclos": "REPORTE",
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


def test_hasta_etl_no_necesita_parametros_de_t05(monkeypatch, cfg):
    _instalar_etapas_falsas(monkeypatch)
    monkeypatch.delattr(contract.parametros, "parametros_por_defecto", raising=False)
    assert run_all.ejecutar(hasta="etl", config=cfg) == {"datos": "DATOS"}


def test_sin_parametros_de_t05_falla_claro_antes_de_correr(monkeypatch, cfg):
    llamadas = _instalar_etapas_falsas(monkeypatch)
    monkeypatch.delattr(contract.parametros, "parametros_por_defecto", raising=False)
    with pytest.raises(run_all.EtapaNoDisponible, match="parametros_por_defecto"):
        run_all.ejecutar(hasta="ciclos", config=cfg)
    assert llamadas == {}


def test_fija_la_semilla_global(monkeypatch, cfg):
    np = pytest.importorskip("numpy")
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


