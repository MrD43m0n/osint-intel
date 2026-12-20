"""WebSocket authentication with role verification.

Provides a single `authenticate_ws` function that validates JWT tokens
from query parameters and optionally enforces role-based access control.
"""
import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

from fastapi import WebSocket

from app.core.auth import decode_token, ROLE_HIERARCHY
from app.core.database import SessionLocal
from app.models.user import User

logger = logging.getLogger(__name__)


@dataclass
class WsUser:
    id: int
    username: str
    role: str


def _load_active_user(user_id: int) -> Optional[User]:
    """Devuelve el usuario activo con ese id, o None si no existe o está desactivado."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None or not user.is_active:
            return None
        # Desacoplar del session antes de cerrar para leer sus atributos fuera de él.
        db.expunge(user)
        return user
    finally:
        db.close()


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

    user_id = int(payload.get("sub", 0))
    # El token puede seguir vigente aunque el usuario haya sido desactivado o cambiado de rol:
    # se consulta la BD (como get_current_user en HTTP) en vez de confiar en los claims.
    db_user = await asyncio.to_thread(_load_active_user, user_id)
    if db_user is None:
        await websocket.close(code=4001, reason="Usuario inactivo o inexistente")
        return None

    user = WsUser(
        id=user_id,
        username=db_user.username,
        role=db_user.role,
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
