from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import uuid

from app.core.database import get_db
from app.core.auth import require_role, require_write_role
from app.core.rate_limiter import rate_limiter
from app.core.kafka_producer import produce
from app.core.redis_cache import cache
from app.core.tracing import inject_trace_context_as_kafka_headers
from app.services.ingestion_service import generate_demo_items, save_items, ingest_real_to_kafka
from app.services.nlp_service import analyze
from app.services.event_engine import process_event
from app.utils.content_hash import compute_content_hash

# PR-07: ingesta y procesamiento exigen rol analyst; los viewer solo leen.
router = APIRouter(prefix="/raw-items", tags=["Raw Items"], dependencies=[Depends(require_write_role("analyst"))])


@router.post(
    "/ingest-demo",
    response_model=dict,
    dependencies=[Depends(require_role("admin"))],  # PR-07: solo admin
    summary="Generar e ingerir ítems demo sincrónicamente (sin Kafka)",
    description="""Genera 10 ítems sintéticos, los guarda como `raw_items` y los procesa de forma
síncrona (NLP + extracción de eventos) en la misma request, sin pasar por Kafka.

Pensado para pruebas/demos del pipeline sin infraestructura de streaming. Requiere autenticación
(cualquier rol). Rate limit propio: 5 solicitudes / min (clave `ingest-demo`, compartida entre todos
los usuarios autenticados, ver `app.core.rate_limiter.rate_limiter`).""",
    responses={
        200: {
            "description": "Ítems generados y eventos procesados correctamente",
            "content": {
                "application/json": {
                    "example": {
                        "raw_items_created": 10,
                        "events_processed": 10,
                        "events": [
                            {
                                "event_id": 341,
                                "title": "Sismo de magnitud 4.5 reportado en Ica",
                                "risk_level": "medio",
                                "mentions": 1,
                            }
                        ],
                    }
                }
            },
        },
        429: {
            "description": "Demasiadas solicitudes a este endpoint (límite: 5/min)",
            "content": {
                "application/json": {
                    "example": {"detail": "Demasiadas solicitudes"}
                }
            },
        },
    },
)
def ingest_demo(db: Session = Depends(get_db)):
    if not rate_limiter.check("ingest-demo", max_requests=5, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")

    items = generate_demo_items(10)
    saved_items = save_items(db, items)

    events_created = []

    for item in saved_items:
        text = f"{item.title} {item.content}"

        nlp_result = analyze(text, title=item.title)

        event_type = nlp_result.get("event_type", "general")

        event = process_event(
            db=db,
            title=item.title,
            event_type=event_type,
            summary=nlp_result.get("summary", text[:200]),
            location=nlp_result.get("location"),
            region=nlp_result.get("region"),
            district=nlp_result.get("district"),
            pipeline_trace_id=item.pipeline_trace_id,
        )
        if event is None:  # process_event ya registró el error
            continue

        events_created.append({
            "event_id": event.id,
            "title": event.title,
            "risk_level": event.risk_level,
            "mentions": event.mentions_count,
        })

    return {
        "raw_items_created": len(saved_items),
        "events_processed": len(events_created),
        "events": events_created,
    }


@router.post(
    "/ingest-stream",
    response_model=dict,
    summary="Generar ítems demo y publicarlos en Kafka (pipeline de streaming)",
    description="""Genera 10 ítems sintéticos y los publica en el tópico `raw_items` de Kafka para que
sigan el pipeline normal de streaming (NLP → eventos → correlación → riesgo), propagando el contexto de
tracing (OpenTelemetry) como headers del mensaje Kafka.

Requiere autenticación (cualquier rol). Rate limit propio: 5 solicitudes / min (clave `ingest-stream`).
Si Kafka no está disponible, no lanza error: responde con `status="kafka_unavailable"` y `items_sent=0`.""",
    responses={
        200: {
            "description": "Ítems publicados en Kafka (o `kafka_unavailable` si el broker no responde)",
            "content": {
                "application/json": {
                    "example": {
                        "status": "queued",
                        "items_sent": 10,
                        "pipeline": "kafka-streaming",
                    }
                }
            },
        },
        429: {
            "description": "Demasiadas solicitudes a este endpoint (límite: 5/min)",
            "content": {
                "application/json": {
                    "example": {"detail": "Demasiadas solicitudes"}
                }
            },
        },
    },
)
def ingest_stream():
    if not rate_limiter.check("ingest-stream", max_requests=5, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")

    items = generate_demo_items(10)

    sent = 0
    for item in items:
        item["pipeline_trace_id"] = str(uuid.uuid4())
        item["content_hash"] = compute_content_hash(item, "title", "content", "source")
        # Reusa el span activo de FastAPI (auto-instrumentado por setup_tracing)
        # para que el trace del pipeline arranque desde esta request HTTP.
        outgoing_headers = inject_trace_context_as_kafka_headers()
        if produce("raw_items", item, headers=outgoing_headers):
            sent += 1

    return {
        "status": "queued" if sent > 0 else "kafka_unavailable",
        "items_sent": sent,
        "pipeline": "kafka-streaming",
    }


@router.post(
    "/ingest-real",
    response_model=dict,
    summary="Disparar la ingesta real de fuentes OSINT hacia Kafka",
    description="""Dispara la ingesta de fuentes OSINT reales (scrapers/APIs configurados en
`ingestion_service.ingest_real_to_kafka`) y publica los ítems resultantes en Kafka.

Requiere autenticación (cualquier rol). Rate limit propio: 2 solicitudes / min (clave `ingest-real`),
más restrictivo que los endpoints demo por el costo de golpear fuentes externas reales.""",
    responses={
        200: {
            "description": "Ingesta real ejecutada y resultado agregado de la recolección",
            "content": {
                "application/json": {
                    "example": {
                        "status": "ok",
                        "total_collected": 47,
                        "sent_to_kafka": 32,
                    }
                }
            },
        },
        429: {
            "description": "Demasiadas solicitudes a este endpoint (límite: 2/min)",
            "content": {
                "application/json": {
                    "example": {"detail": "Demasiadas solicitudes"}
                }
            },
        },
    },
)
def ingest_real():
    if not rate_limiter.check("ingest-real", max_requests=2, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")
    return ingest_real_to_kafka()


@router.get(
    "/alerts/realtime",
    response_model=dict,
    summary="Consumir alertas en tiempo real generadas por el pipeline",
    description="""Extrae (pop, destructivo) hasta 20 alertas pendientes acumuladas en Redis por el
pipeline de streaming (producidas por el motor de riesgo/correlación en vivo).

Requiere autenticación (cualquier rol). Cada llamada consume las alertas devueltas: no quedan
disponibles para una siguiente lectura.""",
    responses={
        200: {
            "description": "Alertas pendientes extraídas de la cola (puede venir vacía)",
            "content": {
                "application/json": {
                    "example": {
                        "alerts": [
                            {
                                "event_id": 341,
                                "severity": "alto",
                                "risk_score": 0.82,
                                "message": "Evento Sismo de magnitud 4.5 en Ica clasificado como ALTO",
                                "timestamp": "2026-02-01T09:15:00Z",
                            }
                        ],
                        "count": 1,
                    }
                }
            },
        }
    },
)
def get_realtime_alerts():
    alerts = cache.pop_alerts(count=20)
    return {
        "alerts": alerts,
        "count": len(alerts),
    }


@router.get(
    "/events/{event_id}/risk",
    response_model=dict,
    summary="Consultar el estado y riesgo cacheados de un evento",
    description="""Devuelve el estado de pipeline (`state`) y el score de riesgo (`risk`) cacheados en
Redis para un evento, calculados por el motor de riesgo en vivo (`risk_engine`).

Requiere autenticación (cualquier rol). No valida que `event_id` exista: si no hay datos en caché,
`state` y `risk` se devuelven como `null`/vacío sin lanzar error.""",
    responses={
        200: {
            "description": "Estado y riesgo cacheados para el evento (o `null` si no hay datos en caché)",
            "content": {
                "application/json": {
                    "example": {
                        "event_id": 341,
                        "state": {
                            "title": "Sismo de magnitud 4.5 reportado en Ica",
                            "type": "sismo",
                            "mentions": 3,
                            "updated_at": "2026-02-01T09:12:00Z",
                        },
                        "risk": {
                            "score": 0.82,
                            "level": "alto",
                            "signals": {"mentions_1h": 3, "is_spike": True},
                        },
                    }
                }
            },
        }
    },
)
def get_event_risk(event_id: int):
    state = cache.get_event_state(event_id)
    risk = cache.get_risk_score(event_id)
    return {
        "event_id": event_id,
        "state": state,
        "risk": risk,
    }
