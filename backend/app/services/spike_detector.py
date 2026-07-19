from sqlalchemy.orm import Session
from datetime import timedelta
from app.utils.time_utils import utcnow

from app.models.event import Event
from app.core.config import settings

# -----------------------------
# CONFIGURACIÓN BASELINE (Configurable)
# -----------------------------
WINDOW_1H = settings.SPIKE_WINDOW_HOURS
WINDOW_6H = settings.SPIKE_BASELINE_HOURS
SPIKE_THRESHOLD = settings.SPIKE_THRESHOLD

# -----------------------------
# SPIKE DETECTION (CALIBRADO)
# -----------------------------
def detect_spike(db: Session, event_type: str = None, location: str = None):

    now = utcnow()
    window_1h = now - timedelta(hours=WINDOW_1H)
    window_6h = now - timedelta(hours=WINDOW_6H)

    query_base = db.query(Event)
    if event_type:
        query_base = query_base.filter(Event.type == event_type)
    if location:
        query_base = query_base.filter(Event.location == location)

    recent_count = query_base.filter(Event.last_updated_at >= window_1h).count()

    baseline_count = query_base.filter(Event.last_updated_at >= window_6h).count()

    baseline_avg = baseline_count / WINDOW_6H if baseline_count > 0 else 1

    spike_ratio = recent_count / (baseline_avg + 1)

    normalized_spike = min(spike_ratio / 5, 1.0)

    return {
        "recent": recent_count,
        "baseline": round(baseline_avg, 2),
        "spike_score": round(normalized_spike, 3),
        "is_spike": normalized_spike > SPIKE_THRESHOLD
    }
