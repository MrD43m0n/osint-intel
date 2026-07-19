from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import cnat_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/cnat", tags=["CNAT - Tsunamis"])


@router.get("/eventos")
def get_eventos(
    solo_peru: bool = Query(True),
    tipo: str | None = Query(None),
    fuente: str | None = Query(None),
    magnitud_min: float = Query(0, ge=0),
    fecha_desde: str | None = Query(None),
    fecha_hasta: str | None = Query(None),
    db: Session = Depends(get_db),
):
    try:
        eventos = cnat_service.fetch_eventos(
            tipo=tipo, solo_peru=solo_peru,
            fecha_desde=fecha_desde, fecha_hasta=fecha_hasta,
            magnitud_min=magnitud_min, source=fuente,
        )
    except Exception:
        eventos = []

    if eventos:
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
        try:
            db.commit()
        except Exception:
            db.rollback()

    if not eventos:
        try:
            stored = get_events(db, source="tsunami", limit=500)
        except Exception:
            stored = []
        eventos = [
            {"id": e.external_id, "lugar": e.location_text, "evaluacion": e.status,
             "latitud": e.lat, "longitud": e.lng,
             "fecha_hora": str(e.published_at) if e.published_at else "",
             "observacion": e.description}
            for e in stored
        ]

    return {"eventos": eventos}


@router.get("/tsunami")
def get_tsunami_historial():
    try:
        return {"tsunami": cnat_service.fetch_historial_tsunami()}
    except Exception:
        return {"tsunami": []}
