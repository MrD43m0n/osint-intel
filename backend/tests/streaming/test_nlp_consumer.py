"""Tests para la integración del clasificador ML (`classifier_trainer.classify`)
dentro de `nlp_consumer.py` (ítem 6 de `docs/FASE_5_IA_ML.md`, RSK-007).

`run_nlp_consumer()` corre en un `while True` pensado para un thread daemon de
larga duración, así que para poder probarlo de forma determinista se mockea
`get_consumer` con un `side_effect` de dos llamadas: la primera entrega un solo
mensaje Kafka falso (como una lista iterable), la segunda lanza una excepción
de control (`_StopLoop`) que corta el `while True` externo apenas se agota el
primer mensaje, sin depender de Kafka real ni de spaCy/sentence-transformers.
"""
import pytest
from types import SimpleNamespace
from unittest.mock import MagicMock, create_autospec

from app.services.streaming import nlp_consumer


class _StopLoop(BaseException):
    """Excepción de control para salir del `while True` de run_nlp_consumer()
    tras procesar exactamente un mensaje, sin necesidad de un consumer real.

    Hereda de BaseException (no Exception) para que el `except Exception` del
    consumer no la capture y no entre en la pausa de reconexión de 10 s.
    """


def _one_message_consumer(message):
    """Consumer falso: entrega un mensaje y luego corta el loop.

    El consumer se reutiliza entre vueltas (PR-14), así que el corte debe venir
    de la propia iteración y no de una segunda llamada a get_consumer."""
    yield message
    raise _StopLoop()


RAW_ITEM = {
    "id": 1,
    "title": "Robo a mano armada",
    "content": "Un robo ocurrio en Lima esta madrugada",
    "source": "test-source",
    "url": "http://example.com/1",
    "pipeline_trace_id": "trace-123",
}

FAKE_NLP_RESULT = {
    "language": "es",
    "entities": {},
    "keywords": ["robo"],
    "summary": "resumen",
    "event_type": "security",
    "location": "Lima",
    "region": "Lima",
    "district": "Lima",
}


def _make_message(raw_item):
    return SimpleNamespace(value=raw_item, headers=None)


def _run_one_message(monkeypatch, classify_mock):
    """Ejecuta run_nlp_consumer() con un único mensaje y devuelve el mock de
    `produce` para inspeccionar el payload publicado en `nlp_results`."""
    monkeypatch.setattr(
        nlp_consumer, "analyze",
        # autospec: falla si la llamada no encaja con la firma real (PR-75).
        create_autospec(nlp_consumer.analyze, return_value=FAKE_NLP_RESULT),
    )
    monkeypatch.setattr(nlp_consumer, "classify", classify_mock)
    monkeypatch.setattr(
        nlp_consumer,
        "get_consumer",
        MagicMock(return_value=_one_message_consumer(_make_message(RAW_ITEM))),
    )
    produce_mock = MagicMock()
    monkeypatch.setattr(nlp_consumer, "produce", produce_mock)

    with pytest.raises(_StopLoop):
        nlp_consumer.run_nlp_consumer()

    return produce_mock


class TestNlpConsumerMlClassifierIntegration:
    def test_classify_called_with_expected_text(self, monkeypatch):
        classify_mock = MagicMock(
            return_value={"category": "security", "confidence": 0.9, "method": "trained"}
        )
        _run_one_message(monkeypatch, classify_mock)

        expected_text = f"{RAW_ITEM['title']} {RAW_ITEM['content']}"
        classify_mock.assert_called_once_with(expected_text)

    def test_ml_fields_propagated_to_nlp_results_payload(self, monkeypatch):
        classify_mock = MagicMock(
            return_value={"category": "security", "confidence": 0.8123, "method": "zero_shot"}
        )
        produce_mock = _run_one_message(monkeypatch, classify_mock)

        produce_mock.assert_called_once()
        args, kwargs = produce_mock.call_args
        topic = args[0]
        payload = args[1]
        assert topic == "nlp_results"

        # Campos preexistentes (retrocompatibilidad con event_consumer.py)
        assert payload["event_type"] == "security"
        assert payload["title"] == RAW_ITEM["title"]
        assert payload["content"] == RAW_ITEM["content"]

        # Campos nuevos del clasificador ML
        assert payload["ml_category"] == "security"
        assert payload["ml_confidence"] == 0.8123
        assert payload["ml_method"] == "zero_shot"

    def test_classify_failure_does_not_break_consumer_and_fields_are_none(
        self, monkeypatch
    ):
        classify_mock = MagicMock(side_effect=RuntimeError("modelo no disponible"))
        produce_mock = _run_one_message(monkeypatch, classify_mock)

        # El consumer no debe romperse: produce() igual se llama con el resto
        # del enriquecimiento NLP intacto.
        produce_mock.assert_called_once()
        args, _kwargs = produce_mock.call_args
        payload = args[1]

        assert payload["event_type"] == "security"
        assert payload["ml_category"] is None
        assert payload["ml_confidence"] is None
        assert payload["ml_method"] is None
