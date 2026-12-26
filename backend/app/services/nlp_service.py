import re
import logging
from typing import Optional

from app.services.geo_service import (
    extract_peru_named_entities, extract_impact, detect_rumor,
    generate_summary, extract_keywords, operational_ranking,
)
from app.utils.text_cleaner import normalize_for_match

logger = logging.getLogger(__name__)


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
        }

    summary = generate_summary(text, max_words=40)
    keywords = extract_keywords(text, max_keywords=max_keywords)
    peru_entities = extract_peru_named_entities(text)
    impact = extract_impact(text)
    rumor = detect_rumor(text, sources)
    operational = operational_ranking(text)

    return {
        "summary": summary,
        "keywords": keywords,
        "entities": peru_entities,
        "peru_entities": peru_entities,
        "impact": impact,
        "rumor": rumor,
        "operational_priority": operational,
    }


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
    """Análisis que consumen el pipeline de streaming, `/raw-items/ingest-demo` y `/nlp/analyze`.

    Añade a `nlp_analyze` el idioma, el tipo de evento y la ubicación. El lugar citado en `title`
    tiene prioridad sobre los del resto del texto.
    """
    # Import diferido: event_classifier importa este módulo.
    from app.services.event_classifier import classify_event

    result = nlp_analyze(text, sources)
    return {
        **result,
        "language": "es",  # todas las fuentes se consultan en español; no hay detección de idioma
        "event_type": classify_event(text or "", result),
        **extract_location(text, title),
    }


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

# Departamentos con coordenadas que no están en LOCATION_HIERARCHY.
_OTHER_REGIONS = (
    "Ayacucho", "Huánuco", "Tacna", "Moquegua", "Madre de Dios", "Ucayali", "Áncash", "Cajamarca",
)

# Distritos que también son palabras comunes o lugares de fuera: solo cuentan si el texto ya nombra
# su región y van precedidos de "en" o "distrito de".
_AMBIGUOUS_DISTRICTS = {
    "ate", "barranco", "castilla", "chilca", "el porvenir", "el tambo", "independencia",
    "la esperanza", "la victoria", "san bartolo", "san miguel", "santa rosa", "santiago",
}


def _build_place_patterns():
    regions, districts = [], []
    for city, data in LOCATION_HIERARCHY.items():
        region = data["region"]
        regions.append((re.compile(rf"\b{re.escape(normalize_for_match(city))}\b"), region, city.title()))
        name = normalize_for_match(region)
        if name != normalize_for_match(city):
            # "la libertad" también es un sustantivo: se exige contexto de lugar.
            prefix = r"\b(?:en|region|departamento de) " if name == "la libertad" else r"\b"
            regions.append((re.compile(rf"{prefix}{re.escape(name)}\b"), region, region))
        for district in data["districts"]:
            key = normalize_for_match(district)
            if key == normalize_for_match(city):
                continue
            ambiguous = key in _AMBIGUOUS_DISTRICTS
            prefix = r"\b(?:en|distrito de) " if ambiguous else r"\b"
            pattern = re.compile(rf"{prefix}{re.escape(key)}\b")
            districts.append((pattern, region, district.title(), ambiguous))
    for region in _OTHER_REGIONS:
        regions.append((re.compile(rf"\b{re.escape(normalize_for_match(region))}\b"), region, region))
    # Los nombres largos primero: "San Juan de Lurigancho" antes que "Lurigancho".
    districts.sort(key=lambda d: len(d[2]), reverse=True)
    return regions, districts


_REGION_PATTERNS, _DISTRICT_PATTERNS = _build_place_patterns()


def extract_location(text: str, title: str = None) -> dict:
    """Primer lugar conocido que se menciona, con los nombres que usan los filtros de `/events`.

    Devuelve `location`, `region` y `district`; los tres son None si no se reconoce ningún lugar.
    """
    region = location = None
    sources = [normalize_for_match(part) for part in (title, text) if part]

    for part in sources:
        found = [
            (match.start(), reg, place)
            for pattern, reg, place in _REGION_PATTERNS
            if (match := pattern.search(part))
        ]
        if found:
            _, region, location = min(found)
        for pattern, reg, district, ambiguous in _DISTRICT_PATTERNS:
            if ambiguous and region is None:
                continue
            if region in (None, reg) and pattern.search(part):
                return {"location": location or reg, "region": reg, "district": district}
        if region:
            break

    if region and len(sources) > 1:
        # El título dio la región; el distrito puede venir en el cuerpo.
        for pattern, reg, district, _ in _DISTRICT_PATTERNS:
            if reg == region and pattern.search(sources[1]):
                return {"location": location, "region": region, "district": district}

    return {"location": location, "region": region, "district": None}
