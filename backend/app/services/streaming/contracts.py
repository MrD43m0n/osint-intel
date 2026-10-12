"""Contratos de los mensajes que circulan por los topics de Kafka.

Cada topic tiene un modelo Pydantic que describe la forma esperada del
mensaje. Los consumidores construyen y validan con estos modelos para que
un cambio de forma no provoque un ``KeyError`` silencioso, sino un fallo
controlado que se puede derivar a la cola de descartes (DLQ).
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)


class RawItemMessage(BaseModel):
    """Mensaje del topic ``raw-items`` (entrada del pipeline)."""

    id: Optional[Any] = None
    title: str = ""
    content: str = ""
    source: Optional[str] = None
    url: Optional[str] = None
    pipeline_trace_id: Optional[str] = None


class NlpResultMessage(BaseModel):
    """Mensaje del topic ``nlp-results`` (salida de NLP)."""

    raw_item_id: Optional[Any] = None
    title: str = ""
    content: str = ""
    source: Optional[str] = None
    url: Optional[str] = None
    language: str = "es"
    entities: dict = Field(default_factory=dict)
    entities_spacy: list = Field(default_factory=list)
    keywords: list = Field(default_factory=list)
    summary: str = ""
    event_type: str = "general"
    nlp_engine: str = "regex"
    location: Optional[str] = None
    region: Optional[str] = None
    district: Optional[str] = None
    pipeline_trace_id: Optional[str] = None


class EventResultMessage(BaseModel):
    """Mensaje del topic ``event-results`` (evento persistido)."""

    event_id: int
    title: str = ""
    type: str = "general"
    summary: str = ""
    location: Optional[str] = None
    mentions_count: int = 1
    source_diversity: int = 1
    source: str = "unknown"
    nlp_data: dict = Field(default_factory=dict)
    pipeline_trace_id: Optional[str] = None


class RiskResultMessage(BaseModel):
    """Mensaje del topic ``risk-results`` (riesgo calculado)."""

    event_id: int
    title: str = ""
    risk_score: float = 0.0
    risk_level: str = "bajo"
    pipeline_trace_id: Optional[str] = None
    signals: dict = Field(default_factory=dict)


class AlertMessage(BaseModel):
    """Mensaje del topic ``alerts`` (alerta publicada)."""

    event_id: Optional[int] = None
    severity: str = "bajo"
    risk_score: Optional[float] = None
    message: str = ""
    timestamp: Optional[str] = None


_MODELS: dict[str, type[BaseModel]] = {
    "raw_items": RawItemMessage,
    "nlp_results": NlpResultMessage,
    "event_results": EventResultMessage,
    "risk_results": RiskResultMessage,
    "alerts": AlertMessage,
}


def validate(topic_key: str, payload: dict) -> Optional[BaseModel]:
    """Valida ``payload`` contra el contrato del topic.

    Devuelve el modelo o ``None`` si no cumple el contrato (el llamador
    decide si derivar a DLQ).
    """
    model = _MODELS.get(topic_key)
    if model is None:
        logger.error("Contrato desconocido para topic_key=%s", topic_key)
        return None
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        logger.error("Mensaje inválido en topic '%s': %s", topic_key, exc)
        return None


def event_type_from(nlp_result: dict, text: str = "") -> str:
    """Determina el tipo de evento a partir del resultado NLP.

    Prefiere la clave ``event_type`` si el NLP la entrega; en caso contrario
    recurre al clasificador por palabras clave. Nunca lanza.
    """
    event_type = (nlp_result or {}).get("event_type")
    if event_type:
        return str(event_type)
    try:
        from app.services.event_classifier import classify_event

        return classify_event(text or "", nlp_result or {})
    except Exception as exc:  # pragma: no cover - clasificador opcional
        logger.warning("No se pudo clasificar el evento, usando 'general': %s", exc)
        return "general"
