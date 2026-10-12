"""Pruebas del NLP con y sin spaCy (Fase 3).

Verifican que las claves nuevas (``entities_spacy``, ``language``,
``event_type``, ``nlp_engine``) están presentes y que el motor regex sigue
funcionando cuando spaCy está apagado o no disponible.
"""
import importlib.util

import pytest

from app.core.config import settings
from app.services import nlp_service
from app.services.nlp_service import analyze, nlp_analyze

TEXT = "Un sismo de magnitud 4.5 se sintió en Lima y Callao durante la madrugada."


@pytest.fixture(autouse=True)
def _reset_spacy_cache():
    nlp_service._get_spacy_nlp.cache_clear()
    yield
    nlp_service._get_spacy_nlp.cache_clear()


def test_regex_engine_by_default():
    assert settings.NLP_USE_SPACY is False
    result = nlp_analyze(TEXT)

    assert result["nlp_engine"] == "regex"
    assert result["entities_spacy"] == []
    assert result["language"] == "es"
    assert result["event_type"]


def test_existing_keys_are_preserved():
    result = nlp_analyze(TEXT)

    for key in ("summary", "keywords", "entities", "peru_entities", "impact",
                "rumor", "operational_priority"):
        assert key in result


def test_empty_text_has_contract_keys():
    result = nlp_analyze("")

    assert result["nlp_engine"] == "regex"
    assert result["language"] == "es"
    assert result["event_type"] == "general"
    assert result["entities_spacy"] == []


@pytest.mark.skipif(
    importlib.util.find_spec("spacy") is None
    or importlib.util.find_spec(settings.SPACY_MODEL) is None,
    reason="spaCy o el modelo no están instalados",
)
def test_spacy_engine_when_enabled(monkeypatch):
    monkeypatch.setattr(settings, "NLP_USE_SPACY", True)
    nlp_service._get_spacy_nlp.cache_clear()

    result = nlp_analyze(TEXT)

    assert result["nlp_engine"] == "spacy"
    assert isinstance(result["entities_spacy"], list)
    assert any(e["label"] for e in result["entities_spacy"])


def test_analyze_wrapper_still_works():
    result = analyze(TEXT)
    assert "summary" in result
    assert result["language"] == "es"
