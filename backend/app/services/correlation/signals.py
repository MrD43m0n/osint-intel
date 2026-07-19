import hashlib
import json
import re
from math import radians, sin, cos, sqrt, atan2

from app.utils.vector_utils import json_to_vector
from app.utils.time_utils import utcnow

R_EARTH_KM = 6371

def _cosine_similarity(a, b):
    try:
        from app.services.embedding_service import cosine_similarity as _cos
        return _cos(a, b)
    except Exception:
        import numpy as np
        a_arr = np.array(a)
        b_arr = np.array(b)
        dot = np.dot(a_arr, b_arr)
        norm = np.linalg.norm(a_arr) * np.linalg.norm(b_arr)
        return float(dot / norm) if norm else 0.0

def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def text_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode()).hexdigest()

def correlate_semantic(event_a, event_b) -> float:
    if not getattr(event_a, "embedding", None) or not getattr(event_b, "embedding", None):
        return 0.0
    try:
        emb_a = json_to_vector(event_a.embedding)
        emb_b = json_to_vector(event_b.embedding)
        return _cosine_similarity(emb_a, emb_b)
    except Exception:
        return 0.0

def correlate_temporal(event_a, event_b, max_minutes: int = 120) -> float:
    t1 = getattr(event_a, "created_at", None) or utcnow()
    t2 = getattr(event_b, "created_at", None) or utcnow()
    diff = abs((t1 - t2).total_seconds()) / 60
    if diff > max_minutes:
        return 0.0
    return 1.0 - (diff / max_minutes)

def correlate_spatial(event_a, event_b, max_km: float = 10.0) -> float:
    lat1, lng1 = getattr(event_a, "lat", None), getattr(event_a, "lng", None)
    lat2, lng2 = getattr(event_b, "lat", None), getattr(event_b, "lng", None)
    if not (lat1 and lng1 and lat2 and lng2):
        return 0.0
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lng1, lat2, lng2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    dist = R_EARTH_KM * c
    if dist > max_km:
        return 0.0
    return 1.0 - (dist / max_km)

def _get_entity_set(event):
    try:
        data = getattr(event, "entities_json", None) or {}
        if isinstance(data, str):
            data = json.loads(data)
        persons = set(data.get("PERSON", []))
        orgs = set(data.get("ORG", []))
        locs = set(data.get("GPE", []))
        return persons | orgs | locs
    except Exception:
        return set()

def correlate_by_entities(event_a, event_b) -> float:
    ents_a = _get_entity_set(event_a)
    ents_b = _get_entity_set(event_b)
    if not ents_a or not ents_b:
        return 0.0
    intersection = ents_a & ents_b
    union = ents_a | ents_b
    return len(intersection) / len(union) if union else 0.0

NARRATIVE_STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "en", "de", "que", "y", "a",
    "por", "con", "se", "del", "al", "su", "para", "es", "como", "más",
    "mas", "pero", "sus", "le", "ya", "este", "entre", "fue", "han", "tras",
}

def _get_keywords(event):
    text = f"{getattr(event, 'title', '') or ''} {getattr(event, 'summary', '') or ''}".lower()
    tokens = text.split()
    return {t for t in tokens if len(t) > 3 and t not in NARRATIVE_STOPWORDS}

def correlate_by_narrative(event_a, event_b) -> float:
    kw_a = _get_keywords(event_a)
    kw_b = _get_keywords(event_b)
    if not kw_a or not kw_b:
        return 0.0
    intersection = kw_a & kw_b
    union = kw_a | kw_b
    return len(intersection) / len(union) if union else 0.0

def correlate_by_source(event_a, event_b) -> float:
    source_a = getattr(event_a, "source", "") or ""
    source_b = getattr(event_b, "source", "") or ""
    if not source_a or not source_b:
        return 0.0
    return 1.0 if source_a.lower() == source_b.lower() else 0.0

def correlate_by_type(event_a, event_b) -> float:
    type_a = getattr(event_a, "type", "") or ""
    type_b = getattr(event_b, "type", "") or ""
    if not type_a or not type_b:
        return 0.0
    return 1.0 if type_a == type_b else 0.0

INFRA_KEYWORDS = {"hospital", "colegio", "base", "comisaria", "aeropuerto", "puerto", "central", "puente", "mercado"}

def correlate_by_infrastructure(event_a, event_b) -> float:
    text_a = f"{getattr(event_a, 'title', '') or ''} {getattr(event_a, 'summary', '') or ''}".lower()
    text_b = f"{getattr(event_b, 'title', '') or ''} {getattr(event_b, 'summary', '') or ''}".lower()
    infra_a = {kw for kw in INFRA_KEYWORDS if kw in text_a}
    infra_b = {kw for kw in INFRA_KEYWORDS if kw in text_b}
    if not infra_a or not infra_b:
        return 0.0
    intersection = infra_a & infra_b
    union = infra_a | infra_b
    return len(intersection) / len(union) if union else 0.0

ROUTE_KEYWORDS = {"panamericana", "carretera", "via", "ruta", "autopista", "km", "tramo"}

def correlate_by_route(event_a, event_b) -> float:
    text_a = f"{getattr(event_a, 'title', '') or ''} {getattr(event_a, 'summary', '') or ''}".lower()
    text_b = f"{getattr(event_b, 'title', '') or ''} {getattr(event_b, 'summary', '') or ''}".lower()
    route_a = {kw for kw in ROUTE_KEYWORDS if kw in text_a}
    route_b = {kw for kw in ROUTE_KEYWORDS if kw in text_b}
    if not route_a or not route_b:
        return 0.0
    intersection = route_a & route_b
    union = route_a | route_b
    return len(intersection) / len(union) if union else 0.0

SIGNAL_FUNCTIONS = {
    "semantic": correlate_semantic,
    "temporal": correlate_temporal,
    "spatial": correlate_spatial,
    "entities": correlate_by_entities,
    "narrative": correlate_by_narrative,
    "source": correlate_by_source,
    "event_type": correlate_by_type,
    "infrastructure": correlate_by_infrastructure,
    "route": correlate_by_route,
}
