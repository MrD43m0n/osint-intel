"""Paginación opcional para respuestas de listas (PR-33).

Sin `limit` la respuesta es la de siempre. Con `limit` se devuelve un tramo de la lista
(`skip`, `limit`). Los endpoints siguen devolviendo la misma forma de respuesta.
"""
from typing import Any, TypeVar

from fastapi import Query

T = TypeVar("T")

MAX_LIMIT = 5000


def limit_query() -> Any:
    return Query(None, ge=1, le=MAX_LIMIT, description="Máximo de elementos a devolver (omitir = sin límite)")


def skip_query() -> Any:
    return Query(0, ge=0, description="Elementos a omitir al inicio")


def paginate(items: list[T], limit: int | None, skip: int) -> list[T]:
    if limit is None:
        return items[skip:] if skip else items
    return items[skip:skip + limit]
