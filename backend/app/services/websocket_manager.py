import asyncio
from fastapi import WebSocket
from typing import List
import json


# Intervalo del ping de keepalive. Debe ser menor que el proxy_read_timeout de nginx (60 s por
# defecto): con conexiones sin eventos, nginx cortaba cada WebSocket al cumplirse ese tiempo (PR-25).
WS_HEARTBEAT_SECONDS = 25


async def heartbeat(websocket: WebSocket, interval: float = WS_HEARTBEAT_SECONDS) -> None:
    """Envía ``{"type": "ping"}`` cada ``interval`` segundos hasta que la conexión falle o se cancele."""
    try:
        while True:
            await asyncio.sleep(interval)
            await websocket.send_json({"type": "ping"})
    except asyncio.CancelledError:
        raise
    except Exception:
        return


class WebSocketManager:
    def __init__(self):
        self._connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self._connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self._connections:
            self._connections.remove(websocket)

    async def broadcast(self, message: dict):
        payload = json.dumps(message, default=str)
        stale = []
        for conn in self._connections:
            try:
                await conn.send_text(payload)
            except Exception:
                stale.append(conn)
        for conn in stale:
            self.disconnect(conn)

    def broadcast_sync(self, message: dict):
        """Synchronous broadcast safe to call from threads or sync code."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        if loop.is_running():
            asyncio.run_coroutine_threadsafe(self.broadcast(message), loop)


ws_manager = WebSocketManager()
