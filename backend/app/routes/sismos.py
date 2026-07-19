from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import sismos_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/sismos", tags=["Sismos"])


@router.get("/reportes")
def get_reportes(
    year: int = Query(0, ge=0, le=2100),
    fecha_desde: str = Query("", description="YYYY-MM-DD"),
    fecha_hasta: str = Query("", description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        reportes = sismos_service.fetch_reportes(year, fecha_desde, fecha_hasta)
    except Exception:
        reportes = []

    if reportes:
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
        try:
            db.commit()
        except Exception:
            db.rollback()

    if not reportes:
        try:
            stored = get_events(db, source="sismos", limit=500)
        except Exception:
            stored = []
        reportes = [
            {"codigo": e.external_id, "magnitud": e.data.get("magnitud") if e.data else None,
             "referencia": e.location_text, "latitud": e.lat, "longitud": e.lng,
             "fecha_local": str(e.published_at) if e.published_at else "",
             "tipomagnitud": (e.data or {}).get("tipomagnitud", ""),
             "profundidad": (e.data or {}).get("profundidad", "")}
            for e in stored
        ]

    return {"reportes": reportes}


@router.get("/ultimo")
def get_ultimo_sismo():
    try:
        return sismos_service.fetch_ultimo_sismo()
    except Exception:
        return {}
