"""PR-42: la autenticación del WebSocket debe rechazar usuarios desactivados o inexistentes,
aunque el token siga vigente, y usar el rol de la BD (no el del claim)."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core import ws_auth
from app.core.auth import create_access_token


def _ws(token: str | None):
    ws = MagicMock()
    ws.query_params = {"token": token} if token else {}
    ws.close = AsyncMock()
    return ws


def _user(**kw):
    base = dict(id=7, username="ana", role="analyst", is_active=True)
    base.update(kw)
    return SimpleNamespace(**base)


def _token(role="analyst"):
    return create_access_token(SimpleNamespace(id=7, username="ana", role=role))


@pytest.mark.asyncio
async def test_active_user_is_accepted_with_db_role():
    ws = _ws(_token(role="viewer"))  # el claim dice viewer, la BD dice analyst
    with patch.object(ws_auth, "_load_active_user", return_value=_user(role="analyst")):
        user = await ws_auth.authenticate_ws(ws)
    assert user is not None
    assert user.role == "analyst"
    ws.close.assert_not_awaited()


@pytest.mark.asyncio
async def test_deactivated_user_is_rejected_even_with_valid_token():
    ws = _ws(_token())
    with patch.object(ws_auth, "_load_active_user", return_value=None):
        user = await ws_auth.authenticate_ws(ws)
    assert user is None
    ws.close.assert_awaited_once()
    assert ws.close.await_args.kwargs["code"] == 4001


@pytest.mark.asyncio
async def test_missing_token_is_rejected():
    ws = _ws(None)
    assert await ws_auth.authenticate_ws(ws) is None
    ws.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_refresh_token_is_rejected():
    ws = _ws(create_access_token(SimpleNamespace(id=7, username="ana", role="analyst"), token_type="refresh"))
    with patch.object(ws_auth, "_load_active_user", return_value=_user()) as load:
        assert await ws_auth.authenticate_ws(ws) is None
    load.assert_not_called()
