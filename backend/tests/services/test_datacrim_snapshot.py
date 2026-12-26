"""G12: con ArcGIS caído y sin copia en caché, Datacrim sirve el snapshot en vez de 503."""
import pytest

from app.core.source_cache import SourceUnavailable
from app.services import datacrim_snapshot as snap


def _fn(year: int = 2024, crime_type: str = "robo_agravado"):
    return None


def test_entry_key_ignores_positional_vs_keyword_and_defaults():
    k1 = snap.entry_key(_fn, (2024,), {})
    k2 = snap.entry_key(_fn, (), {"year": 2024})
    k3 = snap.entry_key(_fn, (2024, "robo_agravado"), {})
    assert k1 == k2 == k3
    assert snap.entry_key(_fn, (2023,), {}) != k1


def test_snapshot_is_served_when_source_is_down_and_no_cache(monkeypatch):
    monkeypatch.setattr(snap, "_loaded", {snap.entry_key(_fn, (2024,), {}): [{"anio": 2024}]})

    def cached(*args, **kwargs):
        raise SourceUnavailable("ArcGIS caído")

    cached.__wrapped__ = _fn
    wrapper = snap.with_snapshot(_fn, cached)

    assert wrapper(2024) == [{"anio": 2024}]
    assert wrapper(year=2024) == [{"anio": 2024}]


def test_missing_entry_still_raises_503_source(monkeypatch):
    monkeypatch.setattr(snap, "_loaded", {})

    def cached(*args, **kwargs):
        raise SourceUnavailable("ArcGIS caído")

    cached.__wrapped__ = _fn
    wrapper = snap.with_snapshot(_fn, cached)

    with pytest.raises(SourceUnavailable):
        wrapper(2019)


def test_live_data_is_returned_without_touching_snapshot(monkeypatch):
    monkeypatch.setattr(snap, "_loaded", {})

    def cached(*args, **kwargs):
        return ["en vivo"]

    cached.__wrapped__ = _fn
    wrapper = snap.with_snapshot(_fn, cached)
    assert wrapper(2024) == ["en vivo"]
