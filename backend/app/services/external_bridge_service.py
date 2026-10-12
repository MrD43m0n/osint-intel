"""Puente external_events -> events (Fase 4).

Lee de forma exclusiva la tabla ``external_events`` y, cuando se le pide
explícitamente (``dry_run=False``), crea/actualiza el ``event``
correspondiente en el pipeline central mediante ``event_engine.process_event``.

Características:
- **Sólo lectura** de ``external_events`` (nunca escribe ni borra allí).
- **Idempotente**: registra cada enlace en ``external_event_links`` con
  ``external_event_id`` único; un external_event ya enlazado no se repite.
- **No crea incidentes** del COP (sólo eventos).
- ``dry_run=True`` por defecto: informa lo que haría sin escribir nada.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.utils.time_utils import utcnow
from app.models.external_event import ExternalEvent
from app.models.external_event_link import ExternalEventLink

logger = logging.getLogger(__name__)


def _parse_since(since) -> Optional[datetime]:
    if since is None:
        return None
    if isinstance(since, datetime):
        return since
    try:
        return datetime.fromisoformat(str(since).replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        logger.warning("Parámetro 'since' inválido: %s", since)
        return None


def bridge_external_events(
    db: Session,
    since=None,
    limit: Optional[int] = None,
    source: Optional[str] = None,
    dry_run: bool = True,
) -> dict:
    """Enlaza external_events con el pipeline central de eventos.

    Devuelve un resumen con contadores y una muestra de candidatos.
    """
    query = db.query(ExternalEvent)

    parsed_since = _parse_since(since)
    if parsed_since is not None:
        query = query.filter(
            or_(
                ExternalEvent.published_at >= parsed_since,
                func.coalesce(ExternalEvent.published_at, ExternalEvent.created_at) >= parsed_since,
            )
        )
    if source:
        query = query.filter(ExternalEvent.source == source)

    query = query.order_by(ExternalEvent.id.asc())
    if limit:
        query = query.limit(limit)

    candidates = query.all()

    linked_ids = {
        row[0]
        for row in db.query(ExternalEventLink.external_event_id)
        .filter(ExternalEventLink.status == "success")
        .all()
    }

    result = {
        "dry_run": dry_run,
        "examined": len(candidates),
        "linked": 0,
        "skipped": 0,
        "errors": 0,
        "samples": [],
    }

    for ext in candidates:
        if ext.id in linked_ids:
            result["skipped"] += 1
            continue

        has_content = bool((ext.title or "").strip() or (ext.description or "").strip())
        if not has_content:
            result["skipped"] += 1
            if not dry_run:
                _record_link(db, ext.id, None, "skipped", "external_event sin título ni descripción")
            continue

        if dry_run:
            result["linked"] += 1
            if len(result["samples"]) < 20:
                result["samples"].append({
                    "external_event_id": ext.id,
                    "source": ext.source,
                    "title": ext.title,
                    "event_type": ext.event_type,
                })
            continue

        try:
            from app.services.event_engine import process_event

            event = process_event(
                db=db,
                title=ext.title or f"Evento externo {ext.source}",
                event_type=ext.event_type or "general",
                summary=ext.description or "",
                location=ext.location_text,
                region=ext.region,
                district=ext.district,
                source=ext.source,
                pipeline_trace_id=f"bridge:{ext.id}",
            )
            if event is None:
                raise ValueError("process_event devolvió None")
            _record_link(db, ext.id, event.id, "success", None)
            db.commit()
            result["linked"] += 1
            if len(result["samples"]) < 20:
                result["samples"].append({
                    "external_event_id": ext.id,
                    "event_id": event.id,
                    "source": ext.source,
                    "title": event.title,
                })
        except Exception as exc:  # pragma: no cover - depende de datos
            db.rollback()
            logger.error("Error enlazando external_event id=%s: %s", ext.id, exc)
            try:
                _record_link(db, ext.id, None, "error", str(exc))
                db.commit()
            except Exception:
                db.rollback()
            result["errors"] += 1

    return result


def _record_link(db: Session, external_event_id: int, event_id: Optional[int],
                 status: str, error: Optional[str]) -> ExternalEventLink:
    link = (
        db.query(ExternalEventLink)
        .filter(ExternalEventLink.external_event_id == external_event_id)
        .first()
    )
    if link is None:
        link = ExternalEventLink(external_event_id=external_event_id)
        db.add(link)
    link.event_id = event_id
    link.status = status
    link.error = error
    link.bridged_at = utcnow()
    db.flush()
    return link


def run_bridge_cycle() -> dict:
    """Ciclo del puente para uso periódico (respeta los flags de config)."""
    from app.core.config import settings
    from app.core.database import SessionLocal

    since = utcnow() - timedelta(hours=settings.EXTERNAL_BRIDGE_SINCE_HOURS)
    db = SessionLocal()
    try:
        return bridge_external_events(
            db,
            since=since,
            limit=settings.EXTERNAL_BRIDGE_MAX_ROWS,
            source=None,
            dry_run=False,
        )
    finally:
        db.close()
