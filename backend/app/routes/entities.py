from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.cached import cached
from app.models.event import Event

router = APIRouter(prefix="/entities", tags=["Entities"], dependencies=[Depends(get_current_user)])


@cached(ttl=120)
@router.get("")
def get_entities(db: Session = Depends(get_db), limit: int = 12):
    events = (
        db.query(
            Event.location,
            func.count(Event.id).label("mentions"),
            func.avg(Event.risk_score).label("avg_risk"),
        )
        .filter(Event.location.isnot(None))
        .group_by(Event.location)
        .order_by(desc("mentions"))
        .limit(limit)
        .all()
    )

    entities = []
    for location, mentions, avg_risk in events:
        entities.append({
            "name": location.title() if location else "Unknown",
            "type": "GPE",
            "mentions": mentions,
            "risk_score": round(float(avg_risk), 2),
        })

    if not entities:
        entities = [
            {"name": "Lima", "type": "GPE", "mentions": 0, "risk_score": 0},
            {"name": "Callao", "type": "GPE", "mentions": 0, "risk_score": 0},
        ]

    return {"entities": entities}
