"""Tests for RAG (Retrieval-Augmented Generation) service."""
import json
import pytest
from unittest.mock import MagicMock, patch
import numpy as np


class TestRagService:
    """Test RAG service functions."""

    def test_parse_embedding_valid(self):
        from app.services.rag_service import _parse_embedding
        emb = json.dumps([0.1, 0.2, 0.3])
        result = _parse_embedding(emb)
        assert result is not None
        assert len(result) == 3
        assert result[0] == pytest.approx(0.1)

    def test_parse_embedding_invalid(self):
        from app.services.rag_service import _parse_embedding
        assert _parse_embedding("not json") is None
        assert _parse_embedding("") is None

    def test_format_context_empty(self):
        from app.services.rag_service import format_context_for_llm, RagContext
        ctx = RagContext()
        result = format_context_for_llm(ctx)
        assert "No se encontraron" in result

    def test_format_context_with_events(self):
        from app.services.rag_service import format_context_for_llm, RagContext
        ctx = RagContext(
            events=[
                {
                    "id": 1,
                    "title": "Sismo en Lima",
                    "type": "sismo",
                    "summary": "Sismo de magnitud 5.2",
                    "location": "Lima",
                    "region": "Lima",
                    "district": "Miraflores",
                    "risk_score": 0.75,
                    "risk_level": "alto",
                    "mentions_count": 15,
                    "source_diversity": 3,
                    "is_spike": True,
                    "created_at": "2026-01-01",
                    "similarity": 0.85,
                }
            ]
        )
        result = format_context_for_llm(ctx)
        assert "EVENTOS RELACIONADOS" in result
        assert "Sismo en Lima" in result
        assert "ALTO" in result

    def test_format_context_with_alerts(self):
        from app.services.rag_service import format_context_for_llm, RagContext
        ctx = RagContext(
            alerts=[
                {
                    "id": 1,
                    "event_id": 1,
                    "severity": "alto",
                    "message": "Alerta de tsunami",
                    "risk_score": 0.9,
                    "status": "active",
                    "created_at": "2026-01-01",
                }
            ]
        )
        result = format_context_for_llm(ctx)
        assert "ALERTAS RECIENTES" in result
        assert "Alerta de tsunami" in result

    def test_generate_answer_without_llm(self):
        from app.services.rag_service import generate_answer_from_context
        context_str = (
            "=== EVENTOS RELACIONADOS ===\n"
            "1. [ALTO] Evento de prueba\n"
            "=== ALERTAS RECIENTES ===\n"
            "1. [CRITO] Alerta critica\n"
        )
        result = generate_answer_from_context("test query", context_str)
        assert "test query" in result
        assert "LLM" in result

    def test_rag_response_dataclass(self):
        from app.services.rag_service import RagResponse, RagContext
        ctx = RagContext(events=[], incidents=[], alerts=[], total_results=0)
        resp = RagResponse(answer="test", context=ctx, sources=["src1"])
        assert resp.answer == "test"
        assert len(resp.sources) == 1

    @patch("app.services.rag_service.search_similar_events")
    @patch("app.services.rag_service.search_recent_alerts")
    @patch("app.services.rag_service.search_active_incidents")
    @pytest.mark.hf_model
    def test_rag_query_integration(
        self, mock_incidents, mock_alerts, mock_events
    ):
        from app.services.rag_service import rag_query
        mock_events.return_value = [
            {"id": 1, "title": "Test Event", "risk_level": "medio",
             "type": "test", "location": "Lima", "summary": "Test",
             "risk_score": 0.5, "mentions_count": 5,
             "source_diversity": 2, "is_spike": False,
             "created_at": "2026-01-01", "similarity": 0.8}
        ]
        mock_alerts.return_value = []
        mock_incidents.return_value = []

        db = MagicMock()
        result = rag_query(db, "¿Qué eventos hay en Lima?")
        assert result.answer
        assert len(result.sources) == 1
        assert "Test Event" in result.sources[0]

    @pytest.mark.hf_model
    def test_get_embedding_returns_numpy(self):
        from app.services.embedding_service import get_embedding
        emb = get_embedding("test query osint")
        assert isinstance(emb, np.ndarray)
        assert emb.shape == (384,)

    def test_cosine_similarity_identical(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([1.0, 0.0, 0.0])
        assert cosine_similarity(a, a) == pytest.approx(1.0)

    def test_cosine_similarity_orthogonal(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([1.0, 0.0, 0.0])
        b = np.array([0.0, 1.0, 0.0])
        assert cosine_similarity(a, b) == pytest.approx(0.0)

    def test_cosine_similarity_empty(self):
        from app.services.embedding_service import cosine_similarity
        assert cosine_similarity(None, None) == 0.0
        assert cosine_similarity(np.zeros(384), np.zeros(384)) == 0.0
