import pytest
from app.services.risk_engine.aggregator import aggregate, aggregate_v1, WEIGHTS_V1


def test_aggregator_weights_sum_to_one():
    total = sum(WEIGHTS_V1.values())
    assert abs(total - 1.0) < 0.001


def test_aggregator_zero_signals():
    result = aggregate({})
    assert result == 0.0


def test_aggregator_v1_all_max():
    result = aggregate_v1({k: 1.0 for k in WEIGHTS_V1})
    assert abs(result - 1.0) < 0.001


def test_aggregator_v1_partial():
    signals = {"mentions": 1.0, "type": 1.0}
    expected = 1.0 * WEIGHTS_V1["mentions"] + 1.0 * WEIGHTS_V1["type"]
    result = aggregate_v1(signals)
    assert abs(result - expected) < 0.001


def test_aggregator_v1_mixed():
    signals = {"mentions": 0.5, "type": 0.8, "velocity": 0.3}
    expected = (
        0.5 * WEIGHTS_V1["mentions"]
        + 0.8 * WEIGHTS_V1["type"]
        + 0.3 * WEIGHTS_V1["velocity"]
    )
    result = aggregate_v1(signals)
    assert abs(result - expected) < 0.001
