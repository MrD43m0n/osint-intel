import pytest


class TestResolveCoords:
    def test_known_location(self):
        from app.utils.coords import resolve_coords
        lat, lon = resolve_coords(location="Lima")
        assert lat == pytest.approx(-12.0464, abs=0.01)
        assert lon == pytest.approx(-77.0428, abs=0.01)

    def test_district_overrides_region(self):
        from app.utils.coords import resolve_coords
        lat, lon = resolve_coords(region="Lima", district="Callao")
        assert lat == pytest.approx(-12.05, abs=0.01)
        assert lon == pytest.approx(-77.1167, abs=0.01)

    def test_region_fallback(self):
        from app.utils.coords import resolve_coords
        lat, lon = resolve_coords(region="Cusco")
        assert lat == pytest.approx(-13.532, abs=0.01)
        assert lon == pytest.approx(-71.9675, abs=0.01)

    def test_unknown_location(self):
        from app.utils.coords import resolve_coords
        lat, lon = resolve_coords(location="NonExistentPlace")
        assert lat is None
        assert lon is None

    def test_all_none(self):
        from app.utils.coords import resolve_coords
        lat, lon = resolve_coords()
        assert lat is None
        assert lon is None

    def test_known_district(self):
        from app.utils.coords import resolve_coords
        lat, lon = resolve_coords(district="San Borja")
        assert lat is not None
        assert lon is not None
