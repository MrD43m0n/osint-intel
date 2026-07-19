from app.core.config import settings

REDIS_URL = settings.REDIS_URL

REDIS_KEYS = {
    "event_state": "osint:event:{event_id}",
    "risk_score": "osint:risk:{event_id}",
    "alert_queue": "osint:alerts:queue",
    "metrics": "osint:metrics:{metric_name}",
    "entity_graph": "osint:entity:{entity_type}:{entity_name}",
    "recent_events": "osint:events:recent",
}

TTL_EVENT_STATE = 3600 * 24  # 24h
TTL_RISK_SCORE = 3600 * 12   # 12h
