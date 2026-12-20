import pytest
from app.services.event_classifier import classify_event, classify_event_batch, zero_shot_classify


class TestClassifyEvent:
    def test_security(self):
        result = classify_event("robo a mano armada en lima")
        assert result == "security"

    def test_natural_disaster(self):
        result = classify_event("terremoto de gran magnitud")
        assert result == "natural_disaster"

    def test_social_event(self):
        result = classify_event("protesta masiva en el centro")
        assert result == "social_event"

    def test_organizational_event(self):
        result = classify_event("fusion bancaria anunciada por ejecutivos")
        assert result == "organizational_event"

    def test_general(self):
        result = classify_event("el clima esta soleado hoy")
        assert result == "general"

    def test_empty_text(self):
        result = classify_event("")
        assert result == "general"


class TestClassifyEventBatch:
    def test_batch(self):
        items = [
            {"title": "robo en lima", "content": ""},
            {"title": "protesta en el centro", "content": ""},
        ]
        results = classify_event_batch(items)
        assert results == ["security", "social_event"]

    def test_empty_batch(self):
        assert classify_event_batch([]) == []


class TestZeroShotClassify:
    @pytest.mark.hf_model
    def test_zero_shot_security(self):
        category, confidence = zero_shot_classify("robo a mano armada asesinato")
        assert category == "security"
        assert 0.0 < confidence <= 1.0

    @pytest.mark.hf_model
    def test_zero_shot_natural_disaster(self):
        category, confidence = zero_shot_classify("terremoto de gran magnitud destructivo")
        assert category == "natural_disaster"
        assert 0.0 < confidence <= 1.0

    @pytest.mark.hf_model
    def test_zero_shot_social(self):
        category, confidence = zero_shot_classify("protesta masiva huelga general")
        assert category in ("social_event", "general")
        assert 0.0 <= confidence <= 1.0

    @pytest.mark.hf_model
    def test_zero_shot_short_text(self):
        category, confidence = zero_shot_classify("sol")
        assert isinstance(category, str)
        assert 0.0 <= confidence <= 1.0
