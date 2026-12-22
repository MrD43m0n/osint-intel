import asyncio
import json
import logging
import threading
import time
from fastapi import WebSocket
from typing import List, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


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
        # Loop principal de la app. broadcast_sync lo necesita porque se llama desde hilos
        # (threadpool de rutas `def`, consumidores Kafka) que no tienen loop propio (PR-50).
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self._loop = asyncio.get_running_loop()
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
        """Difunde desde código síncrono: el hilo del loop o cualquier otro hilo.

        Antes salía sin enviar si el hilo llamador no tenía loop en ejecución, que es el caso de
        todos los llamadores reales, así que ningún evento llegaba a los clientes (PR-50).
        """
        if settings.WS_RELAY_PUBLISH:
            # Worker: no tiene clientes; el evento va a la API por Redis (PR-32).
            _publish_to_relay(message)
            return
        if not self._connections:
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is not None:
            running.create_task(self.broadcast(message))
            return
        loop = self._loop
        if loop is None or loop.is_closed() or not loop.is_running():
            return
        asyncio.run_coroutine_threadsafe(self.broadcast(message), loop)


ws_manager = WebSocketManager()

_relay_client = None
_relay_lock = threading.Lock()


def _publish_to_relay(message: dict) -> None:
    """Publica un evento en el canal de Redis. Nunca lanza: un fallo no debe parar el pipeline."""
    global _relay_client
    try:
        import redis
        with _relay_lock:
            if _relay_client is None:
                _relay_client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
            client = _relay_client
        client.publish(settings.WS_RELAY_CHANNEL, json.dumps(message, default=str))
    except Exception as e:
        with _relay_lock:
            _relay_client = None
        logger.warning("No se pudo publicar evento WebSocket en Redis: %s", e)


def start_ws_relay_subscriber() -> threading.Thread:
    """API: recibe los eventos del worker por Redis y los difunde a sus clientes locales."""

    def run() -> None:
        import redis
        while True:
            try:
                client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
                pubsub = client.pubsub(ignore_subscribe_messages=True)
                pubsub.subscribe(settings.WS_RELAY_CHANNEL)
                for msg in pubsub.listen():
                    if msg.get("type") == "message":
                        ws_manager.broadcast_sync(json.loads(msg["data"]))
            except Exception as e:
                logger.warning("Relay WebSocket desconectado, reintentando: %s", e)
                time.sleep(2)

    thread = threading.Thread(target=run, name="ws-relay", daemon=True)
    thread.start()
    return thread
