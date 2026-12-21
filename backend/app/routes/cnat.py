import logging

from fastapi import APIRouter, Query, Depends
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.source_cache import changed, mark_done
from app.services import cnat_service
from app.services.external_event_service import upsert_event, get_events

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cnat", tags=["CNAT - Tsunamis"], dependencies=[Depends(get_current_user)])


@router.get(
    "/eventos",
    summary="Listar eventos de tsunami (CNAT/DHN)",
    description="""Lista eventos sísmicos/de tsunami monitoreados por el Centro Nacional de
Alerta de Tsunamis (CNAT), filtrables por tipo, fuente, magnitud mínima, rango de fechas y si
se restringe solo a eventos relevantes para Perú. Intenta primero obtener datos en vivo
(`cnat_service.fetch_eventos`); cada evento obtenido se guarda/actualiza (upsert) como evento
genérico en base de datos (fuente `tsunami`), con severidad derivada de la evaluación (crítico
si `ALARMA`, alto si `ALERTA`, bajo en otro caso). Si la consulta en vivo falla o no devuelve
nada, cae de vuelta a los eventos ya almacenados en base de datos (sin reaplicar los filtros
sobre el fallback). No requiere autenticación.""",
)
def get_eventos(
    solo_peru: bool = Query(True, description="Si es true, restringe a eventos relevantes para Perú"),
    tipo: str | None = Query(None, description="Filtra por tipo de evento"),
    fuente: str | None = Query(None, description="Filtra por fuente del evento"),
    magnitud_min: float = Query(0, ge=0, description="Magnitud mínima del evento"),
    fecha_desde: str | None = Query(None, description="YYYY-MM-DD"),
    fecha_hasta: str | None = Query(None, description="YYYY-MM-DD"),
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

    # Datos en caché: solo se persiste si cambiaron desde el último guardado exitoso.
    upsert_key = [solo_peru, tipo, fuente, magnitud_min, fecha_desde, fecha_hasta]
    # La persistencia es best-effort: si la BD falla, la fuente igual responde (PR-24).
    if eventos and changed("cnat.upsert", upsert_key, eventos):
        try:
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
            db.commit()
            mark_done("cnat.upsert", upsert_key, eventos)
        except Exception:
            logger.warning("No se pudo persistir eventos CNAT; se sirven los datos de la fuente", exc_info=True)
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


@router.get(
    "/tsunami",
    summary="Historial de tsunamis",
    description="""Devuelve el historial de tsunamis registrados por la fuente CNAT, consultado
en vivo. No hay fallback a base de datos: si la consulta falla, devuelve `{"tsunami": []}` con
código 200. No requiere autenticación.""",
)
def get_tsunami_historial():
    try:
        return {"tsunami": cnat_service.fetch_historial_tsunami()}
    except Exception:
        return {"tsunami": []}
