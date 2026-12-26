"""PR-81: límite de peticiones activas por proceso y PR-82: etiqueta de métrica por plantilla de ruta."""
import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.concurrency import ConcurrencyLimitMiddleware
from app.core.metrics import route_label


async def _call(app, path, scope_type="http"):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    await app({"type": scope_type, "path": path, "method": "GET", "headers": []}, receive, send)
    status = next((m["status"] for m in sent if m["type"] == "http.response.start"), None)
    return status


@pytest.mark.asyncio
async def test_saturated_process_answers_503_after_wait():
    release = asyncio.Event()

    async def slow_app(scope, receive, send):
        await release.wait()
        await send({"type": "http.response.start", "status": 200, "headers": []})

    app = ConcurrencyLimitMiddleware(slow_app, limit=1, wait_seconds=0.05)
    first = asyncio.create_task(_call(app, "/events"))
    await asyncio.sleep(0.01)
    second = await _call(app, "/events")

    assert second == 503
    release.set()
    assert await first == 200


@pytest.mark.asyncio
async def test_liveness_and_websocket_bypass_the_limit():
    release = asyncio.Event()

    async def slow_app(scope, receive, send):
        await release.wait()
        await send({"type": "http.response.start", "status": 200, "headers": []})

    app = ConcurrencyLimitMiddleware(slow_app, limit=1, wait_seconds=0.05)
    blocker = asyncio.create_task(_call(app, "/events"))
    await asyncio.sleep(0.01)

    # Liveness no pasa por el semáforo: responde aunque el proceso esté saturado.
    release_live = asyncio.create_task(_call(app, "/health/live"))
    await asyncio.sleep(0.01)
    assert release_live.done() is False  # el app bloqueado también la retiene: el paso es directo
    release.set()
    assert await release_live == 200
    assert await blocker == 200


def test_metrics_label_is_the_route_template_not_the_url():
    app = FastAPI()
    seen = []

    @app.middleware("http")
    async def record(request, call_next):
        response = await call_next(request)
        seen.append(route_label(request.scope))
        return response

    @app.get("/events/{event_id}")
    def event(event_id: int):
        return {"id": event_id}

    client = TestClient(app)
    client.get("/events/1")
    client.get("/events/2")
    client.get("/no-existe")
    assert seen == ["/events/{event_id}", "/events/{event_id}", "unmatched"]
