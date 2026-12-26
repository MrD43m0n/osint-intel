"""Límite de peticiones HTTP activas por proceso (PR-81).

Una ráfaga de peticiones que tardan en la base de datos agotaba el pool de conexiones y bloqueaba el
proceso unos 30 s. Con un semáforo por debajo del tamaño del pool, las peticiones extra esperan
su turno; si no lo consiguen en `wait_seconds`, reciben 503 con Retry-After.

Los WebSocket y el liveness quedan fuera: un WebSocket abierto ocuparía una plaza indefinidamente.
"""
import asyncio

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

EXEMPT_PATHS = frozenset({"/health/live"})


class ConcurrencyLimitMiddleware:
    def __init__(self, app: ASGIApp, limit: int = 25, wait_seconds: float = 10.0) -> None:
        self.app = app
        self.wait_seconds = wait_seconds
        self._slots = asyncio.Semaphore(limit)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in EXEMPT_PATHS:
            await self.app(scope, receive, send)
            return
        try:
            await asyncio.wait_for(self._slots.acquire(), self.wait_seconds)
        except TimeoutError:
            response = JSONResponse(
                {"detail": "Servidor ocupado, reintente en unos segundos"},
                status_code=503,
                headers={"Retry-After": "5"},
            )
            await response(scope, receive, send)
            return
        try:
            await self.app(scope, receive, send)
        finally:
            self._slots.release()
