"""PR-64: /health reutiliza los clientes de Redis y Kafka en lugar de crear uno por petición."""
from unittest.mock import MagicMock, patch

import pytest

from app.routes import health


@pytest.fixture(autouse=True)
def _reset_clients():
    health._redis_client = None
    health._kafka_admin = None
    yield
    health._redis_client = None
    health._kafka_admin = None


def test_redis_client_is_created_once_and_reused():
    client = MagicMock()
    with patch("redis.from_url", return_value=client) as from_url:
        assert health._check_redis() == {"status": "ok"}
        assert health._check_redis() == {"status": "ok"}

    assert from_url.call_count == 1
    assert client.ping.call_count == 2


def test_redis_client_is_recreated_after_failure():
    broken = MagicMock()
    broken.ping.side_effect = ConnectionError("caído")
    healthy = MagicMock()
    with patch("redis.from_url", side_effect=[broken, healthy]) as from_url:
        assert health._check_redis()["status"] == "error"
        assert health._check_redis() == {"status": "ok"}

    assert from_url.call_count == 2


def test_kafka_admin_is_created_once_and_reused():
    admin = MagicMock()
    admin.describe_cluster.return_value = {"brokers": [{"id": 1}]}
    with patch("kafka.KafkaAdminClient", return_value=admin) as ctor:
        assert health._check_kafka() == {"status": "ok", "brokers": 1}
        assert health._check_kafka() == {"status": "ok", "brokers": 1}

    assert ctor.call_count == 1
    assert admin.describe_cluster.call_count == 2
    admin.close.assert_not_called()


def test_kafka_admin_is_recreated_after_failure():
    broken = MagicMock()
    broken.describe_cluster.side_effect = RuntimeError("sin respuesta")
    healthy = MagicMock()
    healthy.describe_cluster.return_value = {"brokers": []}
    with patch("kafka.KafkaAdminClient", side_effect=[broken, healthy]) as ctor:
        assert health._check_kafka()["status"] == "error"
        assert health._check_kafka() == {"status": "ok", "brokers": 0}

    assert ctor.call_count == 2
    broken.close.assert_called_once()
