"""Resiliencia de Datacrim frente a la caída del ArcGIS del INEI (PR-16).

Antes: cada consulta esperaba 30 s por capa, en serie, sin caché; la pantalla de inicio no cargaba.
Ahora: timeout corto, cortacircuitos tras el primer fallo de conexión, y caché con último dato bueno.
Los tests no tocan la red: se simula ``requests.get``.
"""
from unittest.mock import MagicMock, patch

import pytest
import requests

from app.core import source_cache as sc
from app.services import datacrim_service as dc


@pytest.fixture(autouse=True)
def _isolate():
    sc._clear()
    dc._arcgis_down_until = 0.0
    broken = MagicMock()
    broken.get.side_effect = Exception("redis down")
    broken.setex.side_effect = Exception("redis down")
    with patch("app.core.source_cache._get_client", return_value=broken):
        yield
    sc._clear()
    dc._arcgis_down_until = 0.0


def test_timeout_is_short_connect_and_read():
    assert dc.TIMEOUT == (5, 10)


def test_breaker_skips_remaining_layers_after_connection_error():
    """Con ArcGIS caído solo se intenta una capa; las demás se devuelven en 0 sin esperar."""
    with patch("app.services.datacrim_service.requests.get",
               side_effect=requests.ConnectionError("no route")) as get:
        result = dc.get_available_years()
    assert result == []
    assert get.call_count == 1, "el cortacircuitos debe evitar las siguientes peticiones"


def test_breaker_expires_and_retries(monkeypatch):
    clock = {"t": 1000.0}
    monkeypatch.setattr(dc.time, "monotonic", lambda: clock["t"])
    with patch("app.services.datacrim_service.requests.get",
               side_effect=requests.Timeout("slow")) as get:
        dc._fetch_layer_count(1)
        dc._fetch_layer_count(1)  # dentro de la ventana: no consulta
        assert get.call_count == 1
        clock["t"] += dc.ARCGIS_BREAKER_SECONDS + 1
        dc._fetch_layer_count(1)  # ventana vencida: vuelve a intentar
        assert get.call_count == 2


def test_non_connection_error_does_not_open_breaker():
    """Un JSON inválido no es caída de la fuente: el cortacircuitos no se activa."""
    bad = MagicMock()
    bad.json.side_effect = ValueError("no json")
    with patch("app.services.datacrim_service.requests.get", return_value=bad):
        assert dc._fetch_layer_count(1) == 0
    assert not dc._arcgis_is_down()


def test_requests_use_short_timeout():
    ok = MagicMock()
    ok.json.return_value = {"count": 7}
    with patch("app.services.datacrim_service.requests.get", return_value=ok) as get:
        assert dc._fetch_layer_count(1) == 7
    assert get.call_args.kwargs["timeout"] == (5, 10)


def test_public_fetch_is_cached():
    """La segunda llamada con los mismos argumentos no vuelve a consultar ArcGIS."""
    with patch("app.services.datacrim_service._fetch_layer_count", return_value=3) as count:
        first = dc.fetch_year_totals(2023)
        calls_after_first = count.call_count
        second = dc.fetch_year_totals(2023)
    assert first == second
    assert calls_after_first > 0
    assert count.call_count == calls_after_first


def test_stale_value_served_when_source_fails_after_ttl():
    """Tras vencer el TTL fresco, si la fuente falla se sirve el último dato bueno (stale-on-error)."""
    import time

    key = ["datacrim-test"]
    good = {"robo": 10}
    value, fresh = sc.get_or_fetch("datacrim", key, 1, lambda: good, stale_factor=5)
    assert value == good and fresh

    time.sleep(1.1)  # vence el fresco (TTL 1 s); el stale vive 5 s

    def failing():
        raise requests.ConnectionError("arcgis caído")

    value, fresh = sc.get_or_fetch("datacrim", key, 1, failing, stale_factor=5)
    assert value == good
    assert fresh is False


def test_crime_data_raises_when_source_down_not_empty():
    """Fuente caída ≠ sin incidencias: el servicio debe fallar explícitamente (→ 503)."""
    with patch("app.services.datacrim_service.requests.get",
               side_effect=requests.ConnectionError("no route")):
        with pytest.raises(sc.SourceUnavailable):
            dc.fetch_crime_data(2023, "robo_agravado")


def test_crime_data_genuine_zero_is_not_an_error():
    """Un año sin registros (conteo 0 con la fuente arriba) sigue devolviendo vacío, sin error."""
    ok = MagicMock()
    ok.json.return_value = {"count": 0}
    with patch("app.services.datacrim_service.requests.get", return_value=ok):
        data = dc.fetch_crime_data(2023, "robo_agravado")
    assert data["total"] == 0
    assert data["points"] == []
