"""Caché con TTL para las fuentes OSINT externas (scraping / APIs públicas).

Problema que resuelve: cada petición a ``/sismos``, ``/bomberos``, ``/militares``... raspaba en
vivo la fuente externa (2-10 s) y encima hacía ``upsert_event`` fila por fila en BD. Aquí se
cachea la respuesta cruda de cada fuente unos minutos.

Características:
- Memoria del proceso + Redis (best-effort). Si Redis cae se sigue con memoria, sin errores.
- **Stale-on-error**: se guarda además una copia "vieja" más duradera. Si la fuente falla (lanza
  excepción) o devuelve vacío, se sirve el último dato bueno en vez de una lista vacía.
- **Single-flight**: peticiones concurrentes idénticas esperan a una sola raspada.
- Cada llamada recibe su propia copia (se guarda JSON), así que mutar el resultado no
  contamina la caché.
- ``changed()`` / ``mark_done()`` permiten a las rutas saltarse el ``upsert_event`` cuando los
  datos son idénticos a los ya persistidos.

Los valores deben ser serializables a JSON (listas/dicts de primitivos).
"""

import functools
import hashlib
import json
import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from app.core.cached import _get_client

logger = logging.getLogger(__name__)

# Frescura acordada: 2 min para sismos/bomberos/tránsito, 5 min para el resto.
TTL_FAST = 120
TTL_SLOW = 300
# Si la fuente devuelve vacío, no se reintenta durante este tiempo (evita esperar el timeout
# de una fuente caída en cada petición).
NEGATIVE_TTL = 20
# La copia "vieja" vive STALE_FACTOR veces el TTL normal.
STALE_FACTOR = 5
# Tope de claves en memoria (las búsquedas libres generan claves nuevas).
MAX_MEM_KEYS = 500
# Tras un fallo de Redis no se vuelve a intentar durante este tiempo.
REDIS_RETRY_SECONDS = 30
# Lock compartido de recarga: cubre el tiempo de un raspado; si el proceso muere, expira solo.
REFRESH_LOCK_SECONDS = 180
_PREFIX = "srccache"

_MISS = object()


class SourceUnavailable(RuntimeError):
    """La fuente falló hace poco y se evita reintentar de inmediato."""

_mem: dict[str, tuple[float, str]] = {}
_mem_lock = threading.Lock()
_key_locks: dict[str, threading.Lock] = {}
_key_locks_guard = threading.Lock()
_redis_down_until = 0.0


def _now() -> float:
    return time.monotonic()


def _clear() -> None:
    """Vacía la caché en memoria (uso en tests)."""
    global _redis_down_until
    with _mem_lock:
        _mem.clear()
    with _key_locks_guard:
        _key_locks.clear()
        _refreshing.clear()
    _redis_down_until = 0.0


def _redis():
    """Cliente Redis, o None si está marcado como caído."""
    global _redis_down_until
    if _now() < _redis_down_until:
        return None
    try:
        return _get_client()
    except Exception:
        _redis_down_until = _now() + REDIS_RETRY_SECONDS
        return None


def _redis_failed() -> None:
    global _redis_down_until
    _redis_down_until = _now() + REDIS_RETRY_SECONDS


def _make_key(namespace: str, key_parts: Any) -> str:
    raw = json.dumps(key_parts, sort_keys=True, default=str)
    return f"{namespace}:{hashlib.sha256(raw.encode()).hexdigest()[:16]}"


def _read(kind: str, key: str) -> Any:
    full = f"{_PREFIX}:{kind}:{key}"
    # Solo se copia el texto bajo el lock; el json.loads (caro con listas grandes) va fuera.
    # Antes se decodificaba dentro: con concurrencia, todas las lecturas se serializaban (PR-18).
    payload = None
    with _mem_lock:
        entry = _mem.get(full)
        if entry is not None:
            if entry[0] > _now():
                payload = entry[1]
            else:
                del _mem[full]
    if payload is not None:
        return json.loads(payload)
    client = _redis()
    if client is not None:
        try:
            payload = client.get(full)
            if payload is not None:
                return json.loads(payload)
        except Exception:
            _redis_failed()
    return _MISS


def _write(kind: str, key: str, value: Any, ttl: int) -> None:
    full = f"{_PREFIX}:{kind}:{key}"
    payload = json.dumps(value, default=str)
    with _mem_lock:
        if len(_mem) >= MAX_MEM_KEYS:
            _prune_locked()
        _mem[full] = (_now() + ttl, payload)
    client = _redis()
    if client is not None:
        try:
            client.setex(full, int(ttl), payload)
        except Exception:
            _redis_failed()


def _prune_locked() -> None:
    now = _now()
    for k in [k for k, (exp, _) in _mem.items() if exp <= now]:
        del _mem[k]
    if len(_mem) >= MAX_MEM_KEYS:
        for k, _ in sorted(_mem.items(), key=lambda kv: kv[1][0])[: MAX_MEM_KEYS // 5]:
            del _mem[k]


def _lock_for(key: str) -> threading.Lock:
    with _key_locks_guard:
        lock = _key_locks.get(key)
        if lock is None:
            lock = _key_locks[key] = threading.Lock()
        return lock


def _is_empty(value: Any) -> bool:
    """Vacío = señal de fuente caída/sin datos (lista/dict/str vacíos, o dict con todo vacío)."""
    if value is None:
        return True
    if isinstance(value, dict):
        return not any(bool(v) for v in value.values())
    if isinstance(value, (list, tuple, str)):
        return len(value) == 0
    return False


# Recargas en segundo plano en curso (una por clave): evita que N peticiones lancen N raspados.
_refreshing: set[str] = set()
_refresh_threads: list[threading.Thread] = []


def _refresh_in_background(namespace: str, key: str, ttl: int, stale_factor: int, loader: Callable[[], Any]) -> None:
    """Recarga la fuente y actualiza la caché. Si falla o vuelve vacía, se conserva el dato viejo."""
    try:
        value = loader()
    except Exception as exc:
        logger.warning("Recarga en segundo plano de '%s' falló: %s", namespace, exc)
        _write("negerr", key, str(exc)[:200], NEGATIVE_TTL)
        return
    finally:
        with _key_locks_guard:
            _refreshing.discard(key)
        _release_shared_refresh(key)
    if _is_empty(value):
        logger.warning("Recarga en segundo plano de '%s' vacía; se conserva el dato viejo", namespace)
        return
    _write("fresh", key, value, ttl)
    _write("stale", key, value, ttl * stale_factor)


def _acquire_shared_refresh(key: str) -> bool:
    """Lock de recarga compartido entre workers (PR-74): una sola recarga por clave a la vez.

    Sin Redis devuelve True y queda solo el conjunto local `_refreshing`.
    """
    client = _redis()
    if client is None:
        return True
    try:
        return bool(client.set(f"{_PREFIX}:refreshlock:{key}", "1", nx=True, ex=REFRESH_LOCK_SECONDS))
    except Exception:
        _redis_failed()
        return True


def _release_shared_refresh(key: str) -> None:
    client = _redis()
    if client is None:
        return
    try:
        client.delete(f"{_PREFIX}:refreshlock:{key}")
    except Exception:
        _redis_failed()


def _start_background_refresh(namespace: str, key: str, ttl: int, stale_factor: int, loader: Callable[[], Any]) -> None:
    with _key_locks_guard:
        if key in _refreshing:
            return
        _refreshing.add(key)
    if not _acquire_shared_refresh(key):
        with _key_locks_guard:
            _refreshing.discard(key)
        return
    thread = threading.Thread(
        target=_refresh_in_background,
        args=(namespace, key, ttl, stale_factor, loader),
        name=f"srccache-refresh-{namespace}",
        daemon=True,
    )
    _refresh_threads.append(thread)
    thread.start()


def wait_refreshes(timeout: float = 10.0) -> None:
    """Espera a las recargas en segundo plano pendientes (uso en tests)."""
    while _refresh_threads:
        thread = _refresh_threads.pop()
        thread.join(timeout)


def get_or_fetch(
    namespace: str,
    key_parts: Any,
    ttl: int,
    loader: Callable[[], Any],
    stale_factor: int = STALE_FACTOR,
) -> tuple[Any, bool]:
    """Devuelve ``(valor, fresh)``; ``fresh`` es True solo si se llamó realmente a la fuente."""
    key = _make_key(namespace, key_parts)

    hit = _read("fresh", key)
    if hit is not _MISS:
        return hit, False

    with _lock_for(key):
        # Otro hilo pudo haber rellenado la caché mientras esperábamos el lock.
        hit = _read("fresh", key)
        if hit is not _MISS:
            return hit, False

        stale = _read("stale", key)
        negative = _read("neg", key)
        if negative is not _MISS:
            return (stale if stale is not _MISS else negative), False

        # Fallo reciente de la fuente: no se reintenta hasta que pase NEGATIVE_TTL.
        recent_error = _read("negerr", key)
        if recent_error is not _MISS:
            if stale is not _MISS:
                return stale, False
            raise SourceUnavailable(f"Fuente '{namespace}' no disponible: {recent_error}")

        # Stale-while-revalidate: el fresco venció pero hay copia vieja. Se responde al instante con
        # ella y se recarga en segundo plano, en vez de esperar al raspado (PR-30).
        if stale is not _MISS:
            _start_background_refresh(namespace, key, ttl, stale_factor, loader)
            return stale, False

        try:
            value = loader()
        except Exception as exc:
            logger.warning("Fuente '%s' falló: %s", namespace, exc)
            _write("negerr", key, str(exc)[:200], NEGATIVE_TTL)
            if stale is not _MISS:
                return stale, False
            raise

        if _is_empty(value):
            _write("neg", key, value, NEGATIVE_TTL)
            if stale is not _MISS:
                logger.warning("Fuente '%s' devolvió vacío; se sirve el último dato bueno", namespace)
                return stale, False
            return value, True

        _write("fresh", key, value, ttl)
        _write("stale", key, value, ttl * stale_factor)
        return value, True


def source_cached(namespace: str, ttl: int = TTL_SLOW, stale_factor: int = STALE_FACTOR) -> Callable:
    """Decorador para funciones ``fetch_*`` de los servicios (sin sesión de BD en los args).

    ``stale_factor`` alarga la copia de último recurso: con ``ttl * stale_factor`` segundos, si la
    fuente cae se sigue sirviendo el último dato bueno (ver ``get_or_fetch``).
    """

    def decorator(func: Callable) -> Callable:
        # La clave incluye la función: dos fetch_* sin argumentos en el mismo namespace
        # compartían la entrada y una devolvía los datos de la otra (PR-48).
        func_id = f"{func.__module__}.{func.__qualname__}"

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            value, _ = get_or_fetch(
                namespace,
                [func_id, list(args), sorted(kwargs.items())],
                ttl,
                lambda: func(*args, **kwargs),
                stale_factor=stale_factor,
            )
            return value

        return wrapper

    return decorator


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def changed(namespace: str, key_parts: Any, value: Any) -> bool:
    """True si ``value`` difiere de lo último marcado con ``mark_done`` para esa clave."""
    last = _read("digest", _make_key(namespace, key_parts))
    return last is _MISS or last != _digest(value)


def mark_done(namespace: str, key_parts: Any, value: Any) -> None:
    """Registra que ``value`` ya se persistió (llamar tras un ``commit`` exitoso)."""
    _write("digest", _make_key(namespace, key_parts), _digest(value), 24 * 3600)


def invalidate(namespace: str, key_parts: Any | None = None) -> None:
    """Borra de memoria las entradas de un namespace (o de una clave concreta). Uso en tests/admin."""
    with _mem_lock:
        if key_parts is None:
            prefix = f"{_PREFIX}:"
            for k in [k for k in _mem if f":{namespace}:" in k and k.startswith(prefix)]:
                del _mem[k]
        else:
            key = _make_key(namespace, key_parts)
            for kind in ("fresh", "stale", "neg", "negerr", "digest"):
                _mem.pop(f"{_PREFIX}:{kind}:{key}", None)
