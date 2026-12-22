"""PR-62: un mensaje que no es JSON no debe provocar un bucle de reconexión sobre el mismo offset.

Antes: el deserializador lanzaba dentro de `for message in consumer`, el except exterior cerraba
el consumidor y lo recreaba, y Kafka volvía a entregar el mismo mensaje sin fin.
"""
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.core.kafka_consumer import InvalidMessage, JSONDeserializer, is_invalid_message
from app.services.streaming import event_consumer, nlp_consumer, risk_consumer


class _Stop(BaseException):
    """Cortacorriente de la prueba (no es Exception, así que el consumidor no lo captura)."""


class FakeConsumer:
    """Primera vuelta: entrega un único mensaje. Segunda vuelta: corta la ejecución."""

    def __init__(self, messages):
        self.messages = messages
        self.iterations = 0
        self.closed = False

    def __iter__(self):
        self.iterations += 1
        if self.iterations == 1:
            return iter(self.messages)
        raise _Stop()

    def close(self):
        self.closed = True


RUNNERS = [
    (nlp_consumer, "run_nlp_consumer", "raw_items", "nlp"),
    (event_consumer, "run_event_consumer", "nlp_results", "event"),
    (risk_consumer, "run_risk_consumer", "event_results", "risk"),
]


def test_deserializer_returns_marker_for_invalid_json():
    result = JSONDeserializer()(b"{esto no es json")

    assert is_invalid_message(result)
    assert isinstance(result, InvalidMessage)


def test_deserializer_returns_marker_for_invalid_utf8():
    assert is_invalid_message(JSONDeserializer()(b"\xff\xfe\x00"))


def test_deserializer_decodes_valid_json():
    assert JSONDeserializer()(b'{"event_id": 1}') == {"event_id": 1}


@pytest.mark.parametrize("module,runner,topic_key,group_key", RUNNERS)
def test_invalid_message_is_skipped_without_recreating_consumer(module, runner, topic_key, group_key):
    fake = FakeConsumer([SimpleNamespace(value=InvalidMessage("basura"), offset=7)])
    with patch.object(module, "get_consumer", return_value=fake) as get, \
            patch.object(module.time, "sleep"), \
            patch.object(module, "logger") as log:
        with pytest.raises(_Stop):
            getattr(module, runner)()

    assert get.call_count == 1, "el mensaje inválido no debe forzar una reconexión"
    assert not fake.closed
    assert fake.iterations == 2
    log.error.assert_called_once()
    assert "offset=%s" in log.error.call_args.args[0]
    assert log.error.call_args.args[1] == 7
