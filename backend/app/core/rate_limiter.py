import time
import logging
from collections import defaultdict
from typing import Optional

import redis
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse

from app.core.config import settings

logger = logging.getLogger(__name__)


class InMemoryRateLimiter:
    def __init__(self):
        self._buckets: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, max_requests: int, window_seconds: int) -> bool:
        now = time.time()
        bucket = self._buckets[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.pop(0)
        if len(bucket) >= max_requests:
            return False
        bucket.append(now)
        return True

    def get_remaining(self, key: str, max_requests: int, window_seconds: int) -> int:
        now = time.time()
        bucket = self._buckets[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.pop(0)
        return max(0, max_requests - len(bucket))


class RedisRateLimiter:
    _client: Optional[redis.Redis] = None

    @classmethod
    def _get_client(cls) -> Optional[redis.Redis]:
        if cls._client is None:
            try:
                cls._client = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
                cls._client.ping()
            except Exception as e:
                logger.warning("Redis unavailable for rate limiter: %s", e)
                return None
        return cls._client

    def check(self, key: str, max_requests: int, window_seconds: int) -> bool:
        client = self._get_client()
        if client is None:
            return True
        now = int(time.time())
        window_key = f"rl:{key}:{now // window_seconds}"
        try:
            count = client.incr(window_key)
            if count == 1:
                client.expire(window_key, window_seconds + 1)
            return count <= max_requests
        except Exception as e:
            logger.warning("Rate limiter Redis error: %s", e)
            return True

    def get_remaining(self, key: str, max_requests: int, window_seconds: int) -> int:
        client = self._get_client()
        if client is None:
            return max_requests
        now = int(time.time())
        window_key = f"rl:{key}:{now // window_seconds}"
        try:
            count = int(client.get(window_key) or 0)
            return max(0, max_requests - count)
        except Exception as e:
            logger.warning("Rate limiter Redis get_remaining error: %s", e)
            return max_requests


def _get_limiter():
    try:
        rl = RedisRateLimiter()
        rl._get_client()
        return rl
    except Exception:
        return InMemoryRateLimiter()


rate_limiter = _get_limiter()

RATE_LIMITS: dict[str, tuple[int, int]] = {
    "login": (5, 60),
    "login_failed": (3, 900),
    "register": (2, 600),
    "password_change": (3, 300),
    "public": (30, 60),
    "ingest": (5, 60),
    "scrape": (3, 60),
    "external_data": (20, 60),
    "default": (60, 60),
}


def rate_limit(limit_name: str = "default", key_func: Optional[callable] = None):
    max_req, window = RATE_LIMITS.get(limit_name, RATE_LIMITS["default"])

    def _rate_limit_dependency(request: Request):
        if key_func:
            key = f"{limit_name}:{key_func(request)}"
        else:
            client_ip = request.client.host if request.client else "unknown"
            key = f"{limit_name}:{client_ip}"

        if not rate_limiter.check(key, max_req, window):
            raise HTTPException(
                status_code=429,
                detail="Demasiadas solicitudes. Intente nuevamente más tarde.",
                headers={"Retry-After": str(window)},
            )
        return True

    return _rate_limit_dependency


EXTERNAL_DATA_PREFIXES = (
    "/datacrim/", "/bomberos/", "/sismos/", "/cnat/",
    "/sutran/", "/noticias/", "/militares/",
)

# Rutas exentas del limite global. /tiles/ va acá porque una sola vista de
# mapa pide 16-30 tiles y el usuario no puede hacer nada al respecto; ademas
# se sirven desde el cache en disco, no tocan la base de datos. Sin esta
# exencion el mapa devolvia 429 a los ~60 requests por minuto y los distritos
# aparecian en blanco.
EXEMPT_PREFIXES = ("/tiles/",)


async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path

    if any(path.startswith(p) for p in EXEMPT_PREFIXES):
        return await call_next(request)

    if path.startswith("/auth/login"):
        limit = "login"
    elif path.startswith("/auth/register"):
        limit = "register"
    elif path.startswith("/auth/me/password") or path.startswith("/auth/change-password"):
        limit = "password_change"
    elif path.startswith("/raw-items/ingest"):
        limit = "ingest"
    elif path.startswith("/docs") or path.startswith("/openapi") or path.startswith("/redoc"):
        limit = "public"
    elif any(path.startswith(p) for p in EXTERNAL_DATA_PREFIXES):
        limit = "external_data"
    else:
        limit = "default"

    max_req, window = RATE_LIMITS.get(limit, RATE_LIMITS["default"])
    client_ip = request.client.host if request.client else "unknown"
    key = f"mw:{limit}:{client_ip}"

    if not rate_limiter.check(key, max_req, window):
        return JSONResponse(
            status_code=429,
            content={"detail": "Demasiadas solicitudes. Intente nuevamente más tarde."},
            headers={"Retry-After": str(window)},
        )

    return await call_next(request)


def check_login_failed_limit(username: str, client_ip: str) -> bool:
    """Check if a failed login attempt should be blocked (brute force protection).

    Returns True if the attempt is allowed, False if blocked.
    """
    max_req, window = RATE_LIMITS["login_failed"]
    key = f"login_failed:{username}:{client_ip}"
    return rate_limiter.check(key, max_req, window)


def record_login_failure(username: str, client_ip: str):
    """Record a failed login attempt for brute force tracking."""
    max_req, window = RATE_LIMITS["login_failed"]
    key = f"login_failed:{username}:{client_ip}"
    rate_limiter.check(key, max_req, window)
