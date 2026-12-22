import time
import logging
from collections import defaultdict
from typing import Optional

import redis
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.core.config import settings

logger = logging.getLogger(__name__)

# Tiempo sin reintentar Redis tras un fallo (evita pagar el timeout en cada petición).
REDIS_RETRY_SECONDS = 30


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

    def reset(self, key: str) -> None:
        self._buckets.pop(key, None)


class RedisRateLimiter:
    """Limitador distribuido en Redis con respaldo en memoria.

    Si Redis no responde, el límite **no se abre**: se aplica el limitador en
    memoria del proceso (PR-12). Tras un fallo se espera `REDIS_RETRY_SECONDS`
    antes de volver a intentar Redis.
    """

    _client: Optional[redis.Redis] = None
    _retry_at: float = 0.0
    _fallback = InMemoryRateLimiter()

    @classmethod
    def _get_client(cls) -> Optional[redis.Redis]:
        if cls._client is not None:
            return cls._client
        if time.time() < cls._retry_at:
            return None
        try:
            client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
            )
            client.ping()
        except Exception as e:
            logger.warning("Redis no disponible para rate limiter, se usa memoria local: %s", e)
            cls._retry_at = time.time() + REDIS_RETRY_SECONDS
            return None
        # Solo se guarda el cliente si el ping fue correcto (antes se guardaba roto).
        cls._client = client
        return client

    @classmethod
    def _mark_broken(cls, error: Exception) -> None:
        logger.warning("Redis rate limiter con error, se usa memoria local: %s", error)
        cls._client = None
        cls._retry_at = time.time() + REDIS_RETRY_SECONDS

    @staticmethod
    def _window_key(key: str, window_seconds: int) -> str:
        return f"rl:{key}:{int(time.time()) // window_seconds}"

    def check(self, key: str, max_requests: int, window_seconds: int) -> bool:
        client = self._get_client()
        if client is None:
            return self._fallback.check(key, max_requests, window_seconds)
        window_key = self._window_key(key, window_seconds)
        try:
            count = client.incr(window_key)
            if count == 1:
                client.expire(window_key, window_seconds + 1)
            return count <= max_requests
        except Exception as e:
            self._mark_broken(e)
            return self._fallback.check(key, max_requests, window_seconds)

    def get_remaining(self, key: str, max_requests: int, window_seconds: int) -> int:
        client = self._get_client()
        if client is None:
            return self._fallback.get_remaining(key, max_requests, window_seconds)
        try:
            count = int(client.get(self._window_key(key, window_seconds)) or 0)
            return max(0, max_requests - count)
        except Exception as e:
            self._mark_broken(e)
            return self._fallback.get_remaining(key, max_requests, window_seconds)

    def record_failure(self, key: str, window_seconds: int) -> None:
        """Cuenta un fallo en una ventana que empieza en el PRIMER fallo (PR-56).

        Con la ventana alineada al reloj, tres fallos a las 11:14:45 se olvidaban a las 11:15:00
        y un login correcto a las 11:15:48 entraba. Aquí el bloqueo dura `window_seconds` desde el primer fallo.
        """
        client = self._get_client()
        if client is not None:
            try:
                count = client.incr(self._failure_key(key))
                if count == 1:
                    client.expire(self._failure_key(key), window_seconds)
                return
            except Exception as e:
                self._mark_broken(e)
        self._fallback.check(key, 10**9, window_seconds)

    def failures_in_window(self, key: str, window_seconds: int) -> int:
        client = self._get_client()
        if client is not None:
            try:
                return int(client.get(self._failure_key(key)) or 0)
            except Exception as e:
                self._mark_broken(e)
        bucket = self._fallback._buckets.get(key, [])
        cutoff = time.time() - window_seconds
        return sum(1 for t in bucket if t >= cutoff)

    def reset_failures(self, key: str) -> None:
        client = self._get_client()
        if client is not None:
            try:
                client.delete(self._failure_key(key))
            except Exception as e:
                self._mark_broken(e)
        self._fallback.reset(key)

    @staticmethod
    def _failure_key(key: str) -> str:
        return f"rlf:{key}"

    def reset(self, key: str, window_seconds: int) -> None:
        client = self._get_client()
        if client is not None:
            try:
                client.delete(self._window_key(key, window_seconds))
                return
            except Exception as e:
                self._mark_broken(e)
        self._fallback.reset(key)


rate_limiter = RedisRateLimiter()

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


# Sondas de orquestación (Docker, balanceador): baratas y no deben consumir el cupo de los usuarios.
UNLIMITED_PATHS = ("/health/live", "/health/ready")

# Cupos por usuario autenticado. Antes todo iba por IP: detrás de un NAT institucional los analistas
# compartían 60 peticiones/min, y los 429 dejaban pantallas vacías o cerraban la sesión (PR-54).
AUTHENTICATED_LIMITS: dict[str, tuple[int, int]] = {
    "default": (120, 60),
    "external_data": (60, 60),
}


def _rate_subject(request: Request) -> tuple[str, bool]:
    """Sujeto del cupo: ``user:<sub>`` con un access token válido; si no, la IP del cliente."""
    auth = request.headers.get("authorization", "")
    if auth[:7].lower() == "bearer ":
        from app.core.auth import decode_token  # import diferido: auth carga modelos y BD

        try:
            payload = decode_token(auth[7:].strip())
        except Exception:
            payload = None
        if payload and payload.get("type") == "access" and payload.get("sub"):
            return f"user:{payload['sub']}", True
    return (request.client.host if request.client else "unknown"), False


async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path

    if not settings.RATE_LIMIT_ENABLED or path.startswith("/metrics") or path in UNLIMITED_PATHS:
        # Prometheus y sondas de salud: sin rate limiting.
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

    subject, authenticated = _rate_subject(request)
    max_req, window = RATE_LIMITS.get(limit, RATE_LIMITS["default"])
    if authenticated and limit in AUTHENTICATED_LIMITS:
        max_req, window = AUTHENTICATED_LIMITS[limit]
    key = f"mw:{limit}:{subject}"

    # Redis es síncrono: se ejecuta en el pool de hilos para no bloquear el loop (PR-70).
    if not await run_in_threadpool(rate_limiter.check, key, max_req, window):
        return JSONResponse(
            status_code=429,
            content={"detail": "Demasiadas solicitudes. Intente nuevamente más tarde."},
            headers={"Retry-After": str(window)},
        )

    return await call_next(request)


def _login_failed_key(username: str, client_ip: str) -> str:
    return f"login_failed:{username}:{client_ip}"


def check_login_failed_limit(username: str, client_ip: str) -> bool:
    """Devuelve True si el intento puede continuar, False si la combinación usuario/IP está bloqueada.

    Solo **lee** el contador: no lo incrementa. Antes cada intento (también los
    correctos) sumaba al contador, y además se contaba de nuevo al registrar el fallo (PR-13).
    """
    max_req, window = RATE_LIMITS["login_failed"]
    return rate_limiter.failures_in_window(_login_failed_key(username, client_ip), window) < max_req


def record_login_failure(username: str, client_ip: str):
    """Registra un intento fallido (único incremento del contador de fallos)."""
    _, window = RATE_LIMITS["login_failed"]
    rate_limiter.record_failure(_login_failed_key(username, client_ip), window)


def reset_login_failures(username: str, client_ip: str):
    """Limpia el contador tras un login correcto."""
    rate_limiter.reset_failures(_login_failed_key(username, client_ip))
