import pytest
from app.services.classifier_trainer import classify, train, _load_model


class TestClassifierTrainer:
    @pytest.mark.hf_model
    def test_classify_fallback_zero_shot(self):
        result = classify("robo a mano armada en lima")
        assert "category" in result
        assert "confidence" in result
        assert "method" in result
        assert result["method"] in ("zero_shot", "trained")
        assert 0.0 <= result["confidence"] <= 1.0

    @pytest.mark.hf_model
    def test_classify_short_text(self):
        result = classify("cualquier cosa")
        assert isinstance(result["category"], str)
        assert result["method"] in ("zero_shot", "trained")

    @pytest.mark.hf_model
    def test_train_and_classify(self):
        examples = [
            {"text": "robo asalto homicidio crimen", "category": "security"},
            {"text": "terremoto sismo inundacion", "category": "natural_disaster"},
            {"text": "protesta huelga marcha manifestacion", "category": "social_event"},
            {"text": "empresa inversion economia finanzas", "category": "organizational_event"},
        ]
        result = train(examples)
        assert "accuracy" in result
        assert result["samples"] == 4
        assert sorted(result["labels"]) == sorted(["security", "natural_disaster", "social_event", "organizational_event"])

        security = classify("robo a mano armada")
        assert security["category"] == "security"
        assert security["method"] == "trained"

        disaster = classify("terremoto destructivo")
        assert disaster["category"] == "natural_disaster"
        assert disaster["method"] == "trained"

    @pytest.mark.hf_model
    def test_train_insufficient_labels(self):
        examples = [
            {"text": "robo en lima", "category": "security"},
            {"text": "asalto en callao", "category": "security"},
        ]
        result = train(examples)
        assert "error" in result
