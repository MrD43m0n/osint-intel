import logging

from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.source_cache import changed, mark_done
from app.services import noticias_service
from app.services.external_event_service import upsert_event, get_events

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/noticias", tags=["Noticias"], dependencies=[Depends(get_current_user)])


@router.get(
    "/",
    summary="Listar noticias OSINT (scraping en vivo con fallback a lo persistido)",
    description="""Obtiene noticias desde `noticias_service.fetch_noticias()` (scraping en vivo de fuentes configuradas), filtrables por fuente, score mínimo, rango de fechas y texto de búsqueda. Efecto secundario real: cada noticia obtenida en vivo se persiste/actualiza (`upsert_event`) en la tabla de eventos externos con `source="noticias"`, clasificando su severidad según el valor numérico (`critico` ≥100, `alto` ≥50, `moderate` ≥25, `bajo` en otro caso).

    No requiere autenticación (solo rate limiting global). No levanta errores propios: si el scraping en vivo falla o devuelve vacío, se cae a devolver lo último persistido en base de datos (`get_events`, hasta 500 registros); si ambas fuentes fallan, devuelve una lista vacía con código 200.
    """,
)
def get_noticias(
    fuente: str | None = Query(None, description="Filtrar por nombre de la fuente de la noticia"),
    valor_min: int = Query(0, ge=0, description="Score mínimo de relevancia/impacto de la noticia"),
    desde: str | None = Query(None, description="YYYY-MM-DD"),
    hasta: str | None = Query(None, description="YYYY-MM-DD"),
    busqueda: str | None = Query(None, description="Texto libre a buscar en título/descripción de la noticia"),
    db: Session = Depends(get_db),
):
    try:
        noticias = noticias_service.fetch_noticias(
            fuente=fuente, valor_min=valor_min, desde=desde, hasta=hasta, busqueda=busqueda,
        )
    except Exception:
        noticias = []

    # Datos en caché: solo se persiste si cambiaron desde el último guardado exitoso.
    upsert_key = [fuente, valor_min, desde, hasta, busqueda]
    # La persistencia es best-effort: si la BD falla, la fuente igual responde (PR-24).
    if noticias and changed("noticias.upsert", upsert_key, noticias):
        try:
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
            db.commit()
            mark_done("noticias.upsert", upsert_key, noticias)
        except Exception:
            logger.warning("No se pudo persistir noticias; se sirven los datos de la fuente", exc_info=True)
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


@router.get(
    "/fuentes",
    summary="Listar fuentes de noticias configuradas",
    description="""Devuelve la lista de fuentes de noticias que `noticias_service` tiene configuradas para scrapear.

    No requiere autenticación (solo rate limiting global). No levanta errores propios: si `fetch_fuentes()` falla, devuelve una lista vacía con código 200.
    """,
)
def get_fuentes():
    try:
        fuentes = noticias_service.fetch_fuentes()
    except Exception:
        fuentes = []
    return {"fuentes": fuentes}
