import functools
import hashlib
import json
from typing import Callable, Optional

from app.core.redis_config import REDIS_URL

REDIS_CLIENT = None


def _get_client():
    global REDIS_CLIENT
    if REDIS_CLIENT is None:
        import redis as _redis
        REDIS_CLIENT = _redis.from_url(REDIS_URL, decode_responses=True)
    return REDIS_CLIENT


class cached:
    """Decorador: cachea respuesta de endpoint en Redis con TTL.

    Uso:
        @cached(ttl=60)
        @router.get("/kpis")
        def get_kpis(...):
            ...

    La key se genera a partir del nombre del módulo + función + argumentos.
    """

    def __init__(self, ttl: int = 60, key_prefix: Optional[str] = None):
        self.ttl = ttl
        self.key_prefix = key_prefix

    def _make_key(self, func: Callable, args, kwargs) -> str:
        parts = [func.__module__, func.__qualname__]
        if self.key_prefix:
            parts.insert(0, self.key_prefix)
        raw = json.dumps([str(a) for a in args], sort_keys=True) + json.dumps(kwargs, sort_keys=True)
        h = hashlib.sha256(raw.encode()).hexdigest()[:16]
        parts.append(h)
        return "cache:" + ":".join(parts)

    def __call__(self, func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = self._make_key(func, args, kwargs)
            client = _get_client()
            try:
                cached_val = client.get(key)
                if cached_val is not None:
                    return json.loads(cached_val)
            except Exception:
                pass  # cache miss o redis caido → ejecutar funcion

            result = func(*args, **kwargs)

            try:
                client.setex(key, self.ttl, json.dumps(result, default=str))
            except Exception:
                pass

            return result

        return wrapper
