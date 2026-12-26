"""Snapshot de respaldo de Datacrim (G12): último dato bueno en el repositorio.

Si ArcGIS de Datacrim no responde y la caché no tiene copia, se sirve el snapshot en vez de 503.
El snapshot se genera con ``build_datacrim_snapshot.py`` cuando la fuente responde. Solo cubre las
llamadas que genera ese script (año 2024 y ``robo_agravado`` para el detalle; todos los años para
los totales). Cualquier otra combinación sigue respondiendo 503 si la fuente está caída.

Clave: los argumentos se normalizan con su firma (con valores por defecto y sin distinguir
posicionales de nombrados), así que ``f(2024)`` y ``f(year=2024)`` usan la misma entrada.
"""

import functools
import inspect
import json
from pathlib import Path
from typing import Any, Callable

from app.core.source_cache import SourceUnavailable

SNAPSHOT_PATH = Path(__file__).resolve().parent.parent / "data" / "datacrim_snapshot.json"

_loaded: dict[str, Any] | None = None


def _load() -> dict[str, Any]:
    global _loaded
    if _loaded is None:
        try:
            _loaded = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _loaded = {}
    return _loaded


def entry_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """Clave estable para una llamada: nombre de la función + argumentos con sus valores por defecto."""
    bound = inspect.signature(func).bind(*args, **kwargs)
    bound.apply_defaults()
    name = f"{func.__module__}.{func.__qualname__}"
    return name + "|" + json.dumps(bound.arguments, sort_keys=True, default=str)


def with_snapshot(func: Callable, cached: Callable) -> Callable:
    """Envuelve ``cached`` (la función con caché): si la fuente cae sin copia en caché, usa el snapshot."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return cached(*args, **kwargs)
        except SourceUnavailable:
            snap = _load()
            key = entry_key(func, args, kwargs)
            if key in snap:
                return snap[key]
            raise

    # Para el script que genera el snapshot: llamar a la fuente en vivo sin este respaldo.
    wrapper.__wrapped__ = cached
    return wrapper


def write_snapshot(entries: dict[str, Any]) -> None:
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(json.dumps(entries, ensure_ascii=False, sort_keys=True), encoding="utf-8")
