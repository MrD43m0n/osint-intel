"""Contrato de `analyze` con sus consumidores: idioma, tipo de evento y ubicación (PR-75)."""
import pytest

from app.services.event_classifier import classify_event
from app.services.nlp_service import LOCATION_HIERARCHY, analyze, extract_location
from app.utils.coords import resolve_coords

REQUIRED_KEYS = {
    "language", "entities", "keywords", "summary", "event_type", "location", "region", "district",
}


@pytest.mark.parametrize("text", ["Robo en Miraflores", "", None])
def test_analyze_always_returns_the_keys_the_pipeline_reads(text):
    assert REQUIRED_KEYS <= analyze(text).keys()


@pytest.mark.parametrize("title, region, district", [
    ("Protesta en Villa El Salvador por alza de precios", "Lima", "Villa El Salvador"),
    ("Choque en San Juan de Lurigancho", "Lima", "San Juan De Lurigancho"),
    ("Sismo en ÁNCASH", "Áncash", None),
    ("Marcha en la Plaza de Armas de Trujillo", "La Libertad", None),
    ("Huaico en La Libertad", "La Libertad", None),
    ("Incendio en Ate, Lima", "Lima", "Ate"),
    # Palabras que coinciden con un distrito o región, pero no nombran un lugar del Perú.
    ("Recobró la libertad el empresario", None, None),
    ("Desfile por el Día de la Independencia en Lima", "Lima", None),
    ("Terremoto en Santiago de Chile", None, None),
])
def test_extract_location(title, region, district):
    result = extract_location(title, title)
    assert (result["region"], result["district"]) == (region, district)


def test_title_place_wins_over_the_body():
    result = extract_location("Lima. Autoridades viajan a Piura", title="Inundaciones en Piura")
    assert result["region"] == "Piura"


def test_district_names_match_the_events_filter_catalog():
    # /events/locations publica `d.title()` y /events filtra por coincidencia exacta.
    catalog = {d.title() for data in LOCATION_HIERARCHY.values() for d in data["districts"]}
    assert extract_location("Robo en Jesús María")["district"] in catalog


def test_coordinates_ignore_accents_and_case():
    assert resolve_coords(district="Rimac") == resolve_coords(district="Rímac") != (None, None)


@pytest.mark.parametrize("text, expected", [
    ("Marcha pacífica en el Centro de Lima", "social_event"),   # "mar" no cuenta en "marcha"
    ("Congreso aprueba ley en marzo", "general"),
    ("Feria gastronómica en Miraflores", "general"),            # un distrito no es "security"
    ("Sismo en San Isidro", "natural_disaster"),
    ("Inundaciones y huaicos en Piura", "natural_disaster"),
])
def test_classify_event_uses_whole_words(text, expected):
    assert classify_event(text) == expected
