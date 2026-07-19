from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import militares_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/militares", tags=["Noticias Militares"])


@router.get("/")
def get_noticias_militares(
    rama: str | None = Query(None),
    valor_min: int = Query(0, ge=0),
    desde: str | None = Query(None, description="YYYY-MM-DD"),
    hasta: str | None = Query(None, description="YYYY-MM-DD"),
    busqueda: str | None = Query(None),
    db: Session = Depends(get_db),
):
    try:
        noticias = militares_service.fetch_noticias_militares(
            rama=rama, valor_min=valor_min, desde=desde, hasta=hasta, busqueda=busqueda,
        )
    except Exception:
        noticias = []

    if noticias:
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
        try:
            db.commit()
        except Exception:
            db.rollback()

    if not noticias:
        try:
            stored = get_events(db, source="militares", limit=500)
        except Exception:
            stored = []
        noticias = [
            {"id": e.external_id, "titulo": e.title, "descripcion": e.description,
             "fuente_original": (e.data or {}).get("fuente_original", ""),
             "enlace": e.url, "rama_principal": e.event_type,
             "publicado": str(e.published_at) if e.published_at else "",
             "valor": (e.data or {}).get("valor", 0),
             "ramas": (e.data or {}).get("ramas", [])}
            for e in stored
            if not rama or (e.data or {}).get("rama_principal") == rama
        ]

    return {"noticias": noticias}


@router.get("/resumen")
def get_resumen():
    try:
        return militares_service.fetch_resumen()
    except Exception:
        return {}
