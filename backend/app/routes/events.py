from datetime import timedelta
from app.utils.time_utils import utcnow

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.event import Event
from app.schemas.event import EventOut, EventListResponse

router = APIRouter(prefix="/events", tags=["Events"], dependencies=[Depends(get_current_user)])

MAX_LIMIT = 500

@router.get("/locations")
def get_locations():
    from app.services.nlp_service import LOCATION_HIERARCHY
    regions = []
    for key, data in LOCATION_HIERARCHY.items():
        regions.append({
            "key": key,
            "name": data["region"],
            "districts": [d.title() for d in data["districts"]],
        })
    return {"regions": regions}

@router.get("", response_model=EventListResponse)
def list_events(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=MAX_LIMIT),
    event_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    location: Optional[str] = None,
    time_range: Optional[str] = None,
    search: Optional[str] = None,
    regions: Optional[str] = None,
    districts: Optional[str] = None,
):
    query = db.query(Event)

    if event_type and event_type != "all":
        query = query.filter(Event.type == event_type)
    if risk_level and risk_level != "all":
        query = query.filter(Event.risk_level == risk_level)
    if location and location != "all":
        query = query.filter(Event.location.like(f"%{location}%"))
    if time_range:
        hours = {"1h": 1, "24h": 24, "7d": 168, "30d": 720}.get(time_range)
        if hours:
            cutoff = utcnow() - timedelta(hours=hours)
            query = query.filter(Event.last_updated_at >= cutoff)
    if search:
        like = f"%{search}%"
        query = query.filter(
            Event.title.ilike(like) | Event.summary.ilike(like) | Event.location.ilike(like)
        )
    if regions:
        region_list = [r.strip() for r in regions.split(",")]
        query = query.filter(Event.region.in_(region_list))
    if districts:
        district_list = [d.strip() for d in districts.split(",")]
        query = query.filter(Event.district.in_(district_list))

    total = query.count()
    events = query.order_by(Event.last_updated_at.desc()).offset(skip).limit(limit).all()

    return {
        "events": events,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }

@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    return event
