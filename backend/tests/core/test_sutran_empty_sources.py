"""Vacíos de SUTRAN (PR-17, revisión posterior).

- La fuente puede responder ``[]`` de forma legítima (no hay comisarías): no es error y no avisa.
- La fuente puede responder solo BOM (``\\ufeff\\ufeff``), que no es JSON: se devuelve el vacío,
  pero ahora se registra un aviso para que no pase desapercibido.
"""
import logging
from unittest.mock import MagicMock, patch

import pytest

from app.core import source_cache as sc
from app.services import sutran_service as ss


@pytest.fixture(autouse=True)
def _isolate_source_cache():
    """Las funciones de SUTRAN están en caché (PR-30): sin aislarla, un resultado de una corrida
    anterior (en Redis) evita la llamada y el aviso. Se simula Redis caído, como en test_source_cache."""
    from unittest.mock import MagicMock as _M
    sc._clear()
    broken = _M()
    broken.get.side_effect = Exception("redis down")
    broken.setex.side_effect = Exception("redis down")
    with patch("app.core.source_cache._get_client", return_value=broken):
        yield
    sc._clear()


def _resp(content: bytes):
    r = MagicMock()
    r.content = content
    return r


def test_comisarias_lista_vacia_es_vacio_valido_sin_aviso(caplog):
    with patch("app.services.sutran_service.requests.get", return_value=_resp(b"\xef\xbb\xbf[]")):
        with caplog.at_level(logging.WARNING, logger="app.services.sutran_service"):
            assert ss.fetch_comisarias() == []
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


def test_rutas_solo_bom_devuelve_vacio_y_avisa(caplog):
    with patch("app.services.sutran_service.requests.get",
               return_value=_resp(b"\xef\xbb\xbf\xef\xbb\xbf")):
        with caplog.at_level(logging.WARNING, logger="app.services.sutran_service"):
            result = ss.fetch_rutas_alternas()
    assert result == {"type": "FeatureCollection", "features": []}
    assert any("rutas alternas no interpretables" in r.getMessage() for r in caplog.records)


def test_desprcar_error_de_red_devuelve_vacio_y_avisa(caplog):
    with patch("app.services.sutran_service.requests.get", side_effect=ConnectionError("sin ruta")):
        with caplog.at_level(logging.WARNING, logger="app.services.sutran_service"):
            assert ss.fetch_desprcar() == []
    assert any("desprcar no interpretable" in r.getMessage() for r in caplog.records)
