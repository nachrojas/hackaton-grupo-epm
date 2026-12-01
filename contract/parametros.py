from pathlib import Path


def repo_root() -> Path:
    """Devuelve la raíz del repositorio (carpeta que contiene pyproject.toml)."""
    return Path(__file__).resolve().parents[1]
