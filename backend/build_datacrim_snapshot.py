#!/usr/bin/env python3
"""Genera app/data/datacrim_snapshot.json (G12): el último dato bueno de Datacrim.

Requiere que ArcGIS de Datacrim responda. Llama a la fuente en vivo (sin el respaldo) y guarda las
llamadas que cubre el snapshot. Uso: python build_datacrim_snapshot.py
"""
import sys

from app.services import datacrim_service as ds
from app.services.datacrim_snapshot import SNAPSHOT_PATH, entry_key, write_snapshot
from app.core.source_cache import SourceUnavailable

CRIME = "robo_agravado"


def live(public_fn):
    """(función con caché, función original) de un fetch público, para llamar a la fuente en vivo."""
    cached = public_fn.__wrapped__
    return cached, cached.__wrapped__


def main() -> int:
    entries: dict = {}

    def put(public_fn, *args, **kwargs):
        cached, raw = live(public_fn)
        value = cached(*args, **kwargs)
        entries[entry_key(raw, args, kwargs)] = value
        print(f"ok {raw.__name__} {args} {kwargs}")

    try:
        years = ds.get_available_years.__wrapped__.__wrapped__()
        put(ds.get_available_years)
        put(ds.fetch_multi_year_totals)
        for y in years:
            put(ds.fetch_year_totals, y)
            put(ds.fetch_aggregated_by_dept, year=y, crime_type=CRIME)
        put(ds.fetch_crime_data, year=2024, crime_type=CRIME, department=None, province=None, district=None, max_points=1500)
        put(ds.fetch_provinces, None, 2024, CRIME)
        put(ds.fetch_districts, None, None, 2024, CRIME)
    except SourceUnavailable as exc:
        print(f"ERROR: la fuente no responde, no se escribe el snapshot: {exc}", file=sys.stderr)
        return 1

    write_snapshot(entries)
    print(f"snapshot escrito: {len(entries)} entradas en {SNAPSHOT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
