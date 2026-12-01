"""Pruebas del pipeline. T1.1: configuración y orquestador (docs/03 §4.2 y §7.0).

No leen data/ ni artifacts/interim/: las etapas se simulan con módulos falsos y
todas las rutas de escritura apuntan a carpetas temporales.
"""

import os
import random
import subprocess
import sys
import types
from dataclasses import FrozenInstanceError

import pytest

import contract.parametros
from contract.parametros import repo_root
from icemeta import config as config_mod
from icemeta import run_all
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
        "etl": {"cargar": falsa("etl.cargar", "DATOS")},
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
