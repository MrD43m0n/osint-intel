from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.auth import get_current_user
from app.services.rag_service import rag_query, RagResponse

router = APIRouter(prefix="/ai", tags=["AI / RAG"])


class RagRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000, description="Pregunta en lenguaje natural sobre los datos OSINT")
    location: Optional[str] = Field(None, max_length=200, description="Filtro por ubicación (ciudad, distrito, región)")
    risk_level: Optional[str] = Field(None, description="Filtro mínimo de riesgo: bajo, medio, alto, critico")


class RagResponseSchema(BaseModel):
    answer: str
    events_found: int
    incidents_found: int
    alerts_found: int
    sources: list[str]
    modo: str = "plantilla"
    fuentes: list[str] = []
    aviso: Optional[str] = None


@router.post("/query", response_model=RagResponseSchema)
def ai_query(
    data: RagRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Consulta OSINT en lenguaje natural.

    Ejemplos:
    - "¿Qué eventos de alto riesgo ocurrieron en Lima esta semana?"
    - "¿Hay sismos recientes con riesgo de tsunami?"
    - "¿Qué zonas tienen mayor actividad delictiva?"
    """
    result: RagResponse = rag_query(
        db,
        data.query,
        location_filter=data.location,
        risk_filter=data.risk_level,
    )

    return RagResponseSchema(
        answer=result.answer,
        events_found=len(result.context.events),
        incidents_found=len(result.context.incidents),
        alerts_found=len(result.context.alerts),
        sources=result.sources,
        modo=result.mode,
        fuentes=result.fuentes,
        aviso=result.notice,
    )


@router.get("/suggestions")
def get_query_suggestions(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retorna preguntas sugeridas basadas en los datos disponibles."""
    from sqlalchemy import text

    stats = db.execute(text("""
        SELECT
            COUNT(*) as total_events,
            COUNT(*) FILTER (WHERE risk_level = 'critico') as critico,
            COUNT(*) FILTER (WHERE risk_level = 'alto') as alto,
            COUNT(*) FILTER (WHERE is_spike = true) as spikes,
            COUNT(DISTINCT location) as locations,
            COUNT(DISTINCT type) as event_types
        FROM events
    """)).fetchone()

    suggestions = []

    if stats and stats[0] > 0:
        suggestions.extend([
            "¿Qué eventos de alto riesgo hay activos?",
            "¿Qué zonas tienen más menciones recientes?",
            "¿Hay picos de actividad anómalos?",
        ])

        if stats[1] and stats[1] > 0:
            suggestions.append("¿Cuáles son los eventos críticos más recientes?")

        if stats[4] and stats[4] > 3:
            suggestions.append("¿Qué regiones tienen mayor concentración de eventos?")

    if not suggestions:
        suggestions = [
            "Ingeste datos de demostración primero: POST /raw-items/ingest-demo",
            "¿Qué eventos hay en el sistema?",
            "¿Cuál es el resumen de riesgos actual?",
        ]

    return {"suggestions": suggestions}
