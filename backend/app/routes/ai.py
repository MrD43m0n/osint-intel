from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.auth import require_write_role
from app.core.auth import get_current_user
from app.services.rag_service import rag_query, RagResponse

router = APIRouter(prefix="/ai", tags=["AI / RAG"], dependencies=[Depends(require_write_role("analyst"))])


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


@router.post(
    "/query",
    response_model=RagResponseSchema,
    summary="Consulta OSINT en lenguaje natural (RAG)",
    description="""Responde una pregunta en lenguaje natural sobre los datos OSINT almacenados (eventos, incidentes, alertas), usando `app.services.rag_service.rag_query`: recupera el contexto relevante de la base de datos y lo usa para generar una respuesta.

    Requiere autenticación (`Depends(get_current_user)`). Puede filtrarse opcionalmente por ubicación y nivel de riesgo mínimo.

    Ejemplos de preguntas:
    - "¿Qué eventos de alto riesgo ocurrieron en Lima esta semana?"
    - "¿Hay sismos recientes con riesgo de tsunami?"
    - "¿Qué zonas tienen mayor actividad delictiva?"

    No levanta errores propios: si no hay contexto relevante, `rag_query` devuelve una respuesta indicándolo en vez de fallar.
    """,
)
def ai_query(
    data: RagRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
    )


@router.get(
    "/suggestions",
    summary="Obtener preguntas sugeridas para el asistente RAG",
    description="""Genera una lista de preguntas sugeridas para `POST /ai/query`, calculadas a partir de estadísticas reales de la tabla `events` (totales, eventos críticos/de alto riesgo, picos de actividad, regiones con concentración de eventos).

    Requiere autenticación (`Depends(get_current_user)`). No levanta errores propios: si la tabla `events` está vacía, devuelve un set de sugerencias genéricas de fallback (incluyendo la indicación de ingestar datos demo) en vez de fallar.
    """,
)
def get_query_suggestions(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
