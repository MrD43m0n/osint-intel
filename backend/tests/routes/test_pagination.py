"""PR-33: limit/skip opcionales. Sin parámetros, la respuesta no cambia."""
from unittest.mock import patch


from app.core.pagination import paginate
from app.services import bomberos_service, cnat_service, militares_service, sismos_service, sutran_service


def test_paginate_without_limit_returns_everything():
    assert paginate([1, 2, 3], None, 0) == [1, 2, 3]


def test_paginate_skip_without_limit_drops_leading_items():
    assert paginate([1, 2, 3], None, 1) == [2, 3]


def test_paginate_limit_and_skip():
    assert paginate([1, 2, 3, 4, 5], 2, 1) == [2, 3]


def test_paginate_skip_past_end_is_empty():
    assert paginate([1, 2], 5, 10) == []


NOTICIAS = [{"id": str(i), "titulo": f"n{i}", "valor": 0} for i in range(5)]


def test_militares_default_response_is_unchanged(auth_client):
    with patch.object(militares_service, "fetch_noticias_militares", return_value=NOTICIAS):
        resp = auth_client.get("/militares/")
    assert resp.status_code == 200
    assert len(resp.json()["noticias"]) == 5


def test_militares_limit_and_skip(auth_client):
    with patch.object(militares_service, "fetch_noticias_militares", return_value=NOTICIAS):
        resp = auth_client.get("/militares/", params={"limit": 2, "skip": 1})
    assert [n["id"] for n in resp.json()["noticias"]] == ["1", "2"]


def test_militares_rejects_invalid_limit(auth_client):
    resp = auth_client.get("/militares/", params={"limit": 0})
    assert resp.status_code == 422


def test_sismos_limit_and_skip(auth_client):
    reportes = [{"codigo": str(i), "magnitud": 4.0} for i in range(4)]
    with patch.object(sismos_service, "fetch_reportes", return_value=reportes):
        resp = auth_client.get("/sismos/reportes", params={"limit": 1, "skip": 2})
    assert [r["codigo"] for r in resp.json()["reportes"]] == ["2"]


def test_mapa_limit_keeps_full_total_and_counts(auth_client):
    incidentes = [
        {"id": i, "lat": -12.0, "lng": -77.0, "tipo": "Incendio", "detalle": "", "direccion": "x",
         "distrito": "", "estado": "atendido", "fecha": "2026-12-22"}
        for i in range(3)
    ]
    with patch.object(bomberos_service, "fetch_incidents", return_value=incidentes), \
            patch.object(sismos_service, "fetch_reportes", side_effect=RuntimeError("caído")), \
            patch.object(cnat_service, "fetch_eventos", side_effect=RuntimeError("caído")), \
            patch.object(sutran_service, "fetch_alertas", side_effect=RuntimeError("caído")):
        resp = auth_client.get("/mapa/marcadores", params={"limit": 1, "skip": 1})

    assert resp.status_code == 200
    body = resp.json()
    assert len(body["marcadores"]) == 1
    assert body["total"] == 3
    assert body["conteo"]["bomberos"] == 3
