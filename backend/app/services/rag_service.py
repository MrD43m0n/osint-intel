"""RAG (Retrieval-Augmented Generation) Agent for OSINT Intel.

Retrieves relevant context from the database using semantic search
and generates natural language responses about OSINT data.
"""
import json
import logging
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.embedding_service import get_embedding, cosine_similarity

logger = logging.getLogger(__name__)


@dataclass
class RagContext:
    events: list[dict] = field(default_factory=list)
    incidents: list[dict] = field(default_factory=list)
    alerts: list[dict] = field(default_factory=list)
    total_results: int = 0


@dataclass
class RagResponse:
    answer: str
    context: RagContext
    sources: list[str] = field(default_factory=list)


def _parse_embedding(raw: str) -> Optional[np.ndarray]:
    try:
        return np.array(json.loads(raw), dtype=np.float32)
    except Exception:
        return None


def search_similar_events(
    db: Session,
    query_embedding: np.ndarray,
    limit: int = 5,
    min_risk: Optional[str] = None,
    location_filter: Optional[str] = None,
) -> list[dict]:
    """Search events by semantic similarity using pgvector."""
    try:
        emb_list = query_embedding.tolist()
        emb_str = "[" + ",".join(str(v) for v in emb_list) + "]"

        where_clauses = ["embedding IS NOT NULL"]
        params: dict = {"embedding": emb_str, "limit": limit}

        if min_risk:
            risk_order = {"critico": 0, "alto": 1, "medio": 2, "bajo": 3}
            min_val = risk_order.get(min_risk, 4)
            risk_levels = [k for k, v in risk_order.items() if v <= min_val]
            placeholders = ",".join(f":rl{i}" for i in range(len(risk_levels)))
            where_clauses.append(f"risk_level IN ({placeholders})")
            for i, rl in enumerate(risk_levels):
                params[f"rl{i}"] = rl

        if location_filter:
            where_clauses.append("(location ILIKE :loc OR region ILIKE :loc OR district ILIKE :loc)")
            params["loc"] = f"%{location_filter}%"

        where_sql = " AND ".join(where_clauses)

        query = text(f"""
            SELECT id, title, type, summary, location, region, district,
                   risk_score, risk_level, mentions_count, source_diversity,
                   is_spike, created_at,
                   1 - (embedding::vector <=> CAST(:embedding AS vector)) AS similarity
            FROM events
            WHERE {where_sql}
            ORDER BY embedding::vector <=> CAST(:embedding AS vector)
            LIMIT :limit
        """)

        rows = db.execute(query, params).fetchall()
        return [
            {
                "id": row[0],
                "title": row[1],
                "type": row[2],
                "summary": row[3],
                "location": row[4],
                "region": row[5],
                "district": row[6],
                "risk_score": row[7],
                "risk_level": row[8],
                "mentions_count": row[9],
                "source_diversity": row[10],
                "is_spike": row[11],
                "created_at": str(row[12]) if row[12] else None,
                "similarity": round(float(row[13]), 3) if row[13] else 0.0,
            }
            for row in rows
        ]
    except Exception as e:
        logger.warning("pgvector search failed, falling back to in-memory: %s", e)
        return _fallback_search_events(db, query_embedding, limit)


def _fallback_search_events(
    db: Session,
    query_embedding: np.ndarray,
    limit: int = 5,
) -> list[dict]:
    """Fallback: load all embeddings and compute cosine similarity in-memory."""
    rows = db.execute(text("""
        SELECT id, title, type, summary, location, region, district,
               risk_score, risk_level, mentions_count, source_diversity,
               is_spike, created_at, embedding
        FROM events
        WHERE embedding IS NOT NULL
        ORDER BY created_at DESC
        LIMIT 500
    """)).fetchall()

    scored = []
    for row in rows:
        emb = _parse_embedding(row[13])
        if emb is not None:
            sim = cosine_similarity(query_embedding, emb)
            scored.append((sim, row))

    scored.sort(key=lambda x: x[0], reverse=True)

    return [
        {
            "id": row[0],
            "title": row[1],
            "type": row[2],
            "summary": row[3],
            "location": row[4],
            "region": row[5],
            "district": row[6],
            "risk_score": row[7],
            "risk_level": row[8],
            "mentions_count": row[9],
            "source_diversity": row[10],
            "is_spike": row[11],
            "created_at": str(row[12]) if row[12] else None,
            "similarity": round(sim, 3),
        }
        for sim, row in scored[:limit]
    ]


def search_recent_alerts(db: Session, limit: int = 5) -> list[dict]:
    rows = db.execute(text("""
        SELECT id, event_id, severity, message, risk_score, status, created_at
        FROM alerts
        ORDER BY created_at DESC
        LIMIT :limit
    """), {"limit": limit}).fetchall()

    return [
        {
            "id": row[0],
            "event_id": row[1],
            "severity": row[2],
            "message": row[3],
            "risk_score": row[4],
            "status": row[5],
            "created_at": str(row[6]) if row[6] else None,
        }
        for row in rows
    ]


def search_active_incidents(db: Session, limit: int = 5) -> list[dict]:
    # Los incidentes viven en `cop_incidents` (modelo app.models.cop.Incident), que no tiene
    # `priority` y usa `location_text`; la consulta anterior apuntaba a una tabla `incidents`
    # inexistente y hacía que /ai/query respondiera siempre 500 (PR-29). Los estados de cierre
    # del COP son "cerrado" y "descartado".
    try:
        rows = db.execute(text("""
            SELECT id, title, status, severity, location_text, risk_score, created_at
            FROM cop_incidents
            WHERE status NOT IN ('cerrado', 'descartado')
            ORDER BY risk_score DESC NULLS LAST, created_at DESC
            LIMIT :limit
        """), {"limit": limit}).fetchall()
    except Exception:
        logger.warning("Búsqueda de incidentes para RAG falló; se continúa sin incidentes", exc_info=True)
        db.rollback()
        return []

    return [
        {
            "id": str(row[0]),
            "title": row[1] or "Sin título",
            "status": row[2],
            # El prompt muestra una prioridad; el COP la expresa como severidad.
            "priority": row[3] or "?",
            "severity": row[3],
            "location": row[4],
            "risk_score": row[5] or 0,
            "created_at": str(row[6]) if row[6] else None,
        }
        for row in rows
    ]


def build_rag_context(
    db: Session,
    query: str,
    location_filter: Optional[str] = None,
    risk_filter: Optional[str] = None,
) -> RagContext:
    """Build RAG context by searching all relevant data sources."""
    query_embedding = get_embedding(query)

    events = search_similar_events(
        db, query_embedding, limit=5,
        min_risk=risk_filter, location_filter=location_filter,
    )
    alerts = search_recent_alerts(db, limit=5)
    incidents = search_active_incidents(db, limit=5)

    return RagContext(
        events=events,
        incidents=incidents,
        alerts=alerts,
        total_results=len(events) + len(incidents) + len(alerts),
    )


def format_context_for_llm(context: RagContext) -> str:
    """Format RAG context into a structured prompt for an LLM."""
    parts = []

    if context.events:
        parts.append("=== EVENTOS RELACIONADOS ===")
        for i, ev in enumerate(context.events, 1):
            parts.append(
                f"{i}. [{ev.get('risk_level', '?').upper()}] {ev.get('title', 'Sin título')}\n"
                f"   Tipo: {ev.get('type', 'N/A')} | Ubicación: {ev.get('location', 'N/A')}\n"
                f"   Riesgo: {ev.get('risk_score', 0)} | Menciones: {ev.get('mentions_count', 0)}\n"
                f"   Resumen: {ev.get('summary', 'N/A')}\n"
                f"   Similitud: {ev.get('similarity', 0)}"
            )

    if context.incidents:
        parts.append("\n=== INCIDENTES ACTIVOS ===")
        for i, inc in enumerate(context.incidents, 1):
            parts.append(
                f"{i}. [{inc.get('priority', '?').upper()}] {inc.get('title', 'Sin título')}\n"
                f"   Estado: {inc.get('status', 'N/A')} | Severidad: {inc.get('severity', 'N/A')}\n"
                f"   Ubicación: {inc.get('location', 'N/A')} | Riesgo: {inc.get('risk_score', 0)}"
            )

    if context.alerts:
        parts.append("\n=== ALERTAS RECIENTES ===")
        for i, al in enumerate(context.alerts, 1):
            parts.append(
                f"{i}. [{al.get('severity', '?').upper()}] {al.get('message', 'Sin mensaje')}\n"
                f"   Estado: {al.get('status', 'N/A')} | Riesgo: {al.get('risk_score', 0)}\n"
                f"   Fecha: {al.get('created_at', 'N/A')}"
            )

    if not parts:
        return "No se encontraron datos relevantes para la consulta."

    return "\n".join(parts)


def generate_answer_from_context(query: str, context_str: str) -> str:
    """Generate a structured answer from context (without external LLM).

    This provides a rule-based answer when no LLM is available.
    For production, integrate with an LLM API (OpenAI, Mistral, Llama).
    """

    lines = context_str.split("\n")
    event_count = 0
    alert_count = 0
    incident_count = 0
    high_risk_events = []

    for line in lines:
        if "[CRITICO]" in line or "[ALTO]" in line:
            high_risk_events.append(line.strip())
        if line.startswith("=== EVENTOS"):
            event_count = sum(1 for l in lines[lines.index(line)+1:] if l.startswith("===") is False and l.strip().startswith(("1.", "2.", "3.", "4.", "5.")))
        if line.startswith("=== ALERTAS"):
            alert_count = sum(1 for l in lines[lines.index(line)+1:] if l.startswith("===") is False and l.strip().startswith(("1.", "2.", "3.", "4.", "5.")))
        if line.startswith("=== INCIDENTES"):
            incident_count = sum(1 for l in lines[lines.index(line)+1:] if l.startswith("===") is False and l.strip().startswith(("1.", "2.", "3.", "4.", "5.")))

    parts = [f"Analizando datos para: \"{query}\""]
    parts.append(f"\nSe encontraron {event_count} eventos, {incident_count} incidentes activos y {alert_count} alertas recientes.")

    if high_risk_events:
        parts.append(f"\n⚠ ATENCIÓN: {len(high_risk_events)} eventos de alto/crítico riesgo detectados:")
        for ev in high_risk_events[:3]:
            parts.append(f"  → {ev}")

    if not high_risk_events and event_count > 0:
        parts.append("\nNo se detectaron eventos de riesgo crítico en los resultados.")

    parts.append("\nPara análisis con IA generativa, configure un proveedor LLM (OpenAI, Mistral, etc.).")

    return "\n".join(parts)


def rag_query(
    db: Session,
    query: str,
    location_filter: Optional[str] = None,
    risk_filter: Optional[str] = None,
) -> RagResponse:
    """Execute a RAG query: retrieve context + generate answer."""
    context = build_rag_context(db, query, location_filter, risk_filter)
    context_str = format_context_for_llm(context)
    answer = generate_answer_from_context(query, context_str)

    sources = []
    for ev in context.events:
        if ev.get("title"):
            sources.append(f"Evento #{ev['id']}: {ev['title']}")
    for inc in context.incidents:
        if inc.get("title"):
            sources.append(f"Incidente #{inc['id']}: {inc['title']}")

    return RagResponse(
        answer=answer,
        context=context,
        sources=sources,
    )
