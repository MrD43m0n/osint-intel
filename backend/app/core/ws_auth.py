"""WebSocket authentication with role verification.

Provides a single `authenticate_ws` function that validates JWT tokens
from query parameters and optionally enforces role-based access control.
"""
import logging
from dataclasses import dataclass
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect

from app.core.auth import decode_token, ROLE_HIERARCHY

logger = logging.getLogger(__name__)


@dataclass
class WsUser:
    id: int
    username: str
    role: str


async def authenticate_ws(
    websocket: WebSocket,
    required_roles: Optional[list[str]] = None,
) -> Optional[WsUser]:
    """Authenticate a WebSocket connection via query param token.

    Args:
        websocket: The WebSocket connection to authenticate.
        required_roles: Optional list of roles that are allowed.
                        If None, any authenticated user is accepted.

    Returns:
        WsUser if authenticated, None otherwise (connection already closed).
    """
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Token requerido")
        return None

    try:
        payload = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Token inválido o expirado")
        return None

    if payload.get("type") != "access":
        await websocket.close(code=4001, reason="Tipo de token inválido")
        return None

    user = WsUser(
        id=int(payload.get("sub", 0)),
        username=payload.get("username", "unknown"),
        role=payload.get("role", "viewer"),
    )

    if required_roles:
        user_level = ROLE_HIERARCHY.get(user.role, 0)
        min_level = min(ROLE_HIERARCHY.get(r, 0) for r in required_roles)
        if user_level < min_level:
            await websocket.close(code=4003, reason="Permisos insuficientes")
            logger.warning(
                "WebSocket auth denied: user=%s role=%s required=%s",
                user.username, user.role, required_roles,
            )
            return None

    return user
