"""Pruebas de los contratos del pipeline y del cálculo de riesgo.

Cubren los defectos DEF-01 (contrato NLP roto) y DEF-02 (dict en columna
Float) sin requerir un broker de Kafka.
"""
from unittest.mock import MagicMock

from app.utils.time_utils import utcnow
from app.services.streaming.contracts import (
    NlpResultMessage,
    RawItemMessage,
    validate,
    event_type_from,
)
from app.services.streaming.nlp_consumer import build_nlp_result
from app.services.risk_engine.engine import calculate_risk, classify_risk, level_ge


class MockEvent:
    def __init__(self, **kw):
        self.id = kw.get("id", 1)
        self.title = kw.get("title", "Evento")
        self.summary = kw.get("summary", "")
        self.location = kw.get("location", "Lima")
        self.mentions_count = kw.get("mentions_count", 1)
        self.type = kw.get("type", "general")
        self.source_diversity = kw.get("source_diversity", 1)
        self.risk_score = kw.get("risk_score", 0.0)
        self.risk_level = kw.get("risk_level", "bajo")
        self.spike_score = kw.get("spike_score", 0.0)
        self.is_spike = kw.get("is_spike", False)
        self.lat = kw.get("lat", -12.0)
        self.lng = kw.get("lng", -77.0)
        self.created_at = kw.get("created_at") or utcnow()
        self.first_detected_at = kw.get("first_detected_at") or self.created_at
        self.last_updated_at = kw.get("last_updated_at") or utcnow()


def test_build_nlp_result_provides_required_keys():
    enriched = build_nlp_result({
        "id": 1,
        "title": "Sismo leve en Lima",
        "content": "Un sismo de magnitud 4.0 se sintió en Lima",
        "source": "sismos",
    })

    assert enriched["language"]
    assert enriched["event_type"]
    assert enriched["title"] == "Sismo leve en Lima"
    assert "entities" in enriched and "keywords" in enriched


def test_build_nlp_result_handles_missing_fields():
    enriched = build_nlp_result({"title": "", "content": ""})

    assert enriched["language"] == "es"
    assert enriched["event_type"] == "general"


def test_raw_item_contract_defaults():
    raw = RawItemMessage.model_validate({"title": "t"})
    assert raw.id is None
    assert raw.content == ""


def test_validate_rejects_wrong_shape():
    assert validate("event_results", {"title": "sin event_id"}) is None
    assert validate("event_results", {"event_id": 5}) is not None
    assert validate("desconocido", {}) is None


def test_event_type_from_prefers_nlp_key():
    assert event_type_from({"event_type": "sismo"}, "") == "sismo"
    assert event_type_from({}, "incendio forestal") != ""


def test_calculate_risk_score_is_float():
    event = MockEvent(type="security", mentions_count=5, source_diversity=2)
    result = calculate_risk(event)

    assert isinstance(result["score"], float)
    assert isinstance(result["score_operational"], float)
    assert 0.0 <= result["score"] <= 1.0
    assert isinstance(classify_risk(result["score"]), str)


def test_level_ge_ordering():
    assert level_ge("critico", "bajo") is True
    assert level_ge("bajo", "critico") is False
    assert level_ge("informativo", "informativo") is True
    assert level_ge("medio", "nivel_invalido") is True


def test_maybe_generate_alert_respects_min_level():
    from app.services.risk_engine.engine import maybe_generate_alert

    db = MagicMock()
    event = MockEvent(type="general", mentions_count=1, source_diversity=1)
    low_result = {"score": 0.1, "components": {}, "signals": {}}

    created = maybe_generate_alert(
        db, event, risk_result=low_result, min_level="alto", dedupe=False,
    )
    assert created is None
    db.add.assert_not_called()

    created = maybe_generate_alert(
        db, event, risk_result=low_result, min_level="informativo", dedupe=False,
    )
    assert created is not None
    assert event.risk_level == "bajo"


def test_maybe_generate_alert_dedupe_skips_existing():
    from app.services.risk_engine.engine import maybe_generate_alert

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = object()
    event = MockEvent(type="security", mentions_count=5, source_diversity=3)
    result = {"score": 0.9, "components": {}, "signals": {}}

    created = maybe_generate_alert(db, event, risk_result=result, dedupe=True)
    assert created is None
    db.add.assert_not_called()
