import hashlib
from datetime import datetime
from typing import Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.utils.time_utils import utcnow
from app.models.external_event import ExternalEvent

def _hash_id(id_str: str) -> str:
    return hashlib.sha256(id_str.encode()).hexdigest()

def _trunc(val: Optional[str], max_len: int) -> Optional[str]:
    if val and len(val) > max_len:
        return val[:max_len]
    return val

def upsert_event(
    db: Session,
    source: str,
    external_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    event_type: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    location_text: Optional[str] = None,
    region: Optional[str] = None,
    province: Optional[str] = None,
    district: Optional[str] = None,
    url: Optional[str] = None,
    published_at: Optional[datetime] = None,
    data: Optional[Any] = None,
) -> ExternalEvent:
    hashed_id = _hash_id(external_id)
    url = _trunc(url, 1000)
    title = _trunc(title, 500)
    existing = db.query(ExternalEvent).filter(
        and_(
            ExternalEvent.source == source,
            ExternalEvent.external_id == hashed_id,
        )
    ).first()

    if existing:
        if title is not None:
            existing.title = title
        if description is not None:
            existing.description = description
        if status is not None:
            existing.status = status
        if severity is not None:
            existing.severity = severity
        if event_type is not None:
            existing.event_type = event_type
        if lat is not None:
            existing.lat = lat
        if lng is not None:
            existing.lng = lng
        if location_text is not None:
            existing.location_text = location_text
        if region is not None:
            existing.region = region
        if province is not None:
            existing.province = province
        if district is not None:
            existing.district = district
        if url is not None:
            existing.url = url
        if published_at is not None:
            existing.published_at = published_at
        if data is not None:
            existing.data = data
        existing.updated_at = utcnow()
        db.flush()
        return existing
    else:
        event = ExternalEvent(
            source=source,
            external_id=hashed_id,
            title=title,
            description=description,
            status=status,
            severity=severity,
            event_type=event_type,
            lat=lat,
            lng=lng,
            location_text=location_text,
            region=region,
            province=province,
            district=district,
            url=url,
            published_at=published_at,
            data=data,
        )
        db.add(event)
        db.flush()
        return event

def get_events(
    db: Session,
    source: str,
    status: Optional[str] = None,
    limit: int = 500,
    offset: int = 0,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> list[ExternalEvent]:
    q = db.query(ExternalEvent).filter(ExternalEvent.source == source)
    if status:
        q = q.filter(ExternalEvent.status == status)
    if desde:
        q = q.filter(ExternalEvent.published_at >= desde)
    if hasta:
        q = q.filter(ExternalEvent.published_at <= hasta + "T23:59:59")
    return q.order_by(ExternalEvent.published_at.desc().nulls_last()).offset(offset).limit(limit).all()

def get_by_external_id(db: Session, source: str, external_id: str) -> Optional[ExternalEvent]:
    hashed_id = _hash_id(external_id)
    return db.query(ExternalEvent).filter(
        and_(
            ExternalEvent.source == source,
            ExternalEvent.external_id == hashed_id,
        )
    ).first()
