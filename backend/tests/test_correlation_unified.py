from datetime import datetime

import pytest

from app.utils.time_utils import utcnow
from app.services.correlation import CorrelationEngine, CorrelationConfig, v1_engine, v2_engine
from app.services.correlation.signals import (
    normalize_text, text_hash, correlate_semantic, correlate_temporal,
    correlate_spatial, correlate_by_entities, correlate_by_narrative,
    correlate_by_source, correlate_by_type, correlate_by_infrastructure,
    correlate_by_route, NARRATIVE_STOPWORDS, INFRA_KEYWORDS, ROUTE_KEYWORDS,
)

class MockEvent:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class TestConfig:
    def test_v1_style(self):
        cfg = CorrelationConfig.v1_style()
        assert cfg.name == "v1"
        assert cfg.combine_mode == "threshold_gated"
        assert "semantic" in cfg.signal_weights

    def test_v2_style(self):
        cfg = CorrelationConfig.v2_style()
        assert cfg.name == "v2"
        assert cfg.combine_mode == "weighted_sum"
        assert "event_type" in cfg.signal_weights

    def test_custom_config(self):
        cfg = CorrelationConfig(
            name="custom",
            signal_weights={"semantic": 1.0},
            combine_mode="weighted_sum",
        )
        engine = CorrelationEngine(cfg)
        a = MockEvent(embedding=bytes(256))
        b = MockEvent(embedding=bytes(256))
        score, signals = engine.correlate_pair(a, b)
        assert "semantic" in signals

class TestEngine:
    def test_v1_and_v2_different_weights(self):
        a = MockEvent(
            title="Robo en Lima", summary="Asalto a mano armada",
            location="Lima", lat=-12.0, lng=-77.0,
            created_at=datetime(2026, 6, 19, 10, 0),
            type="security",
        )
        b = MockEvent(
            title="Asalto en Miraflores", summary="Robo con violencia",
            location="Miraflores", lat=-12.1, lng=-77.0,
            created_at=datetime(2026, 6, 19, 10, 30),
            type="security",
        )
        score1, _ = v1_engine.correlate_pair(a, b)
        score2, _ = v2_engine.correlate_pair(a, b)
        assert isinstance(score1, float)
        assert isinstance(score2, float)

    def test_cluster_empty(self):
        engine = CorrelationEngine(CorrelationConfig.v2_style())
        assert engine.cluster([]) == []

    def test_cluster_single_event(self):
        engine = CorrelationEngine(CorrelationConfig.v2_style())
        a = MockEvent(title="test", lat=-12.0, lng=-77.0, created_at=datetime(2026, 6, 19, 10, 0))
        assert engine.cluster([a]) == []

    def test_find_duplicates_exact_hash(self):
        engine = CorrelationEngine(CorrelationConfig.v2_style())
        a = MockEvent(id=1, title="Robo en Lima", summary="Asalto", location="Lima")
        b = MockEvent(id=2, title="Robo en Lima", summary="Asalto", location="Lima")
        dups = engine.find_duplicates([a, b])
        assert len(dups) == 1
        assert dups[0]["method"] == "hash"

    def test_detect_campaigns_no_clusters(self):
        engine = CorrelationEngine(CorrelationConfig.v2_style())
        a = MockEvent(id=1, title="A", created_at=datetime(2026, 6, 19, 10, 0))
        b = MockEvent(id=2, title="B", created_at=datetime(2026, 6, 19, 11, 0))
        camps = engine.detect_campaigns([a, b], time_window_minutes=120)
        assert camps == []

class TestSignals:
    def test_normalize_text(self):
        assert normalize_text("Hola, Mundo!") == "hola mundo"

    def test_text_hash(self):
        h1 = text_hash("test text")
        h2 = text_hash("test text")
        h3 = text_hash("different")
        assert h1 == h2
        assert h1 != h3

    def test_correlate_semantic_no_embedding(self):
        a = MockEvent(title="test")
        b = MockEvent(title="test")
        assert correlate_semantic(a, b) == 0.0

    def test_correlate_temporal_same_time(self):
        now = utcnow()
        a = MockEvent(created_at=now)
        b = MockEvent(created_at=now)
        assert correlate_temporal(a, b) == 1.0

    def test_correlate_temporal_far_apart(self):
        a = MockEvent(created_at=datetime(2026, 1, 1, 0, 0))
        b = MockEvent(created_at=datetime(2026, 6, 19, 0, 0))
        assert correlate_temporal(a, b, max_minutes=60) == 0.0

    def test_correlate_spatial_no_coords(self):
        a = MockEvent(title="test")
        b = MockEvent(title="test")
        assert correlate_spatial(a, b) == 0.0

    def test_correlate_spatial_same_point(self):
        a = MockEvent(lat=-12.0, lng=-77.0)
        b = MockEvent(lat=-12.0, lng=-77.0)
        assert abs(correlate_spatial(a, b) - 1.0) < 0.001

    def test_correlate_by_entities_no_data(self):
        a = MockEvent(title="test")
        b = MockEvent(title="test")
        assert correlate_by_entities(a, b) == 0.0

    def test_correlate_by_entities_shared(self):
        a = MockEvent(entities_json='{"PERSON": ["Juan"], "ORG": ["Empresa"]}')
        b = MockEvent(entities_json='{"PERSON": ["Juan"], "ORG": ["Otra"]}')
        score = correlate_by_entities(a, b)
        assert 0.0 < score < 1.0

    def test_correlate_by_narrative_shared(self):
        a = MockEvent(title="robo asalto violencia")
        b = MockEvent(title="robo asalto banco")
        score = correlate_by_narrative(a, b)
        assert score > 0.0

    def test_correlate_by_narrative_no_shared(self):
        a = MockEvent(title="terremoto en la costa")
        b = MockEvent(title="protesta en el centro")
        score = correlate_by_narrative(a, b)
        assert score == 0.0

    def test_correlate_by_source_same(self):
        a = MockEvent(source="RPP")
        b = MockEvent(source="rpp")
        assert correlate_by_source(a, b) == 1.0

    def test_correlate_by_source_different(self):
        a = MockEvent(source="RPP")
        b = MockEvent(source="El Comercio")
        assert correlate_by_source(a, b) == 0.0

    def test_correlate_by_type_match(self):
        a = MockEvent(type="security")
        b = MockEvent(type="security")
        assert correlate_by_type(a, b) == 1.0

    def test_correlate_by_type_no_match(self):
        a = MockEvent(type="security")
        b = MockEvent(type="general")
        assert correlate_by_type(a, b) == 0.0

    def test_correlate_by_infrastructure(self):
        a = MockEvent(title="incendio en hospital")
        b = MockEvent(title="alerta en hospital")
        score = correlate_by_infrastructure(a, b)
        assert score > 0.0

    def test_correlate_by_route(self):
        a = MockEvent(title="accidente en panamericana")
        b = MockEvent(title="bloqueo en panamericana")
        score = correlate_by_route(a, b)
        assert score > 0.0
