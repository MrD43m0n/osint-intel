"""PR-32: el worker publica los eventos WebSocket en Redis y la API no pierde ninguno."""
import json
from unittest.mock import MagicMock, patch

import pytest

from app.core.config import settings
from app.services import background_jobs
from app.services import websocket_manager as wm


@pytest.fixture
def relay_publish(monkeypatch):
    monkeypatch.setattr(settings, "WS_RELAY_PUBLISH", True)
    monkeypatch.setattr(wm, "_relay_client", None)


def test_worker_publishes_event_to_relay_channel(relay_publish):
    client = MagicMock()
    with patch("redis.from_url", return_value=client):
        wm.ws_manager.broadcast_sync({"type": "risk_alert", "data": {"id": 7}})

    client.publish.assert_called_once()
    channel, payload = client.publish.call_args.args
    assert channel == settings.WS_RELAY_CHANNEL
    assert json.loads(payload) == {"type": "risk_alert", "data": {"id": 7}}


def test_publish_failure_does_not_raise(relay_publish):
    with patch("redis.from_url", side_effect=ConnectionError("redis caído")):
        wm.ws_manager.broadcast_sync({"type": "x"})  # no debe lanzar


def test_api_without_relay_publish_does_not_touch_redis(monkeypatch):
    monkeypatch.setattr(settings, "WS_RELAY_PUBLISH", False)
    with patch("redis.from_url") as from_url:
        wm.ws_manager.broadcast_sync({"type": "x"})  # sin conexiones: sale sin hacer nada

    from_url.assert_not_called()


def test_background_jobs_return_no_scheduler_when_everything_is_disabled(monkeypatch):
    monkeypatch.setattr(settings, "INGESTION_ENABLED", False)
    monkeypatch.setattr(settings, "RETENTION_ENABLED", False)
    with patch("app.services.streaming.pipeline.start_pipeline") as start:
        scheduler = background_jobs.start_background_jobs()

    assert scheduler is None
    start.assert_called_once()


def test_api_with_subscriber_publishes_and_does_not_deliver_twice(monkeypatch):
    """PR-76: la API publica en el relay y el suscriptor reparte; el envío local no se repite."""
    monkeypatch.setattr(settings, "WS_RELAY_PUBLISH", False)
    monkeypatch.setattr(settings, "WS_RELAY_SUBSCRIBE", True)
    monkeypatch.setattr(wm, "_relay_client", None)
    manager = wm.WebSocketManager()
    client = MagicMock()
    with patch("redis.from_url", return_value=client), patch.object(manager, "broadcast_local_sync") as local:
        manager.broadcast_sync({"type": "new_incident", "data": {"id": "1"}})

    client.publish.assert_called_once()
    local.assert_not_called()


def test_relay_failure_falls_back_to_local_delivery(relay_publish):
    manager = wm.WebSocketManager()
    with patch("redis.from_url", side_effect=ConnectionError("redis caído")), \
            patch.object(manager, "broadcast_local_sync") as local:
        manager.broadcast_sync({"type": "new_alert"})

    local.assert_called_once_with({"type": "new_alert"})


def test_subscriber_delivers_locally_without_republishing(monkeypatch):
    monkeypatch.setattr(settings, "WS_RELAY_PUBLISH", True)
    manager = wm.WebSocketManager()
    with patch("redis.from_url") as from_url, patch.object(manager, "broadcast_local_sync") as local:
        manager.broadcast_local_sync({"type": "x"})

    from_url.assert_not_called()
    local.assert_called_once()
