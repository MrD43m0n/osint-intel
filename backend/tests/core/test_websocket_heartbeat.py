"""PR-25: keepalive de WebSocket. Sin tráfico, nginx cortaba cada conexión a los 60 s."""
import asyncio
import contextlib
from unittest.mock import AsyncMock, MagicMock

from app.services.websocket_manager import WS_HEARTBEAT_SECONDS, heartbeat


def test_default_interval_is_below_nginx_default_timeout():
    assert WS_HEARTBEAT_SECONDS < 60


def test_heartbeat_sends_ping_periodically():
    ws = MagicMock()
    ws.send_json = AsyncMock()

    async def run():
        task = asyncio.create_task(heartbeat(ws, interval=0.01))
        await asyncio.sleep(0.06)
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    asyncio.run(run())
    assert ws.send_json.await_count >= 2
    ws.send_json.assert_any_await({"type": "ping"})


def test_heartbeat_stops_quietly_when_connection_fails():
    ws = MagicMock()
    ws.send_json = AsyncMock(side_effect=RuntimeError("conexión cerrada"))

    asyncio.run(heartbeat(ws, interval=0.001))  # debe volver sin lanzar

    assert ws.send_json.await_count == 1
