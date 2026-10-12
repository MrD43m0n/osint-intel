import re
import logging
from functools import lru_cache
from typing import Optional

from app.core.config import settings
from app.services.geo_service import (
    extract_peru_named_entities, extract_impact, detect_rumor,
    generate_summary, extract_keywords, operational_ranking,
)

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_spacy_nlp():
    """Carga perezosa del modelo spaCy. Devuelve ``None`` si no está disponible.

    Nunca lanza: si el flag está apagado, spaCy no está instalado o el modelo
    falta, el NLP cae al motor de expresiones regulares/diccionarios.
    """
    if not settings.NLP_USE_SPACY:
        return None
    try:
        import spacy

        return spacy.load(settings.SPACY_MODEL)
    except Exception as exc:  # pragma: no cover - depende del entorno
        logger.warning(
            "spaCy no disponible (modelo=%s, flag=%s): %s. Se usará regex.",
            settings.SPACY_MODEL, settings.NLP_USE_SPACY, exc,
        )
        return None


def extract_spacy_entities(text: str) -> dict:
    """Extrae entidades nombradas con spaCy usando ``nlp.pipe``.

    Devuelve ``{"language": str, "entities": list[dict], "engine": str}``.
    Si spaCy no está disponible, ``entities`` queda vacío y ``engine="regex"``.
    """
    nlp = _get_spacy_nlp()
    if nlp is None or not text:
        return {"language": "es", "entities": [], "engine": "regex"}

    doc = next(iter(nlp.pipe([text])))
    entities = [
        {"text": ent.text, "label": ent.label_}
        for ent in doc.ents
    ]
    language = getattr(doc, "lang_", None) or "es"
    return {"language": language, "entities": entities, "engine": "spacy"}


def _classify_event_type(text: str, nlp_result: dict) -> str:
    """Tipo de evento usando el clasificador existente (import diferido)."""
    try:
        from app.services.event_classifier import classify_event

        return classify_event(text, nlp_result)
    except Exception as exc:  # pragma: no cover - clasificador opcional
        logger.warning("No se pudo clasificar el evento: %s", exc)
        return "general"


def nlp_analyze(text: str, sources: list[str] = None, max_keywords: int = 10) -> dict:
    if not text or not text.strip():
        return {
            "summary": "",
            "keywords": [],
            "entities": {},
            "peru_entities": {},
            "impact": {"fatalities": 0, "injuries": 0, "material_damage": False},
            "rumor": {"is_rumor": False, "confidence": 0.0, "reasons": []},
            "operational_priority": {"priority": "routine", "score": 0.0, "factors": []},
            "language": "es",
            "entities_spacy": [],
            "event_type": "general",
            "nlp_engine": "regex",
        }

    summary = generate_summary(text, max_words=40)
    keywords = extract_keywords(text, max_keywords=max_keywords)
    peru_entities = extract_peru_named_entities(text)
    impact = extract_impact(text)
    rumor = detect_rumor(text, sources)
    operational = operational_ranking(text)

    result = {
        "summary": summary,
        "keywords": keywords,
        "entities": peru_entities,
        "peru_entities": peru_entities,
        "impact": impact,
        "rumor": rumor,
        "operational_priority": operational,
    }

    spacy_result = extract_spacy_entities(text)
    result["entities_spacy"] = spacy_result["entities"]
    result["language"] = spacy_result["language"]
    result["nlp_engine"] = spacy_result["engine"]
    result["event_type"] = _classify_event_type(text, result)

    return result


def analyze_entity_sentiment(text: str, entity: str) -> dict:
    """Análisis de sentimiento específico por entidad."""
    if not text or not entity:
        return {"entity": entity, "sentiment": "neutral", "score": 0.5}

    lower = text.lower()
    entity_lower = entity.lower()

    pos_context = re.findall(rf'.{{0,80}}{re.escape(entity_lower)}.{{0,80}}', lower)
    if not pos_context:
        return {"entity": entity, "sentiment": "neutral", "score": 0.5}

    pos_words = [
        "rescate", "ayuda", "controlado", "seguro", "estable", "mejora",
        "solución", "acuerdo", "apoyo", "rehabilitación",
    ]
    neg_words = [
        "peligro", "amenaza", "violencia", "daño", "destrucción", "colapso",
        "emergencia", "crisis", "riesgo", "grave", "peor", "tensión",
        "conflicto", "agresión",
    ]

    score = 0.5
    for ctx in pos_context:
        for w in pos_words:
            if w in ctx:
                score += 0.05
    for ctx in pos_context:
        for w in neg_words:
            if w in ctx:
                score -= 0.05

    score = max(0.0, min(1.0, score))

    if score >= 0.65:
        sentiment = "positive"
    elif score <= 0.35:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    return {
        "entity": entity,
        "sentiment": sentiment,
        "score": round(score, 3),
        "context": pos_context[0] if pos_context else "",
    }


def extract_geolocation(text: str) -> Optional[dict]:
    """Extrae coordenadas potenciales del texto."""
    if not text:
        return None

    coord_pattern = re.compile(
        r'(-?\d+\.?\d*)\s*[,;:\s]+\s*(-?\d+\.?\d*)'
    )
    coords_found = coord_pattern.findall(text)
    for lat_str, lng_str in coords_found:
        lat, lng = float(lat_str), float(lng_str)
        if -90 <= lat <= 90 and -180 <= lng <= 180:
            if (-20 <= lat <= 0) and (-85 <= lng <= -70):
                if len(lat_str.split('.')[-1]) >= 3 or len(lng_str.split('.')[-1]) >= 3:
                    return {"lat": lat, "lng": lng, "source": "text_coordinates"}

    km_pattern = re.compile(
        r'km\s*(\d+)\s*(?:de\s+)?(?:la\s+)?(panamericana|carretera central|vía de evitamiento|carretera|autopista)',
        re.IGNORECASE
    )
    km_match = km_pattern.search(text)
    if km_match:
        km_val = int(km_match.group(1))
        road = km_match.group(2).lower()
        approx_coords = _estimate_km_coordinates(road, km_val)
        if approx_coords:
            return {**approx_coords, "source": f"km{km_val}_{road}", "estimated": True}

    district_patterns = []
    from app.services.geo_service import PERU_DISTRICTS
    for d in PERU_DISTRICTS:
        if d in text.lower():
            district_patterns.append(d)

    from app.services.geo_service import PERU_HIGHWAYS
    for hw in PERU_HIGHWAYS:
        if hw in text.lower():
            district_patterns.append(hw)

    return None


def _estimate_km_coordinates(road: str, km: int) -> Optional[dict]:
    """Coordenadas aproximadas de puntos en carreteras principales."""
    road_base = {
        "panamericana norte": {"lat_base": -12.0, "lng_base": -77.0, "lat_per_km": 0.01, "lng_per_km": 0.001},
        "panamericana sur": {"lat_base": -12.5, "lng_base": -76.8, "lat_per_km": -0.008, "lng_per_km": -0.002},
        "carretera central": {"lat_base": -12.0, "lng_base": -77.0, "lat_per_km": 0.005, "lng_per_km": 0.015},
    }
    road_key = road.lower()
    for key, params in road_base.items():
        if key == road_key or key in road_key or road_key in key:
            return {
                "lat": round(params["lat_base"] + km * params["lat_per_km"], 4),
                "lng": round(params["lng_base"] + km * params["lng_per_km"], 4),
            }
    return None


def build_nlp_pipeline(text: str, sources: list[str] = None) -> dict:
    """Pipeline NLP completo."""
    analysis = nlp_analyze(text, sources)
    geolocation = extract_geolocation(text)

    result = {
        **analysis,
        "geolocation": geolocation,
        "text_length": len(text),
        "word_count": len(text.split()),
    }

    return result


# ── Backward compatibility ──────────────────────────────────

def analyze(text: str, sources: list[str] = None, title: str = None) -> dict:
    """Wrapper backward-compatible con la función analyze original."""
    return nlp_analyze(text, sources)


def resolve_coordinates(region: str = None, district: str = None, location: str = None) -> tuple[Optional[float], Optional[float]]:
    """Resuelve coordenadas desde región/distrito/localidad."""
    from app.utils.coords import resolve_coords
    return resolve_coords(region=region, district=district, location=location)


LOCATION_HIERARCHY: dict[str, dict] = {
    "lima": {"region": "Lima", "districts": ["miraflores", "san isidro", "barranco", "santiago de surco", "surquillo", "san borja", "la molina", "san miguel", "pueblo libre", "magdalena del mar", "jesús maría", "lince", "breña", "rimac", "el agustino", "san martín de porres", "comas", "independencia", "los olivos", "carabayllo", "puente piedra", "ventanilla", "mi perú", "callao", "san juan de miraflores", "villa el salvador", "villa maría del triunfo", "san juan de lurigancho", "ate", "chaclacayo", "lurigancho", "cieneguilla", "pachacamac", "san bartolo", "santa maría del mar", "punta hermosa", "punta negra", "santa rosa", "ancón", "santa anita"]},
    "arequipa": {"region": "Arequipa", "districts": ["arequipa", "paucarpata", "cayma", "cerro colorado", "yanahuara", "sachaaca", "miraflores", "mariano melgar", "jose luis bustamante y rivero"]},
    "cusco": {"region": "Cusco", "districts": ["cusco", "wánchaq", "santiago", "san jerónimo", "san sebastián"]},
    "trujillo": {"region": "La Libertad", "districts": ["trujillo", "el porvenir", "víctor larco", "huanchaco", "moche", "salaverry", "laredo", "florencia de mora", "la esperanza"]},
    "piura": {"region": "Piura", "districts": ["piura", "castilla", "catacaos", "veintiséis de octubre"]},
    "chiclayo": {"region": "Lambayeque", "districts": ["chiclayo", "josé leonardo ortiz", "la victoria", "pimentel", "reque", "monsefú"]},
    "ica": {"region": "Ica", "districts": ["ica", "chincha", "pisco"]},
    "huancayo": {"region": "Junín", "districts": ["huancayo", "el tambo", "chilca"]},
    "puno": {"region": "Puno", "districts": ["puno", "juliaca", "san román"]},
    "iquitos": {"region": "Loreto", "districts": ["iquitos", "belén", "punchana", "san juan bautista"]},
}
