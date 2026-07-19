import pytest
from app.utils.text_cleaner import clean_text, extract_summary


def test_clean_text_removes_html():
    result = clean_text("<p>Hola mundo</p>")
    assert result == "Hola mundo"


def test_clean_text_preserves_spanish():
    result = clean_text("José García Pérez")
    assert "José" in result


def test_clean_text_empty():
    assert clean_text("") == ""
    assert clean_text(None) == ""


def test_clean_text_normalizes_whitespace():
    result = clean_text("  hola   mundo  ")
    assert result == "hola mundo"


def test_extract_summary_short_text():
    assert extract_summary("Corto", max_length=200) == "Corto"


def test_extract_summary_empty():
    assert extract_summary("") == ""
    assert extract_summary(None) == ""


def test_extract_summary_truncates():
    text = "A" * 300
    result = extract_summary(text, max_length=200)
    assert len(result) <= 203
