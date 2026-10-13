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

from app.core.config import settings
from app.services.embedding_service import get_embedding, cosine_similarity

logger = logging.getLogger(__name__)

# Presencia de pgvector (no se instala: sólo se detecta). Se resuelve una vez.
_VECTOR_EXT_CACHE: Optional[bool] = None


def _vector_extension_available(db: Session) -> bool:
    """True si la extensión ``vector`` existe en Postgres. Nunca lanza."""
    global _VECTOR_EXT_CACHE
    if _VECTOR_EXT_CACHE is not None:
        return _VECTOR_EXT_CACHE
    try:
        row = db.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        ).fetchone()
        _VECTOR_EXT_CACHE = row is not None
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        _VECTOR_EXT_CACHE = False
    return _VECTOR_EXT_CACHE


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
    fuentes: list[str] = field(default_factory=list)
    mode: str = "plantilla"
    notice: Optional[str] = None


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
    if not _vector_extension_available(db):
        return _fallback_search_events(db, query_embedding, limit)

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
                   1 - (embedding::vector <=> :embedding::vector) AS similarity
            FROM events
            WHERE {where_sql}
            ORDER BY embedding::vector <=> :embedding::vector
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
        try:
            db.rollback()
        except Exception:
            pass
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
        LIMIT :scan_limit
    """), {"scan_limit": settings.RAG_RECENT_EVENTS_LIMIT}).fetchall()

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
    rows = db.execute(text("""
        SELECT id, incident_type, title, status, severity, location_text,
               risk_score, created_at
        FROM cop_incidents
        WHERE deleted_at IS NULL
          AND status NOT IN ('cerrado', 'descartado', 'resuelto', 'closed', 'discarded', 'resolved')
        ORDER BY
            CASE severity WHEN 'critico' THEN 0 WHEN 'alto' THEN 1 WHEN 'medio' THEN 2 ELSE 3 END,
            risk_score DESC NULLS LAST
        LIMIT :limit
    """), {"limit": limit}).fetchall()

    return [
        {
            "id": str(row[0]),
            "type": row[1],
            "title": row[2],
            "status": row[3],
            "severity": row[4],
            "location": row[5],
            "risk_score": row[6],
            "created_at": str(row[7]) if row[7] else None,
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
    try:
        query_embedding = get_embedding(query)
    except Exception as e:
        logger.warning("Embedding generation failed, using zero vector: %s", e)
        query_embedding = np.zeros(384)

    try:
        events = search_similar_events(
            db, query_embedding, limit=5,
            min_risk=risk_filter, location_filter=location_filter,
        )
    except Exception as e:
        logger.warning("Event search failed: %s", e)
        _safe_rollback(db)
        events = []

    try:
        alerts = search_recent_alerts(db, limit=5)
    except Exception as e:
        logger.warning("Alert search failed: %s", e)
        _safe_rollback(db)
        alerts = []

    try:
        incidents = search_active_incidents(db, limit=5)
    except Exception as e:
        logger.warning("Incident search failed: %s", e)
        _safe_rollback(db)
        incidents = []

    return RagContext(
        events=events,
        incidents=incidents,
        alerts=alerts,
        total_results=len(events) + len(incidents) + len(alerts),
    )


def _safe_rollback(db: Session) -> None:
    try:
        db.rollback()
    except Exception:
        pass


def format_context_for_llm(context: RagContext) -> str:
    """Format RAG context into a structured prompt for an LLM."""
    parts = []

    if context.events:
        parts.append("=== EVENTOS RELACIONADOS ===")
        for i, ev in enumerate(context.events, 1):
            parts.append(
                f"{i}. [{str(ev.get('risk_level') or '?').upper()}] {ev.get('title', 'Sin título')}\n"
                f"   Tipo: {ev.get('type', 'N/A')} | Ubicación: {ev.get('location', 'N/A')}\n"
                f"   Riesgo: {ev.get('risk_score', 0)} | Menciones: {ev.get('mentions_count', 0)}\n"
                f"   Resumen: {ev.get('summary', 'N/A')}\n"
                f"   Similitud: {ev.get('similarity', 0)}"
            )

    if context.incidents:
        parts.append("\n=== INCIDENTES ACTIVOS ===")
        for i, inc in enumerate(context.incidents, 1):
            parts.append(
                f"{i}. [{str(inc.get('severity', '?')).upper()}] {inc.get('title', 'Sin título')}\n"
                f"   Tipo: {inc.get('type', 'N/A')} | Estado: {inc.get('status', 'N/A')}\n"
                f"   Ubicación: {inc.get('location', 'N/A')} | Riesgo: {inc.get('risk_score', 0)}"
            )

    if context.alerts:
        parts.append("\n=== ALERTAS RECIENTES ===")
        for i, al in enumerate(context.alerts, 1):
            parts.append(
                f"{i}. [{str(al.get('severity') or '?').upper()}] {al.get('message', 'Sin mensaje')}\n"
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
    context = RagContext()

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
    from app.services.llm_client import generate_with_llm

    context = build_rag_context(db, query, location_filter, risk_filter)
    context_str = format_context_for_llm(context)
    fallback_answer = generate_answer_from_context(query, context_str)
    llm_result = generate_with_llm(query, context_str, fallback_answer)

    sources = []
    fuentes = []
    for ev in context.events:
        if ev.get("title"):
            sources.append(f"Evento #{ev['id']}: {ev['title']}")
        if ev.get("id") is not None:
            fuentes.append(f"evento:{ev['id']}")
    for inc in context.incidents:
        if inc.get("title"):
            sources.append(f"Incidente #{inc['id']}: {inc['title']}")
        if inc.get("id") is not None:
            fuentes.append(f"incidente:{inc['id']}")

    return RagResponse(
        answer=llm_result.answer,
        context=context,
        sources=sources,
        fuentes=fuentes,
        mode=llm_result.mode,
        notice=llm_result.notice,
    )
