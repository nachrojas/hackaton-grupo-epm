"""Configuración del pipeline ICE Meta (docs/03 §4.2).

Lee el `.env` de la raíz del repositorio (opcional) y las variables `ICE_*`.
Las rutas relativas se resuelven desde `repo_root()`, nunca desde el
directorio activo, así el pipeline funciona desde cualquier carpeta.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from contract.parametros import repo_root

MODOS_DATOS = ("auto", "mock", "real")


class ErrorPipeline(ValueError):
    """Error de dominio del pipeline (datos o etapas). El mensaje solo lleva agregados."""

# Valores por defecto: los mismos de `.env.example`.
_DEFECTOS = {
    "ICE_DATA_MODE": "auto",
    "ICE_ARTIFACTS_DIR": "artifacts",
    "ICE_DATA_DIR": "data",
    "ICE_SEED": "42",
    "ICE_DEMO_HOGAR": "",
}


@dataclass(frozen=True)
class Config:
    data_dir: Path
    artifacts_dir: Path
    interim_dir: Path
    real_dir: Path
    mock_dir: Path
    seed: int
    data_mode: str
    demo_hogar: str | None


def _cargar_dotenv() -> None:
    """Carga `repo_root()/.env` si existe; las variables ya definidas mandan."""
    try:
        from dotenv import load_dotenv
    except ImportError:  # python-dotenv es opcional: sin él, entorno y valores por defecto
        return
    load_dotenv(repo_root() / ".env", override=False)


def _leer(clave: str) -> str:
    """Valor de la variable; si está vacía o no existe, el valor por defecto."""
    return os.environ.get(clave, "").strip() or _DEFECTOS[clave]


def _ruta(valor: str) -> Path:
    ruta = Path(valor)
    return ruta if ruta.is_absolute() else repo_root() / ruta


def cargar_config() -> Config:
    """Construye la configuración desde `.env`, el entorno y los valores por defecto."""
    _cargar_dotenv()

    semilla = _leer("ICE_SEED")
    try:
        seed = int(semilla)
    except ValueError:
        raise ValueError(f"ICE_SEED debe ser un entero; se recibió {semilla!r}.") from None

    data_mode = _leer("ICE_DATA_MODE")
    if data_mode not in MODOS_DATOS:
        raise ValueError(
            f"ICE_DATA_MODE debe ser uno de: {', '.join(MODOS_DATOS)}; se recibió {data_mode!r}."
        )

    artifacts_dir = _ruta(_leer("ICE_ARTIFACTS_DIR"))
    return Config(
        data_dir=_ruta(_leer("ICE_DATA_DIR")),
        artifacts_dir=artifacts_dir,
        interim_dir=artifacts_dir / "interim",
        real_dir=artifacts_dir / "real",
        mock_dir=artifacts_dir / "mock",
        seed=seed,
        data_mode=data_mode,
        demo_hogar=_leer("ICE_DEMO_HOGAR") or None,
    )
