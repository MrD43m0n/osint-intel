from app.services.correlation.engine import CorrelationEngine, CorrelationConfig, v1_engine, v2_engine
from app.services.correlation.signals import (
    correlate_semantic, correlate_temporal, correlate_spatial,
    correlate_by_entities, correlate_by_narrative, correlate_by_source,
    correlate_by_type, correlate_by_infrastructure, correlate_by_route,
    normalize_text, text_hash, SIGNAL_FUNCTIONS,
)

__all__ = [
    "CorrelationEngine", "CorrelationConfig", "v1_engine", "v2_engine",
    "correlate_semantic", "correlate_temporal", "correlate_spatial",
    "correlate_by_entities", "correlate_by_narrative", "correlate_by_source",
    "correlate_by_type", "correlate_by_infrastructure", "correlate_by_route",
    "normalize_text", "text_hash", "SIGNAL_FUNCTIONS",
]
