import pytest
from app.services.event_classifier import classify_event
from app.services.nlp_service import extract_keywords


def test_extract_keywords():
    text = "Protesta en Lima contra el gobierno"
    keywords = extract_keywords(text)
    assert isinstance(keywords, list)
    assert len(keywords) > 0


def test_classify_event_security():
    text = "robo en el puerto del callao"
    result = classify_event(text)
    assert result == "security"


def test_classify_event_natural_disaster():
    text = "terremoto en la costa norte"
    result = classify_event(text)
    assert result == "natural_disaster"


def test_classify_event_social():
    text = "huelga de trabajadores en el centro"
    result = classify_event(text)
    assert result == "social_event"


def test_classify_event_organizational():
    text = "la empresa anuncio resultados financieros"
    result = classify_event(text)
    assert result == "organizational_event"


def test_classify_event_general():
    text = "el clima esta soleado hoy"
    result = classify_event(text)
    assert result == "general"
