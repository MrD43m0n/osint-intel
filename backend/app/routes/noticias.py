from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import noticias_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/noticias", tags=["Noticias"])


@router.get("/")
def get_noticias(
    fuente: str | None = Query(None),
    valor_min: int = Query(0, ge=0),
    desde: str | None = Query(None, description="YYYY-MM-DD"),
    hasta: str | None = Query(None, description="YYYY-MM-DD"),
    busqueda: str | None = Query(None),
    db: Session = Depends(get_db),
):
    try:
        noticias = noticias_service.fetch_noticias(
            fuente=fuente, valor_min=valor_min, desde=desde, hasta=hasta, busqueda=busqueda,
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
                db, source="noticias", external_id=str(n.get("id", "")),
                title=n.get("titulo"),
                description=n.get("descripcion"),
                event_type=n.get("etiquetas", [None])[0] if n.get("etiquetas") else None,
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
            stored = get_events(db, source="noticias", limit=500)
            noticias = [
                {"id": e.external_id, "titulo": e.title, "descripcion": e.description,
                 "fuente": (e.data or {}).get("fuente", ""), "enlace": e.url,
                 "publicado": str(e.published_at) if e.published_at else "",
                 "valor": (e.data or {}).get("valor", 0),
                 "etiquetas": (e.data or {}).get("etiquetas", [])}
                for e in stored
            ]
        except Exception:
            noticias = []

    return {"noticias": noticias}


@router.get("/fuentes")
def get_fuentes():
    try:
        fuentes = noticias_service.fetch_fuentes()
    except Exception:
        fuentes = []
    return {"fuentes": fuentes}
