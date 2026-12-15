from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST

from app.core.metrics import metrics

router = APIRouter(tags=["Metrics"])


@router.get(
    "/metrics",
    summary="Exponer métricas en formato Prometheus",
    description="""Exposición de métricas en formato Prometheus (text exposition format).

Endpoint pensado para scraping por Prometheus: sin autenticación JWT y excluido del rate limiting
agresivo (ver `app.core.rate_limiter.rate_limit_middleware`).""",
)
def prometheus_metrics() -> Response:
    """Exposición de métricas en formato Prometheus (text exposition format).

    Endpoint pensado para scraping por Prometheus: sin autenticación JWT y
    excluido del rate limiting agresivo (ver app.core.rate_limiter).
    """
    return Response(content=metrics.export_prometheus(), media_type=CONTENT_TYPE_LATEST)
