"""Cadena completa raw-items -> nlp -> event -> risk -> alerts con las funciones reales (PR-75).

Solo se simulan el broker (cola en memoria que serializa a JSON como el productor real), los
embeddings (requieren descargar un modelo), el clasificador ML y Redis. `analyze`, `process_event`
y `calculate_risk` NO se simulan: el fallo que cubre este test pasó inadvertido precisamente
porque otro test los sustituía por una versión con distinta firma.
"""
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest
from sqlalchemy.orm import sessionmaker

from app.core.kafka_config import TOPICS
from app.models.alert import Alert
from app.models.event import Event
from app.services import event_engine
from app.services.streaming import event_consumer, nlp_consumer, risk_consumer


class _StopLoop(BaseException):
    """Corta el `while True` del consumer; no es Exception para que este no la capture."""


class FakeBroker:
    def __init__(self):
        self.topics = {name: [] for name in TOPICS.values()}

    def produce(self, topic_key, message, headers=None):
        self.topics[TOPICS[topic_key]].append(json.loads(json.dumps(message, default=str)))
        return True

    def get_consumer(self, topic, group_id=None):
        for offset, value in enumerate(self.topics[topic]):
            yield SimpleNamespace(value=value, headers=None, offset=offset)
        raise _StopLoop()


def _fake_embedding(text):
    seed = int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)
    return np.random.default_rng(seed).normal(size=384)


@pytest.fixture
def broker(monkeypatch, db_session):
    fake = FakeBroker()
    session_factory = sessionmaker(
        bind=db_session.connection(), join_transaction_mode="create_savepoint"
    )
    for module in (nlp_consumer, event_consumer, risk_consumer):
        monkeypatch.setattr(module, "produce", fake.produce)
        monkeypatch.setattr(module, "get_consumer", fake.get_consumer)
    for module in (event_consumer, risk_consumer):
        monkeypatch.setattr(module, "SessionLocal", session_factory)
        monkeypatch.setattr(module, "cache", MagicMock())
    monkeypatch.setattr(
        nlp_consumer, "classify",
        lambda text: {"category": "security", "confidence": 0.9, "method": "trained"},
    )
    monkeypatch.setattr(event_engine, "get_embedding", _fake_embedding)
    return fake


def _run_chain():
    for run in (
        nlp_consumer.run_nlp_consumer,
        event_consumer.run_event_consumer,
        risk_consumer.run_risk_consumer,
    ):
        with pytest.raises(_StopLoop):
            run()


RAW_ITEMS = [
    {
        "title": "Sismo de magnitud 6.1 sacude Arequipa",
        "content": "El terremoto dejó 3 fallecidos y 20 heridos. Hay emergencia en Cayma.",
        "source": "RPP_Noticias", "url": "https://example.invalid/1", "pipeline_trace_id": "t-1",
    },
    {
        "title": "Asalto a mano armada en San Juan de Miraflores",
        "content": "Dos heridos tras el robo y el tiroteo.",
        "source": "Andina", "url": "https://example.invalid/2", "pipeline_trace_id": "t-2",
    },
]


def test_raw_items_become_events_with_risk_and_alerts(broker, db_session):
    for item in RAW_ITEMS:
        broker.produce("raw_items", item)

    _run_chain()

    counts = {topic: len(msgs) for topic, msgs in broker.topics.items()}
    assert counts["nlp-results"] == 2
    assert counts["event-results"] == 2
    assert counts["risk-results"] == 2

    events = {e.pipeline_trace_id: e for e in db_session.query(Event).all()}
    quake, robbery = events["t-1"], events["t-2"]
    assert (quake.type, quake.region, quake.district) == ("natural_disaster", "Arequipa", "Cayma")
    assert (robbery.type, robbery.region) == ("security", "Lima")
    assert robbery.district == "San Juan De Miraflores"
    assert None not in (quake.lat, quake.lng, robbery.lat, robbery.lng)

    for result in broker.topics["risk-results"]:
        event = db_session.get(Event, result["event_id"])
        assert isinstance(result["risk_score"], float)
        assert result["risk_score"] == pytest.approx(event.risk_score)
        assert result["risk_level"] == event.risk_level
        # La alerta vigente refleja el nivel final del evento.
        alerts = (
            db_session.query(Alert).filter(Alert.event_id == event.id).order_by(Alert.id).all()
        )
        assert alerts[-1].severity == event.risk_level

    high = [r for r in broker.topics["risk-results"] if r["risk_level"] in ("alto", "critico")]
    assert len(broker.topics["alerts"]) == len(high)


def test_risk_stage_does_not_duplicate_the_alert(broker, db_session):
    broker.produce("raw_items", RAW_ITEMS[0])
    _run_chain()

    event = db_session.query(Event).one()
    severities = [a.severity for a in db_session.query(Alert).filter(Alert.event_id == event.id)]
    assert len(severities) == len(set(severities))


def test_untyped_news_still_becomes_an_event(broker, db_session):
    broker.produce("raw_items", {
        "title": "Feria gastronómica en Miraflores", "content": "Habrá música y comida.",
        "source": "Andina", "pipeline_trace_id": "t-3",
    })
    _run_chain()

    assert len(broker.topics["risk-results"]) == 1
    assert db_session.query(Event).one().type == "general"
