"""Pruebas de contract/validate.py con los mocks (docs/03 §6.9, T0.8)."""
import json
import sys

import pytest

from contract import mock, validate


def _fallan(fallas: dict[str, list[str]]) -> set[str]:
    return {regla for regla, mensajes in fallas.items() if mensajes}


@pytest.fixture
def carpeta_mock(tmp_path, monkeypatch):
    """Genera el mock con el comando de la guía: python -m contract.mock --seed 42 --out <tmp>."""
    monkeypatch.setattr(sys, "argv", ["contract.mock", "--seed", "42", "--out", str(tmp_path)])
    mock.main()
    return tmp_path


def _alterar_hogares(carpeta, cambio):
    ruta = carpeta / "hogares.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    cambio(datos["hogares"])
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def test_mock_pasa_a_y_b(carpeta_mock):
    fallas = validate.validar(carpeta_mock)
    assert set(fallas) == {"A"} | {f"B.{i}" for i in range(1, 11)}
    assert _fallan(fallas) == set(), fallas


def test_mock_no_se_publica(carpeta_mock):
    """Un mock nunca pasa la publicación: C.4 exige modo real o parcial."""
    assert "C.4" in _fallan(validate.validar(carpeta_mock, publicacion=True))


def test_mock_alterado_falla_b2_b4_y_c2(carpeta_mock):
    def alterar(hogares):
        hogares[0]["ice"]["total"] += 1.0                                   # B.2: ICE ≠ reglas.ice_total
        hogares[1]["usos"]["perfil_24h_kwh"]["permanente"][0] += 0.5       # B.4: capas ≠ total
        hogares[2]["fecha_pagos"] = ["2026-01", "2026-02", "2026-03", "2026-04"]  # C.2: eje de fechas

    _alterar_hogares(carpeta_mock, alterar)
    fallan = _fallan(validate.validar(carpeta_mock, publicacion=True))
    assert {"B.2", "B.4", "C.2"} <= fallan
    assert "A" not in fallan  # la forma sigue siendo válida: lo detectan B y C


def test_falta_un_archivo_falla_a(carpeta_mock):
    (carpeta_mock / "kpis_nino.json").unlink()
    fallas = validate.validar(carpeta_mock)
    assert _fallan(fallas) == {"A"}


def test_cli_codigo_de_salida(carpeta_mock):
    assert validate.main(["validar", str(carpeta_mock)]) == 0
    assert validate.main(["validar", str(carpeta_mock), "--publicacion"]) == 1
