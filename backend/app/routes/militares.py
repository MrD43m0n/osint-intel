from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.source_cache import changed, mark_done
from app.services import militares_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/militares", tags=["Noticias Militares"], dependencies=[Depends(get_current_user)])


@router.get(
    "/",
    summary="Listar noticias de fuentes militares",
    description="""Lista noticias relacionadas a las fuerzas armadas/ramas militares, filtrables
por rama, valor mínimo de relevancia, rango de fechas y texto de búsqueda. Intenta primero
obtener datos en vivo (`militares_service.fetch_noticias_militares`); cada noticia obtenida se
guarda/actualiza (upsert) como evento genérico en base de datos (fuente `militares`), con
severidad derivada del campo `valor` (crítico ≥100, alto ≥50, moderado ≥25, bajo el resto). Si
la consulta en vivo falla o no devuelve nada, cae de vuelta a las noticias ya almacenadas en
base de datos, donde sí se reaplica el filtro por `rama`. No requiere autenticación.""",
)
def get_noticias_militares(
    rama: str | None = Query(None, description="Filtra por rama militar principal"),
    valor_min: int = Query(0, ge=0, description="Valor mínimo de relevancia de la noticia"),
    desde: str | None = Query(None, description="YYYY-MM-DD"),
    hasta: str | None = Query(None, description="YYYY-MM-DD"),
    busqueda: str | None = Query(None, description="Texto de búsqueda libre sobre las noticias"),
    db: Session = Depends(get_db),
):
    try:
        noticias = militares_service.fetch_noticias_militares(
            rama=rama, valor_min=valor_min, desde=desde, hasta=hasta, busqueda=busqueda,
        )
    except Exception:
        noticias = []

    # Datos en caché: solo se persiste si cambiaron desde el último guardado exitoso.
    upsert_key = [rama, valor_min, desde, hasta, busqueda]
    if noticias and changed("militares.upsert", upsert_key, noticias):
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
            mark_done("militares.upsert", upsert_key, noticias)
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


@router.get(
    "/resumen",
    summary="Resumen agregado de noticias militares",
    description="""Devuelve un resumen agregado (p. ej. conteos por rama/relevancia) de las
noticias militares, consultado en vivo. No hay fallback a base de datos: si la consulta falla,
devuelve `{}` con código 200. No requiere autenticación.""",
)
def get_resumen():
    try:
        return militares_service.fetch_resumen()
    except Exception:
        return {}
