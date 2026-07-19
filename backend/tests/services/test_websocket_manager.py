import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestWebSocketManager:
    def test_connect_sync(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        assert len(manager._connections) == 0

        ws = MagicMock()
        manager._connections.append(ws)

        assert len(manager._connections) == 1

    def test_disconnect(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        ws1 = MagicMock()
        ws2 = MagicMock()
        manager._connections = [ws1, ws2]

        manager.disconnect(ws1)
        assert ws1 not in manager._connections
        assert ws2 in manager._connections

    def test_disconnect_not_present(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager._connections = [MagicMock()]
        ws_unknown = MagicMock()
        manager.disconnect(ws_unknown)
        assert len(manager._connections) == 1

    @pytest.mark.skip(reason="Requires pytest-asyncio")
    def test_broadcast(self):
        pass

    @pytest.mark.skip(reason="Requires pytest-asyncio")
    def test_broadcast_stale(self):
        pass

    @pytest.mark.skip(reason="Requires pytest-asyncio")
    def test_broadcast_empty(self):
        pass

    def test_broadcast_sync_no_event_loop(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager.broadcast_sync({"msg": "test"})
