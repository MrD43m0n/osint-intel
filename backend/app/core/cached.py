import functools
import hashlib
import inspect
import json
from typing import Callable, Optional

from fastapi.encoders import jsonable_encoder

from app.core.redis_config import REDIS_URL

REDIS_CLIENT = None


def _get_client():
    global REDIS_CLIENT
    if REDIS_CLIENT is None:
        import redis as _redis
        REDIS_CLIENT = _redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return REDIS_CLIENT


class cached:
    """Decorador: cachea respuesta de endpoint en Redis con TTL.

    Uso:
        @cached(ttl=60)
        @router.get("/kpis")
        def get_kpis(...):
            ...

        @cached(ttl=60)
        @router.get("/async-kpis")
        async def get_async_kpis(...):
            ...

    La key se genera a partir del nombre del módulo + función + argumentos.
    Soporta tanto funciones síncronas como asíncronas.
    """

    def __init__(self, ttl: int = 60, key_prefix: Optional[str] = None):
        self.ttl = ttl
        self.key_prefix = key_prefix

    def _make_key(self, func: Callable, args, kwargs) -> str:
        parts = [func.__module__, func.__qualname__]
        if self.key_prefix:
            parts.insert(0, self.key_prefix)
        # La sesión de BD (`db`) no identifica la respuesta y no es serializable: se excluye (PR-31).
        key_kwargs = {k: v for k, v in kwargs.items() if k != "db"}
        raw = json.dumps([str(a) for a in args], sort_keys=True) + json.dumps(key_kwargs, sort_keys=True, default=str)
        h = hashlib.sha256(raw.encode()).hexdigest()[:16]
        parts.append(h)
        return "cache:" + ":".join(parts)

    def __call__(self, func: Callable):
        is_async = inspect.iscoroutinefunction(func)

        if is_async:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                key = self._make_key(func, args, kwargs)
                client = _get_client()
                try:
                    cached_val = client.get(key)
                    if cached_val is not None:
                        return json.loads(cached_val)
                except Exception:
                    pass

                result = await func(*args, **kwargs)

                try:
                    client.setex(key, self.ttl, json.dumps(jsonable_encoder(result)))
                except Exception:
                    pass

                return result
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                key = self._make_key(func, args, kwargs)
                client = _get_client()
                try:
                    cached_val = client.get(key)
                    if cached_val is not None:
                        return json.loads(cached_val)
                except Exception:
                    pass

                result = func(*args, **kwargs)

                try:
                    client.setex(key, self.ttl, json.dumps(jsonable_encoder(result)))
                except Exception:
                    pass

                return result
            return sync_wrapper
