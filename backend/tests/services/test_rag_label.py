"""PR-83: la respuesta RAG debe reconocer los eventos críticos con la misma etiqueta que escribe el contexto."""
from app.services.rag_service import generate_answer_from_context


def test_critico_label_from_context_is_reported_as_high_risk():
    # format_context_for_llm escribe risk_level.upper(): "critico" -> "[CRITICO]".
    context = "=== EVENTOS (1) ===\n1. [CRITICO] Sismo de magnitud 7.2 en Arequipa\n"
    answer = generate_answer_from_context("¿hay eventos críticos?", context)

    assert "ATENCIÓN: 1 eventos de alto/crítico riesgo" in answer
    assert "Sismo de magnitud 7.2" in answer


def test_no_critical_events_reports_none():
    context = "=== EVENTOS (1) ===\n1. [MEDIO] Marcha pacífica en Lima\n"
    answer = generate_answer_from_context("¿hay eventos críticos?", context)

    assert "ATENCIÓN" not in answer
    assert "No se detectaron eventos de riesgo crítico" in answer
