import pytest
from app.services.risk import RiskEngine, RiskConfig


class TestRiskConfig:
    def test_event_level_defaults(self):
        cfg = RiskConfig.event_level()
        assert cfg.name == "event_level"
        assert cfg.scale_max == 1.0
        assert len(cfg.severity_ranges) == 4

    def test_incident_level_defaults(self):
        cfg = RiskConfig.incident_level()
        assert cfg.name == "incident_level"
        assert cfg.scale_max == 100.0
        assert len(cfg.severity_ranges) == 5


class TestRiskEngine:
    def test_classify_event_level(self):
        engine = RiskEngine(RiskConfig.event_level())
        assert engine.classify(0.1) == "bajo"
        assert engine.classify(0.3) == "medio"
        assert engine.classify(0.5) == "medio"
        assert engine.classify(0.6) == "alto"
        assert engine.classify(0.8) == "critico"

    def test_classify_incident_level(self):
        engine = RiskEngine(RiskConfig.incident_level())
        assert engine.classify(10) == "informativo"
        assert engine.classify(30) == "bajo"
        assert engine.classify(60) == "medio"
        assert engine.classify(80) == "alto"
        assert engine.classify(95) == "critico"

    def test_aggregate_weighted_with_weights(self):
        cfg = RiskConfig.incident_level()
        engine = RiskEngine(cfg)
        signals = {name: 1.0 for name in cfg.signal_weights}
        score = engine.aggregate_weighted(signals)
        expected = sum(cfg.signal_weights.values())
        assert score == pytest.approx(expected, rel=1e-3)
        assert score <= cfg.scale_max

    def test_aggregate_weighted_no_weights(self):
        engine = RiskEngine(RiskConfig.event_level())
        signals = {"a": 0.8, "b": 0.6, "c": 0.4}
        score = engine.aggregate_weighted(signals)
        expected = (0.8 + 0.6 + 0.4) / 3
        assert score == pytest.approx(expected, rel=1e-3)

    def test_aggregate_weighted_empty(self):
        engine = RiskEngine(RiskConfig.event_level())
        assert engine.aggregate_weighted({}) == 0.0

    def test_custom_config(self):
        cfg = RiskConfig(
            name="custom",
            signal_weights={"a": 0.5, "b": 0.5},
            severity_ranges=[("alto", 0.5, 1.0), ("bajo", 0.0, 0.5)],
            scale_max=1.0,
        )
        engine = RiskEngine(cfg)
        assert engine.classify(0.3) == "bajo"
        assert engine.classify(0.7) == "alto"
        score = engine.aggregate_weighted({"a": 1.0, "b": 0.0})
        assert score == 0.5
