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

    @pytest.mark.asyncio
    async def test_broadcast(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        ws1, ws2 = AsyncMock(), AsyncMock()
        manager._connections = [ws1, ws2]

        await manager.broadcast({"type": "alert", "n": 1})

        ws1.send_text.assert_awaited_once()
        ws2.send_text.assert_awaited_once()
        assert '"type": "alert"' in ws1.send_text.await_args.args[0]
        assert len(manager._connections) == 2

    @pytest.mark.asyncio
    async def test_broadcast_stale(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        caida, viva = AsyncMock(), AsyncMock()
        caida.send_text.side_effect = RuntimeError("conexión cerrada")
        manager._connections = [caida, viva]

        await manager.broadcast({"type": "alert"})

        viva.send_text.assert_awaited_once()
        assert caida not in manager._connections
        assert viva in manager._connections

    @pytest.mark.asyncio
    async def test_broadcast_empty(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager._connections = []

        await manager.broadcast({"type": "alert"})  # no debe lanzar

        assert manager._connections == []

    def test_broadcast_sync_no_event_loop(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager.broadcast_sync({"msg": "test"})


class TestBroadcastSyncFromThreads:
    """PR-50: broadcast_sync se llama desde hilos sin loop; antes descartaba todo."""

    @pytest.mark.asyncio
    async def test_from_worker_thread_reaches_client(self):
        import asyncio
        import threading

        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager.bind_loop(asyncio.get_running_loop())
        ws = MagicMock()
        ws.send_text = AsyncMock()
        manager._connections.append(ws)

        t = threading.Thread(target=manager.broadcast_sync, args=({"type": "alert", "id": 1},))
        t.start()
        t.join()
        for _ in range(50):
            if ws.send_text.await_count:
                break
            await asyncio.sleep(0.01)

        ws.send_text.assert_awaited_once()
        assert '"type": "alert"' in ws.send_text.await_args.args[0]

    @pytest.mark.asyncio
    async def test_from_threadpool_reaches_client(self):
        import asyncio

        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager.bind_loop(asyncio.get_running_loop())
        ws = MagicMock()
        ws.send_text = AsyncMock()
        manager._connections.append(ws)

        await asyncio.get_running_loop().run_in_executor(None, manager.broadcast_sync, {"type": "x"})
        for _ in range(50):
            if ws.send_text.await_count:
                break
            await asyncio.sleep(0.01)

        ws.send_text.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_from_loop_thread_reaches_client(self):
        import asyncio

        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        ws = MagicMock()
        ws.send_text = AsyncMock()
        manager._connections.append(ws)

        manager.broadcast_sync({"type": "y"})
        await asyncio.sleep(0.01)

        ws.send_text.assert_awaited_once()

    def test_without_bound_loop_is_a_noop(self):
        from app.services.websocket_manager import WebSocketManager

        manager = WebSocketManager()
        manager._connections.append(MagicMock())
        manager.broadcast_sync({"type": "z"})  # no debe lanzar
