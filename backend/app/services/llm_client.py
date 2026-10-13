"""Cliente LLM opcional para el RAG (Fase 6).

Proveedores soportados vía ``LLM_PROVIDER``:
  - ``none`` (por defecto): no llama a ningún servicio; usa la respuesta en
    modo plantilla que ya genera ``rag_service``.
  - ``ollama``: API de chat local (``/api/chat``).
  - ``openai_compatible``: API compatible con OpenAI (``/v1/chat/completions``).
  - ``anthropic``: API de mensajes de Anthropic (``/v1/messages``).

Reglas:
  - Nunca lanza ni provoca un HTTP 500: ante cualquier fallo se devuelve la
    respuesta en modo plantilla con un aviso.
  - Sólo se invoca al LLM si hay contexto real; si no, se responde
    ``NO_INFO_MESSAGE`` en español.
  - El prompt obliga a responder en español, usar únicamente el contexto,
    citar los IDs de los registros y no recomendar decisiones operativas.
"""
import logging
from dataclasses import dataclass
from typing import Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

NO_INFO_MESSAGE = "No hay información suficiente en los datos disponibles."

_SYSTEM_PROMPT = (
    "Eres un asistente de análisis OSINT. Responde SIEMPRE en español, de forma "
    "concisa y estructurada. Usa EXCLUSIVAMENTE el contexto entregado y cita los "
    "IDs de los registros en los que te apoyas (por ejemplo '#12'). Si el contexto "
    "no contiene información suficiente, responde exactamente: "
    f"'{NO_INFO_MESSAGE}'. No inventes datos. No recomiendes decisiones operativas "
    "ni acciones; limítate a describir y analizar la información disponible."
)


@dataclass
class LlmResult:
    answer: str
    mode: str = "plantilla"
    notice: Optional[str] = None


def _has_context(context_str: str) -> bool:
    if not context_str:
        return False
    return "No se encontraron datos relevantes" not in context_str


def _build_user_prompt(query: str, context_str: str) -> str:
    return (
        f"Pregunta del operador: {query}\n\n"
        f"Contexto (única fuente permitida):\n{context_str}\n\n"
        "Responde citando los IDs relevantes. Si el contexto no basta, indica que "
        "no hay información suficiente."
    )


def _client() -> httpx.Client:
    return httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS)


def _call_ollama(query: str, context_str: str) -> str:
    base = settings.LLM_BASE_URL.rstrip("/")
    payload = {
        "model": settings.LLM_MODEL,
        "stream": False,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(query, context_str)},
        ],
    }
    with _client() as client:
        resp = client.post(f"{base}/api/chat", json=payload)
        resp.raise_for_status()
        data = resp.json()
    return (data.get("message") or {}).get("content", "").strip() or NO_INFO_MESSAGE


def _call_openai_compatible(query: str, context_str: str) -> str:
    base = settings.LLM_BASE_URL.rstrip("/")
    url = f"{base}/v1/chat/completions" if not base.endswith("/v1") else f"{base}/chat/completions"
    payload = {
        "model": settings.LLM_MODEL,
        "max_tokens": 700,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(query, context_str)},
        ],
    }
    headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
    with _client() as client:
        resp = client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        return NO_INFO_MESSAGE
    return (choices[0].get("message") or {}).get("content", "").strip() or NO_INFO_MESSAGE


def _call_anthropic(query: str, context_str: str) -> str:
    base = settings.LLM_BASE_URL.rstrip("/")
    url = f"{base}/v1/messages"
    payload = {
        "model": settings.LLM_MODEL,
        "max_tokens": 700,
        "system": _SYSTEM_PROMPT,
        "messages": [
            {"role": "user", "content": _build_user_prompt(query, context_str)},
        ],
    }
    headers = {
        "x-api-key": settings.LLM_API_KEY,
        "anthropic-version": "2023-06-01",
    }
    with _client() as client:
        resp = client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    blocks = data.get("content") or []
    text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict)).strip()
    return text or NO_INFO_MESSAGE


def _key_missing(provider: str) -> LlmResult:
    return LlmResult(
        answer=NO_INFO_MESSAGE,
        mode="plantilla",
        notice=f"El proveedor '{provider}' requiere LLM_API_KEY; se usó el modo plantilla.",
    )


def generate_with_llm(query: str, context_str: str, fallback_answer: str) -> LlmResult:
    """Genera una respuesta. Nunca lanza: siempre devuelve un ``LlmResult``."""
    provider = (settings.LLM_PROVIDER or "none").strip().lower()

    if not _has_context(context_str):
        return LlmResult(
            answer=NO_INFO_MESSAGE,
            mode="plantilla",
            notice="Sin datos relevantes para responder a la consulta.",
        )

    if provider in ("", "none"):
        return LlmResult(
            answer=fallback_answer,
            mode="plantilla",
            notice="Respuesta generada sin LLM externo (modo plantilla).",
        )

    try:
        if provider == "ollama":
            return LlmResult(answer=_call_ollama(query, context_str), mode="ollama")
        if provider == "openai_compatible":
            if not settings.LLM_API_KEY:
                return _key_missing(provider)
            return LlmResult(answer=_call_openai_compatible(query, context_str), mode=provider)
        if provider == "anthropic":
            if not settings.LLM_API_KEY:
                return _key_missing(provider)
            return LlmResult(answer=_call_anthropic(query, context_str), mode=provider)
        return LlmResult(
            answer=fallback_answer,
            mode="plantilla",
            notice=f"Proveedor LLM desconocido '{provider}'; se usó el modo plantilla.",
        )
    except Exception as exc:
        logger.warning("Fallo al invocar LLM '%s': %s", provider, exc)
        return LlmResult(
            answer=fallback_answer,
            mode="plantilla",
            notice=f"El proveedor LLM '{provider}' no respondió; se usó el modo plantilla.",
        )
