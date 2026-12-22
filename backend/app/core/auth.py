import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from app.utils.time_utils import utcnow
from typing import Optional
import bcrypt as _bcrypt
from fastapi import Depends, HTTPException, Request, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.logging_config import request_id_var
from app.models.user import User
from app.models.audit_log import AuditLog

security = HTTPBearer(auto_error=False)

ROLE_HIERARCHY = {"admin": 3, "analyst": 2, "viewer": 1}

logger = logging.getLogger(__name__)

_jwt_secret_cache: str | None = None

def get_jwt_secret() -> str:
    global _jwt_secret_cache
    if _jwt_secret_cache is not None:
        return _jwt_secret_cache
    secret = settings.JWT_SECRET
    if not secret:
        secret = secrets.token_hex(32)
        logger.warning("JWT_SECRET not configured. Using auto-generated random key (will change on restart). Set JWT_SECRET in .env for production.")
    _jwt_secret_cache = secret
    return secret

def hash_password(password: str) -> str:
    return _bcrypt.hashpw(password.encode(), _bcrypt.gensalt()).decode()

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False

def credential_fingerprint(user: User) -> str:
    """Huella del hash de contraseña vigente. Va en el token: al cambiar la contraseña cambia
    y los tokens anteriores dejan de valer (PR-10), sin tabla ni migración nueva."""
    return hashlib.sha256(str(getattr(user, "hashed_password", "") or "").encode()).hexdigest()[:24]


def token_matches_credentials(payload: dict, user: User) -> bool:
    return hmac.compare_digest(str(payload.get("pwd", "")), credential_fingerprint(user))


def create_access_token(
    user: User,
    expires_delta: Optional[timedelta] = None,
    token_type: str = "access",
) -> str:
    secret = get_jwt_secret()
    expire = utcnow() + (expires_delta or timedelta(hours=settings.JWT_EXPIRATION_HOURS))
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "type": token_type,
        "exp": expire,
        "pwd": credential_fingerprint(user),
    }
    return jwt.encode(payload, secret, algorithm=settings.JWT_ALGORITHM)

def create_refresh_token(user: User) -> str:
    return create_access_token(
        user,
        expires_delta=timedelta(hours=settings.REFRESH_TOKEN_EXPIRATION_HOURS),
        token_type="refresh",
    )

def decode_token(token: str) -> dict:
    secret = get_jwt_secret()
    try:
        return jwt.decode(token, secret, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
        )

# Síncrona a propósito (PR-70): usa la sesión de SQLAlchemy; FastAPI la ejecuta en el pool de
# hilos y no bloquea el loop de eventos.
def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    x_api_key: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> User:
    if credentials:
        payload = decode_token(credentials.credentials)
        # Un refresh token no es una credencial de acceso: solo sirve en /auth/refresh.
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Tipo de token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user = db.query(User).filter(User.id == int(payload["sub"])).first()
        if user and user.is_active and token_matches_credentials(payload, user):
            return user
    # Comparación en tiempo constante (no revela la clave por tiempo de respuesta).
    if settings.API_KEY and x_api_key and hmac.compare_digest(x_api_key, settings.API_KEY):
        admin = db.query(User).filter(User.role == "admin").first()
        if admin:
            return admin
        return User(id=0, username="api_key_user", role="admin", email="", hashed_password="")
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No autenticado",
        headers={"WWW-Authenticate": "Bearer"},
    )

def require_role(*roles: str):
    async def role_checker(current_user: User = Depends(get_current_user)):
        user_level = ROLE_HIERARCHY.get(current_user.role, 0)
        min_level = min(ROLE_HIERARCHY.get(r, 0) for r in roles)
        if user_level < min_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere rol: {', '.join(roles)}",
            )
        return current_user
    return role_checker

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def require_write_role(min_role: str = "analyst"):
    """Dependencia para `APIRouter(dependencies=[...])`.

    Autentica siempre (como `get_current_user`) y exige `min_role` solo en métodos
    que escriben (POST/PUT/PATCH/DELETE). Así un router entero queda protegido sin
    tocar cada endpoint: los `viewer` pueden leer pero no modificar.
    """
    async def write_role_checker(
        request: Request,
        current_user: User = Depends(get_current_user),
    ) -> User:
        if request.method in SAFE_METHODS:
            return current_user
        if ROLE_HIERARCHY.get(current_user.role, 0) < ROLE_HIERARCHY[min_role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere rol: {min_role}",
            )
        return current_user
    return write_role_checker


def log_audit(
    db: Session,
    user: Optional[User],
    action: str,
    resource: str = None,
    detail: str = None,
    ip: str = None,
    correlation_id: str = None,
    outcome: str = "success",
):
    if correlation_id is None:
        correlation_id = request_id_var.get() or None
    log = AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else None,
        action=action,
        resource=resource,
        detail=detail,
        ip_address=ip,
        correlation_id=correlation_id,
        outcome=outcome,
    )
    db.add(log)
    db.commit()
