import pytest
from app.services.risk.aggregator import (
    aggregate_v1,
    aggregate_operational,
    aggregate,
    get_components,
    WEIGHTS_V1,
)


class TestAggregateV1:
    def test_all_signals_present(self):
        signals = {name: 1.0 for name in WEIGHTS_V1}
        score = aggregate_v1(signals)
        assert score == pytest.approx(1.0, rel=1e-3)

    def test_all_signals_zero(self):
        signals = {name: 0.0 for name in WEIGHTS_V1}
        assert aggregate_v1(signals) == 0.0

    def test_partial_signals(self):
        signals = {}
        for name, weight in WEIGHTS_V1.items():
            signals[name] = 1.0 if weight > 0.1 else 0.0
        score = aggregate_v1(signals)
        assert 0.0 < score < 1.0


class TestAggregateOperational:
    def test_returns_score_and_components(self):
        signals = {
            "type": 0.8, "geo_risk": 0.7, "sentiment": 0.5,
            "escalation_probability": 0.6, "critical_infrastructure": 0.4,
            "route_disruption": 0.3, "population_exposure": 0.6,
            "resource_distance": 0.5, "operational_impact": 0.7,
            "velocity": 0.8, "spike": 0.5,
            "confidence_score": 0.7, "source_rep": 0.6,
            "misinformation_risk": 0.2,
        }
        score, components = aggregate_operational(signals)
        assert 0.0 <= score <= 1.0
        assert isinstance(components, dict)
        assert "threat" in components
        assert "vulnerability" in components
        assert "exposure" in components
        assert "velocity" in components
        assert "confidence" in components


class TestAggregate:
    def test_operational_default(self):
        signals = {"type": 0.5, "geo_risk": 0.5, "sentiment": 0.5,
                   "escalation_probability": 0.5, "critical_infrastructure": 0.5,
                   "route_disruption": 0.5, "population_exposure": 0.5,
                   "resource_distance": 0.5, "operational_impact": 0.5,
                   "velocity": 0.5, "spike": 0.5, "confidence_score": 0.5,
                   "source_rep": 0.5, "misinformation_risk": 0.5}
        op = aggregate(signals, use_operational=True)
        v1 = aggregate(signals, use_operational=False)
        assert op != v1  # different strategies produce different results


class TestGetComponents:
    def test_returns_component_dict(self):
        signals = {
            "type": 0.8, "geo_risk": 0.7, "sentiment": 0.5,
            "escalation_probability": 0.6,
            "critical_infrastructure": 0.4, "route_disruption": 0.3,
            "population_exposure": 0.6,
            "resource_distance": 0.5, "operational_impact": 0.7,
            "velocity": 0.8, "spike": 0.5,
            "confidence_score": 0.7, "source_rep": 0.6,
            "misinformation_risk": 0.2,
        }
        components = get_components(signals)
        assert len(components) == 5
