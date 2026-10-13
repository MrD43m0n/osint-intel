"""Pruebas del RAG y del cliente LLM (Fase 6)."""
import pytest

from app.core.config import settings
from app.services import rag_service
from app.services import llm_client
from app.services.llm_client import generate_with_llm, NO_INFO_MESSAGE
from app.services.rag_service import generate_answer_from_context


CONTEXT = "=== EVENTOS RELACIONADOS ===\n1. [CRITICO] Sismo en Lima\n   Riesgo: 90"


def test_llm_none_returns_template(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "none")
    result = generate_with_llm("¿Qué pasó?", CONTEXT, "respuesta plantilla")
    assert result.mode == "plantilla"
    assert result.answer == "respuesta plantilla"
    assert result.notice


def test_llm_no_context_returns_no_info(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    result = generate_with_llm("¿Qué pasó?", "No se encontraron datos relevantes para la consulta.", "x")
    assert result.answer == NO_INFO_MESSAGE
    assert result.mode == "plantilla"


def test_llm_unknown_provider_falls_back(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "proveedor_raro")
    result = generate_with_llm("q", CONTEXT, "fallback")
    assert result.answer == "fallback"
    assert result.mode == "plantilla"


def test_llm_openai_without_key_falls_back(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai_compatible")
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    result = generate_with_llm("q", CONTEXT, "fallback")
    assert result.mode == "plantilla"
    assert "LLM_API_KEY" in (result.notice or "")


def test_llm_provider_error_falls_back(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")

    def _boom(*args, **kwargs):
        raise RuntimeError("sin conexión")

    monkeypatch.setattr(llm_client, "_call_ollama", _boom)
    result = generate_with_llm("q", CONTEXT, "fallback")
    assert result.answer == "fallback"
    assert result.mode == "plantilla"


def test_llm_provider_success(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(llm_client, "_call_ollama", lambda q, c: "respuesta del llm")
    result = generate_with_llm("q", CONTEXT, "fallback")
    assert result.answer == "respuesta del llm"
    assert result.mode == "ollama"


def test_template_detects_critico_not_crito():
    answer = generate_answer_from_context("consulta", CONTEXT)
    assert "[CRITICO]" in CONTEXT
    assert "ATENCIÓN" in answer


class _ExtQuery:
    def __init__(self, row):
        self._row = row

    def fetchone(self):
        return self._row


class _ExtDB:
    def __init__(self, row=None, raises=False):
        self._row = row
        self._raises = raises
        self.rolled_back = False

    def execute(self, *args, **kwargs):
        if self._raises:
            raise RuntimeError("boom")
        return _ExtQuery(self._row)

    def rollback(self):
        self.rolled_back = True


def test_vector_extension_detection(monkeypatch):
    monkeypatch.setattr(rag_service, "_VECTOR_EXT_CACHE", None)
    assert rag_service._vector_extension_available(_ExtDB(row=(1,))) is True

    monkeypatch.setattr(rag_service, "_VECTOR_EXT_CACHE", None)
    assert rag_service._vector_extension_available(_ExtDB(row=None)) is False

    monkeypatch.setattr(rag_service, "_VECTOR_EXT_CACHE", None)
    db = _ExtDB(raises=True)
    assert rag_service._vector_extension_available(db) is False
    assert db.rolled_back is True


def test_search_uses_fallback_without_vector(monkeypatch):
    monkeypatch.setattr(rag_service, "_vector_extension_available", lambda db: False)
    sentinel = [{"id": 1, "title": "x"}]
    monkeypatch.setattr(rag_service, "_fallback_search_events", lambda db, emb, limit: sentinel)
    result = rag_service.search_similar_events(object(), None, limit=3)
    assert result is sentinel


def test_ai_query_route_registered():
    from app.main import app

    paths = app.openapi().get("paths", {})
    assert "/ai/query" in paths
