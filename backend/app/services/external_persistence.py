"""Persistencia programada de fuentes externas (PR-63).

Antes, cada GET de bomberos, cnat, militares, noticias, sismos y sutran escribía en la base de
datos cada vez que los datos cambiaban: escrituras en la ruta de lectura y un upsert por fila.
Ahora la escritura la hace un job del scheduler (`sync_external_sources`) y los GET solo leen.
Si la fuente en vivo falla, los GET siguen devolviendo lo último que el job guardó.

Cada `sync_<fuente>` usa los filtros por defecto del servicio. La clave de caché coincide con la
que usaba el GET sin filtros, para no reescribir datos que no cambiaron.
"""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.source_cache import changed, mark_done
from app.services import bomberos_service, cnat_service, militares_service, noticias_service, sismos_service, sutran_service
from app.services.external_event_service import upsert_event

logger = logging.getLogger(__name__)


def _persist(db: Session, cache_name: str, key, items, write) -> int:
    """Guarda `items` solo si cambiaron desde el último guardado exitoso. Best-effort: ante un
    error de BD revierte y devuelve 0, sin propagar la excepción."""
    if not items or not changed(cache_name, key, items):
        return 0
    try:
        write(db, items)
        db.commit()
        mark_done(cache_name, key, items)
        return len(items)
    except Exception:
        logger.warning("No se pudo persistir %s", cache_name, exc_info=True)
        db.rollback()
        return 0


def _write_bomberos(db: Session, incidents) -> None:
    for inc in incidents:
        published = None
        if inc.get("fecha"):
            try:
                published = datetime.strptime(inc["fecha"].split(" ")[0], "%d/%m/%Y")
            except Exception:
                pass
        upsert_event(
            db, source="bomberos", external_id=inc["id"],
            title=f"{inc.get('tipo','')} - {inc.get('direccion','')}",
            description=inc.get("detalle"),
            status=inc.get("estado"),
            event_type=inc.get("tipo"),
            lat=inc.get("lat"), lng=inc.get("lng"),
            location_text=f"{inc.get('direccion','')}, {inc.get('distrito','')}",
            published_at=published,
            data=inc,
        )


def _write_cnat(db: Session, eventos) -> None:
    for ev in eventos:
        eid = str(ev.get("id", ev.get("fecha_hora", "")))
        published = None
        if ev.get("fecha_hora"):
            try:
                published = datetime.fromisoformat(str(ev["fecha_hora"]).replace("Z", "+00:00"))
            except Exception:
                pass
        upsert_event(
            db, source="tsunami", external_id=eid,
            title=f"Tsunami: {ev.get('evaluacion','')} - {ev.get('lugar','')}",
            description=ev.get("observacion"),
            event_type="tsunami",
            status=ev.get("evaluacion"),
            severity="critico" if ev.get("evaluacion") == "ALARMA" else "alto" if ev.get("evaluacion") == "ALERTA" else "bajo",
            lat=ev.get("latitud"), lng=ev.get("longitud"),
            location_text=ev.get("lugar"),
            published_at=published,
            data=ev,
        )


def _write_militares(db: Session, noticias) -> None:
    for n in noticias:
        published = None
        if n.get("publicado"):
            try:
                published = datetime.fromisoformat(str(n["publicado"]).replace("Z", "+00:00"))
            except Exception:
                pass
        upsert_event(
            db, source="militares", external_id=str(n.get("id", "")),
            title=n.get("titulo"),
            description=n.get("descripcion"),
            event_type=n.get("rama_principal"),
            severity="critico" if n.get("valor", 0) >= 100 else "alto" if n.get("valor", 0) >= 50 else "moderate" if n.get("valor", 0) >= 25 else "bajo",
            url=n.get("enlace"),
            published_at=published,
            data=n,
        )


def _write_noticias(db: Session, noticias) -> None:
    for n in noticias:
        published = None
        if n.get("publicado"):
            try:
                published = datetime.fromisoformat(str(n["publicado"]).replace("Z", "+00:00"))
            except Exception:
                pass
        upsert_event(
            db, source="noticias", external_id=str(n.get("id", "")),
            title=n.get("titulo"),
            description=n.get("descripcion"),
            event_type=n.get("etiquetas", [None])[0] if n.get("etiquetas") else None,
            severity="critico" if n.get("valor", 0) >= 100 else "alto" if n.get("valor", 0) >= 50 else "moderate" if n.get("valor", 0) >= 25 else "bajo",
            url=n.get("enlace"),
            published_at=published,
            data=n,
        )


def _write_sismos(db: Session, reportes) -> None:
    for r in reportes:
        eid = str(r.get("codigo", "")) or str(r.get("fecha_local", ""))
        published = None
        if r.get("fecha_local"):
            try:
                published = datetime.fromisoformat(r["fecha_local"])
            except Exception:
                pass
        upsert_event(
            db, source="sismos", external_id=eid,
            title=f"Sismo {r.get('magnitud','?')} - {r.get('referencia','')}",
            description=f"{r.get('magnitud','')} {r.get('tipomagnitud','')} - Prof: {r.get('profundidad','')}km",
            event_type="sismo",
            severity="critico" if (r.get("magnitud", 0) or 0) >= 7 else "alto" if (r.get("magnitud", 0) or 0) >= 5 else "moderate" if (r.get("magnitud", 0) or 0) >= 4 else "bajo",
            lat=r.get("latitud"), lng=r.get("longitud"),
            location_text=r.get("referencia"),
            published_at=published,
            data=r,
        )


def _write_sutran(db: Session, data) -> None:
    for bucket_key in ("normal", "restringido", "interrumpido"):
        for inc in data.get(bucket_key, []):
            upsert_event(
                db, source="sutran", external_id=str(inc["id"]),
                title=f"SUTRAN: {inc.get('evento','')} - {inc.get('nombre_carretera','')}",
                description=inc.get("afectacion"),
                status=bucket_key,
                severity=bucket_key,
                event_type=inc.get("motivo"),
                lat=inc.get("latitud"), lng=inc.get("longitud"),
                location_text=inc.get("afectacion"),
                region=inc.get("ubigeo"),
                data=inc,
            )


def _fetch_or_empty(fn):
    try:
        return fn()
    except Exception:
        return None


def sync_bomberos(db: Session) -> int:
    data = _fetch_or_empty(lambda: bomberos_service.fetch_incidents(""))
    return _persist(db, "bomberos.upsert", [""], data, _write_bomberos)


def sync_cnat(db: Session) -> int:
    data = _fetch_or_empty(lambda: cnat_service.fetch_eventos(
        tipo=None, solo_peru=True, fecha_desde=None, fecha_hasta=None, magnitud_min=0, source=None,
    ))
    return _persist(db, "cnat.upsert", [True, None, None, 0, None, None], data, _write_cnat)


def sync_militares(db: Session) -> int:
    data = _fetch_or_empty(lambda: militares_service.fetch_noticias_militares(
        rama=None, valor_min=0, desde=None, hasta=None, busqueda=None,
    ))
    return _persist(db, "militares.upsert", [None, 0, None, None, None], data, _write_militares)


def sync_noticias(db: Session) -> int:
    data = _fetch_or_empty(lambda: noticias_service.fetch_noticias(
        fuente=None, valor_min=0, desde=None, hasta=None, busqueda=None,
    ))
    return _persist(db, "noticias.upsert", [None, 0, None, None, None], data, _write_noticias)


def sync_sismos(db: Session) -> int:
    data = _fetch_or_empty(lambda: sismos_service.fetch_reportes(0, "", ""))
    return _persist(db, "sismos.upsert", [0, "", ""], data, _write_sismos)


def sync_sutran(db: Session) -> int:
    data = _fetch_or_empty(lambda: sutran_service.fetch_alertas())
    return _persist(db, "sutran.upsert", ["alertas"], data, _write_sutran)


SYNCERS = (sync_bomberos, sync_cnat, sync_militares, sync_noticias, sync_sismos, sync_sutran)


def sync_external_sources() -> dict:
    """Job del scheduler. Cada fuente usa su propia sesión: un fallo no afecta a las demás."""
    counts = {}
    for fn in SYNCERS:
        db = SessionLocal()
        try:
            counts[fn.__name__] = fn(db)
        except Exception:
            logger.warning("Sincronización %s fallida", fn.__name__, exc_info=True)
            counts[fn.__name__] = 0
        finally:
            db.close()
    return counts
