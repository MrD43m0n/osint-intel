from datetime import datetime

import pytest
from unittest.mock import MagicMock

from app.utils.time_utils import utcnow

from app.services.risk_engine.engine import calculate_risk, classify_risk, generate_alert_if_needed
from app.services.risk_engine.signals import (
    mentions_signal,
    type_signal,
    source_diversity_signal,
    location_presence_signal,
    velocity_signal,
    spike_signal,
    geo_risk_signal,
    temporal_signal,
)

class MockEvent:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

def test_classify_risk():
    assert classify_risk(0.1) == "bajo"
    assert classify_risk(0.3) == "medio"
    assert classify_risk(0.5) == "medio"
    assert classify_risk(0.6) == "alto"
    assert classify_risk(0.7) == "alto"
    assert classify_risk(0.8) == "critico"
    assert classify_risk(0.9) == "critico"

def test_mentions_signal():
    event = MockEvent(mentions_count=5)
    assert mentions_signal(event) == 0.5

    event = MockEvent(mentions_count=20)
    assert mentions_signal(event) == 1.0

def test_type_signal():
    type_scores = {"security": 0.85, "general": 0.20}
    event = MockEvent(type="security")
    assert type_signal(event, type_scores) == 0.85

    event = MockEvent(type="unknown")
    assert type_signal(event, type_scores) == 0.3

def test_source_diversity_signal():
    event = MockEvent(source_diversity=3)
    assert source_diversity_signal(event) == 0.6

    event = MockEvent(source_diversity=10)
    assert source_diversity_signal(event) == 1.0

def test_location_presence_signal():
    event = MockEvent(location="Lima")
    assert location_presence_signal(event) == 0.7

    event = MockEvent(location=None)
    assert location_presence_signal(event) == 0.3

def test_spike_signal():
    event = MockEvent(spike_score=0.8)
    assert spike_signal(event) == 0.8

    event = MockEvent(spike_score=0.0)
    assert spike_signal(event) == 0.0

def test_geo_risk_signal():
    event = MockEvent(location="Lima")
    assert geo_risk_signal(event) == 0.8

    event = MockEvent(location=None)
    assert geo_risk_signal(event) == 0.3

    event = MockEvent(location="UnknownCity")
    assert geo_risk_signal(event) == 0.4

def test_temporal_signal():
    event = MockEvent(last_updated_at=datetime(2026, 5, 10, 3, 0))
    assert temporal_signal(event) == 0.8

    event = MockEvent(last_updated_at=datetime(2026, 5, 10, 12, 0))
    assert temporal_signal(event) == 0.3

def test_calculate_risk_defaults():
    event = MockEvent(
        title="Test Event",
        summary="reporte de incidente",
        mentions_count=5,
        type="security",
        source_diversity=3,
        location="Lima",
        spike_score=0.0,
        risk_score=0.5,
        is_spike=False,
        lat=-12.0,
        lng=-77.0,
        last_updated_at=utcnow(),
        created_at=utcnow(),
    )
    result = calculate_risk(event)
    assert isinstance(result, dict)
    assert 0.0 <= result["score"] <= 1.0

def test_generate_alert_if_needed():
    db = MagicMock()
    event = MockEvent(
        id=1,
        title="Test Event",
        summary="test summary",
        location="Lima",
        mentions_count=10,
        type="security",
        source_diversity=3,
        risk_score=0.85,
        risk_level="critico",
        spike_score=0.0,
        is_spike=True,
        lat=-12.0,
        lng=-77.0,
        last_updated_at=utcnow(),
        created_at=utcnow(),
    )
    generate_alert_if_needed(db, event)
    db.add.assert_called_once()

def test_generate_alert_always_creates_alert():
    db = MagicMock()
    event = MockEvent(
        id=2,
        title="Low Risk",
        summary="",
        location="Lima",
        mentions_count=1,
        type="general",
        source_diversity=1,
        spike_score=0.0,
        risk_score=0.2,
        is_spike=False,
        lat=-12.0,
        lng=-77.0,
        last_updated_at=utcnow(),
        created_at=utcnow(),
    )
    generate_alert_if_needed(db, event)
    db.add.assert_called_once()
