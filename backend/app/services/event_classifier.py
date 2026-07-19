from typing import Optional
import numpy as np
from app.services.nlp_service import analyze
from app.services.embedding_service import get_embedding, cosine_similarity

EVENT_TYPE_KEYWORDS: dict[str, list[str]] = {
    "security": [
        "seguridad", "crimen", "delito", "robo", "asalto", "homicidio", "violencia",
        "terrorismo", "explosión", "bomba", "tiroteo", "secuestro", "extorsión",
        "contrabando", "narcotráfico", "disparo", "ataque", "amenaza", "peligro",
    ],
    "natural_disaster": [
        "terremoto", "sismo", "temblor", "inundación", "lluvia", "tormenta",
        "huayco", "deslizamiento", "incendio", "sequía", "emergencia", "desastre",
        "fenómeno", "catástrofe", "océano", "mar", "tsunami", "ventisca",
    ],
    "social_event": [
        "protesta", "manifestación", "huelga", "marcha", "paro", "movilización",
        "bloqueo", "disturbio", "toma", "reclamo", "demanda", "social", "conflicto",
        "cidudadano", "población", "manifestante", "trabajador", "sindicato",
    ],
    "organizational_event": [
        "empresa", "corporación", "negocio", "mercado", "economía", "finanza",
        "banca", "inversión", "bolsa", "acciones", "quiebra", "fusion", "adquisición",
        "ejecutivo", "gerente", "directivo", "reunión", "conferencia",
    ],
}

CATEGORY_PROTOTYPES = {
    "security": "crimen robo homicidio violencia terrorismo ataque amenaza seguridad asalto narco",
    "natural_disaster": "terremoto sismo inundacion incendio desastre natural emergencia lluvia huaico",
    "social_event": "protesta huelga marcha manifestacion paro movilizacion social bloqueo sindicato",
    "organizational_event": "empresa corporacion inversion economia negocio finanzas banca ejecutivo",
    "general": "noticia informacion reporte comunicado actualidad diario",
}


def classify_event(text: str, nlp_result: Optional[dict] = None) -> str:
    if nlp_result is None:
        nlp_result = analyze(text)

    text_lower = text.lower()

    scores: dict[str, int] = {}
    for event_type, keywords in EVENT_TYPE_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        entities = nlp_result.get("entities", {})
        if event_type == "security" and any(entities.get(e) for e in ("PER", "ORG")):
            score += 1
        scores[event_type] = score

    if not any(scores.values()):
        return "general"

    return max(scores, key=scores.get)


def classify_event_batch(items: list[dict]) -> list[str]:
    results: list[str] = []
    for item in items:
        text = f"{item.get('title', '')} {item.get('content', '')}"
        event_type = classify_event(text)
        results.append(event_type)
    return results


def zero_shot_classify(text: str) -> tuple[str, float]:
    if not text or not text.strip():
        return "general", 0.0

    text_emb = get_embedding(text)
    if text_emb is None or np.linalg.norm(text_emb) == 0:
        return "general", 0.0

    best_cat = "general"
    best_score = 0.0
    for cat, desc in CATEGORY_PROTOTYPES.items():
        cat_emb = get_embedding(desc)
        score = cosine_similarity(text_emb, cat_emb)
        if score > best_score:
            best_score = score
            best_cat = cat
    return best_cat, round(best_score, 4)
