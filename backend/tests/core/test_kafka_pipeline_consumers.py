"""PR-14: los consumidores del pipeline no se recrean en cada vuelta ni comparten grupo.

Antes: el iterador termina por consumer_timeout_ms (1 s), el bucle externo creaba otro
KafkaConsumer sin cerrar el anterior y el grupo rebalanceaba cada segundo; además las tres
etapas compartían group_id. Se simula Kafka con un consumidor falso.
"""
from unittest.mock import MagicMock, patch

import pytest

from app.core.kafka_config import CONSUMER_GROUPS, TOPICS
from app.services.streaming import event_consumer, nlp_consumer, risk_consumer


class _Stop(BaseException):
    """Cortacorriente de la prueba. BaseException para que el except Exception del consumidor no lo capture."""


class FakeConsumer:
    """Iterador vacío que termina al instante (como el timeout de Kafka) y cuenta sus vueltas."""

    def __init__(self, stop_after: int, error_on_first: bool = False):
        self.iterations = 0
        self.stop_after = stop_after
        self.error_on_first = error_on_first
        self.closed = False

    def __iter__(self):
        self.iterations += 1
        if self.error_on_first and self.iterations == 1:
            raise RuntimeError("broker caído")
        if self.iterations >= self.stop_after:
            raise _Stop()
        return iter([])

    def close(self):
        self.closed = True


RUNNERS = [
    (nlp_consumer, "run_nlp_consumer", "raw_items", "nlp"),
    (event_consumer, "run_event_consumer", "nlp_results", "event"),
    (risk_consumer, "run_risk_consumer", "event_results", "risk"),
]


@pytest.mark.parametrize("module,runner,topic_key,group_key", RUNNERS)
def test_consumer_is_reused_across_timeouts(module, runner, topic_key, group_key):
    fake = FakeConsumer(stop_after=4)
    with patch.object(module, "get_consumer", return_value=fake) as get, \
            patch.object(module.time, "sleep") as sleep:
        with pytest.raises(_Stop):
            getattr(module, runner)()

    assert get.call_count == 1, "no debe recrear el consumidor en cada vuelta"
    assert fake.iterations == 4
    assert not fake.closed
    sleep.assert_not_called()


@pytest.mark.parametrize("module,runner,topic_key,group_key", RUNNERS)
def test_consumer_is_closed_and_recreated_on_error(module, runner, topic_key, group_key):
    first = FakeConsumer(stop_after=99, error_on_first=True)
    second = FakeConsumer(stop_after=2)
    with patch.object(module, "get_consumer", side_effect=[first, second]) as get, \
            patch.object(module.time, "sleep"):
        with pytest.raises(_Stop):
            getattr(module, runner)()

    assert first.closed, "el consumidor con error debe cerrarse"
    assert get.call_count == 2
    assert get.call_args_list[0].args[0] == TOPICS[topic_key]
    assert get.call_args_list[0].kwargs["group_id"] == CONSUMER_GROUPS[group_key]


@pytest.mark.parametrize("module,runner,topic_key,group_key", RUNNERS)
def test_each_stage_uses_its_own_group(module, runner, topic_key, group_key):
    fake = FakeConsumer(stop_after=1)
    with patch.object(module, "get_consumer", return_value=fake) as get:
        with pytest.raises(_Stop):
            getattr(module, runner)()
    assert get.call_args.kwargs["group_id"] == CONSUMER_GROUPS[group_key]


def test_groups_are_distinct_per_stage():
    groups = list(CONSUMER_GROUPS.values())
    assert len(groups) == len(set(groups)) == 3
