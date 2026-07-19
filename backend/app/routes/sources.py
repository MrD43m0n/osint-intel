from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.cached import cached
from app.models.raw_item import RawItem

router = APIRouter(prefix="/sources", tags=["Sources"], dependencies=[Depends(get_current_user)])


@cached(ttl=60)
@router.get("")
def get_sources(db: Session = Depends(get_db)):
    source_counts = (
        db.query(func.trim(RawItem.source), func.count(RawItem.id))
        .filter(RawItem.source.isnot(None))
        .group_by(func.trim(RawItem.source))
        .order_by(func.count(RawItem.id).desc())
        .limit(20)
        .all()
    )

    sources = []
    for name, count in source_counts:
        sources.append({
            "name": name,
            "count": count,
            "trend": 0,
            "icon": "rss" if "RSS" in str(name) or "rss" in str(name) else "news",
        })

    if not sources:
        sources = [
            {"name": "Twitter/X", "count": 0, "trend": 0, "icon": "twitter"},
            {"name": "Noticias", "count": 0, "trend": 0, "icon": "news"},
            {"name": "Blogs", "count": 0, "trend": 0, "icon": "blog"},
            {"name": "YouTube", "count": 0, "trend": 0, "icon": "youtube"},
            {"name": "RSS Feeds", "count": 0, "trend": 0, "icon": "rss"},
            {"name": "Foros", "count": 0, "trend": 0, "icon": "forum"},
        ]

    return {"sources": sources}


@router.get("/{source_name}/items")
def get_source_items(source_name: str, db: Session = Depends(get_db)):
    normalized = source_name.strip()
    items = (
        db.query(RawItem)
        .filter(func.trim(RawItem.source) == normalized)
        .order_by(RawItem.collected_at.desc())
        .limit(50)
        .all()
    )
    return {
        "source": normalized,
        "items": [
            {
                "id": item.id,
                "title": item.title,
                "content": item.content[:300] if item.content else "",
                "url": item.url,
                "published_at": item.published_at.isoformat() if item.published_at else None,
                "collected_at": item.collected_at.isoformat() if item.collected_at else None,
            }
            for item in items
        ],
        "total": len(items),
    }
