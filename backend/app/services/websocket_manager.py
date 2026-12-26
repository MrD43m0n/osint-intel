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
        """Emite un evento desde código síncrono (hilos del threadpool, consumidores, loop).

        Con relay (WS_RELAY_PUBLISH en el worker, WS_RELAY_SUBSCRIBE en la API) el evento va a Redis y
        el suscriptor de cada proceso lo reparte a sus clientes: cada cliente lo recibe una sola vez
        (PR-76). Si Redis no responde, se difunde solo a los clientes de este proceso para no perderlo.
        """
        if (settings.WS_RELAY_PUBLISH or settings.WS_RELAY_SUBSCRIBE) and _publish_to_relay(message):
            return
        self.broadcast_local_sync(message)

    def broadcast_local_sync(self, message: dict):
        """Difunde solo a los clientes de este proceso. Lo usa el suscriptor del relay: volver a
        publicar ahí crearía un bucle."""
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


def _publish_to_relay(message: dict) -> bool:
    """Publica un evento en el canal de Redis. Devuelve False si no pudo; nunca lanza."""
    global _relay_client
    try:
        import redis
        with _relay_lock:
            if _relay_client is None:
                _relay_client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
            client = _relay_client
        client.publish(settings.WS_RELAY_CHANNEL, json.dumps(message, default=str))
        return True
    except Exception as e:
        with _relay_lock:
            _relay_client = None
        logger.warning("No se pudo publicar evento WebSocket en Redis: %s", e)
        return False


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
                        ws_manager.broadcast_local_sync(json.loads(msg["data"]))
            except Exception as e:
                logger.warning("Relay WebSocket desconectado, reintentando: %s", e)
                time.sleep(2)

    thread = threading.Thread(target=run, name="ws-relay", daemon=True)
    thread.start()
    return thread
