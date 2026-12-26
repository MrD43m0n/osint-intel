"""Datacrim: con ArcGIS caído se sirve el último dato bueno durante 24 h, no solo 25 min."""
import pytest

from app.core import source_cache
from app.core.source_cache import TTL_SLOW, get_or_fetch
from app.services.datacrim_service import DATACRIM_STALE_FACTOR


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    source_cache._clear()
    monkeypatch.setattr(source_cache, "_now", fake)
    # Solo memoria: Redis guarda con TTL real y no sigue el reloj simulado. En CI, con Redis activo,
    # las lecturas de la prueba veian datos de ejecuciones anteriores.
    monkeypatch.setattr(source_cache, "_redis", lambda: None)
    yield fake
    source_cache._clear()


def _down():
    raise ConnectionError("ArcGIS caído")


def test_datacrim_stale_window_is_24_hours():
    assert DATACRIM_STALE_FACTOR * TTL_SLOW == 24 * 3600


def test_default_window_drops_last_good_data_after_25_minutes(clock):
    get_or_fetch("dc_test_default", ["x"], TTL_SLOW, lambda: [{"anio": 2024}])
    clock.now += 5000  # fresco y copia vieja por defecto (25 min) ya vencidos
    with pytest.raises(Exception):
        get_or_fetch("dc_test_default", ["x"], TTL_SLOW, _down)


def test_datacrim_window_serves_last_good_data_after_hours(clock):
    get_or_fetch("dc_test_24h", ["x"], TTL_SLOW, lambda: [{"anio": 2024}], stale_factor=DATACRIM_STALE_FACTOR)
    clock.now += 5000  # más de 1 h después, con ArcGIS caído
    value, fresh = get_or_fetch("dc_test_24h", ["x"], TTL_SLOW, _down, stale_factor=DATACRIM_STALE_FACTOR)

    assert value == [{"anio": 2024}]
    assert fresh is False
