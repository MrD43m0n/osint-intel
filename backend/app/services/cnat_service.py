import re
import json
import logging
import httpx
from typing import Any, Optional

from app.core.source_cache import TTL_SLOW, source_cached

logger = logging.getLogger(__name__)

CNAT_URL = "https://www.dhn.mil.pe/cnat/"
TIMEOUT = httpx.Timeout(15.0)


def _fetch_html() -> str:
    resp = httpx.get(CNAT_URL, timeout=TIMEOUT, verify=True)
    resp.raise_for_status()
    return resp.text


def _extract_data(html: str) -> list[dict[str, Any]]:
    match = re.search(r"var data\s*=\s*(\[.*?\]);", html, re.DOTALL)
    if not match:
        return []
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError as e:
        logger.warning("CNAT JSON parse error: %s", e)
        return []


@source_cached("cnat.data", ttl=TTL_SLOW)
def _fetch_data() -> list[dict[str, Any]]:
    """Eventos crudos del CNAT (cacheados): los filtros se aplican después, sobre la caché."""
    return _extract_data(_fetch_html())


def _is_peru_relevant(event: dict) -> bool:
    if event.get("type") == "Nacional":
        return True
    eval_text = (event.get("evaluation") or "").upper()
    if "ALARMA" in eval_text or "ALERTA" in eval_text or "CANCELACI" in eval_text:
        if "PERUANO" in eval_text or "PERU" in eval_text:
            return True
    try:
        lat = float(event.get("latitude", 0))
        lon = float(event.get("longitude", 0))
    except (ValueError, TypeError):
        return False
    if -20 <= lat <= 5 and -85 <= lon <= -70:
        return True
    return False


def _event_to_output(event: dict) -> dict:
    return {
        "id": int(event["id"]) if str(event.get("id", "")).isdigit() else event.get("id"),
        "codigo": event.get("code", ""),
        "fecha": event.get("date", ""),
        "tipo": event.get("type", ""),
        "fuente": event.get("source", ""),
        "referencia": event.get("reference", ""),
        "magnitud": float(event.get("magnitude", 0)),
        "profundidad": float(event.get("depth", 0)) if event.get("depth") else None,
        "latitud": float(event.get("latitude", 0)),
        "longitud": float(event.get("longitude", 0)),
        "evaluacion": event.get("evaluation", ""),
        "mode_tsunami": event.get("mode_tsunami", "0"),
        "imagen": event.get("image", ""),
        "created_at": event.get("created_at", ""),
        "updated_at": event.get("updated_at", ""),
        "id_evaluation": event.get("id_evaluation", ""),
        "id_source": event.get("id_source", ""),
        "id_type": event.get("id_type", ""),
        "id_reference": event.get("id_reference", ""),
    }


def fetch_eventos(
    tipo: Optional[str] = None,
    solo_peru: bool = True,
    fecha_desde: Optional[str] = None,
    fecha_hasta: Optional[str] = None,
    magnitud_min: float = 0,
    source: Optional[str] = None,
) -> list[dict]:
    try:
        raw = _fetch_data()
    except Exception as e:
        logger.warning("CNAT fetch_eventos failed: %s", e)
        return []

    results = []
    for ev in raw:
        if solo_peru and not _is_peru_relevant(ev):
            continue
        if tipo and ev.get("type", "").lower() != tipo.lower():
            continue
        if source and ev.get("source", "").lower() != source.lower():
            continue
        try:
            mag = float(ev.get("magnitude", 0))
        except (ValueError, TypeError):
            mag = 0
        if mag < magnitud_min:
            continue
        event_date = ev.get("date", "")
        if fecha_desde and event_date and event_date < fecha_desde:
            continue
        if fecha_hasta and event_date and event_date > fecha_hasta:
            continue
        results.append(_event_to_output(ev))

    results.sort(key=lambda x: x.get("magnitud", 0), reverse=True)
    return results


def fetch_historial_tsunami() -> list[dict]:
    try:
        eventos = _fetch_data()
    except Exception as e:
        logger.warning("CNAT fetch_historial_tsunami failed: %s", e)
        return []
    tsunami = []
    for ev in eventos:
        eval_text = (ev.get("evaluation", "") or "").upper()
        is_relevant = (
            "ALARMA" in eval_text
            or "ALERTA" in eval_text
            or "CANCELACI" in eval_text
            or ev.get("mode_tsunami") in ("1",)
        )
        if is_relevant:
            tsunami.append(_event_to_output(ev))
    return tsunami
