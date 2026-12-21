"""PR-49: /sutran/rutas-alternas no debe devolver las geometrías de todas las regiones ni ser anónima."""
from unittest.mock import patch

from app.services import sutran_service


def test_requires_auth(client):
    assert client.get("/sutran/rutas-alternas").status_code == 401


def test_without_region_lists_region_names_only(auth_client):
    with patch.object(sutran_service, "fetch_rutas_alternas") as fetch:
        resp = auth_client.get("/sutran/rutas-alternas")
    assert resp.status_code == 200
    assert resp.json() == {"regiones": sutran_service.REGIONES_RUTAS}
    fetch.assert_not_called()


def test_unknown_region_is_404(auth_client):
    with patch.object(sutran_service, "fetch_rutas_alternas") as fetch:
        resp = auth_client.get("/sutran/rutas-alternas", params={"region": "No_Existe"})
    assert resp.status_code == 404
    fetch.assert_not_called()


def test_region_returns_geojson(auth_client):
    geo = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"n": "ñ"}}]}
    with patch.object(sutran_service, "fetch_rutas_alternas", return_value=geo):
        resp = auth_client.get("/sutran/rutas-alternas", params={"region": "Ancash"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")
    assert resp.json() == geo


def test_region_source_failure_returns_empty_collection(auth_client):
    with patch.object(sutran_service, "fetch_rutas_alternas", side_effect=RuntimeError("down")):
        resp = auth_client.get("/sutran/rutas-alternas", params={"region": "Ancash"})
    assert resp.status_code == 200
    assert resp.json() == {"type": "FeatureCollection", "features": []}
