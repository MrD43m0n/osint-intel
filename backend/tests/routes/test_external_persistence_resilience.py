"""PR-24: si la BD cae al persistir, sismos/cnat/noticias siguen respondiendo con los datos de la fuente.

Antes: el upsert y el commit estaban fuera de try, así que una BD caída daba 500 aunque la fuente
externa respondiera. Se simula la BD con un Session que falla en cada operación.
"""
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import OperationalError

from app.core import source_cache as sc
from app.core.database import get_db
from app.main import app


def _broken_db():
    db = MagicMock(name="db_caida")
    db.commit.side_effect = OperationalError("commit", {}, Exception("server closed the connection"))
    db.add.side_effect = OperationalError("add", {}, Exception("server closed the connection"))
    db.query.side_effect = OperationalError("query", {}, Exception("server closed the connection"))
    return db


@pytest.fixture
def broken_db():
    sc._clear()  # sin esto, `changed()` podría dar False por un estado previo y no tocar la BD
    app.dependency_overrides[get_db] = lambda: _broken_db()
    yield
    app.dependency_overrides.pop(get_db, None)
    sc._clear()


SISMO = {"codigo": "2026-0001", "magnitud": 5.2, "latitud": -12.0, "longitud": -77.0,
         "referencia": "Lima", "fecha_local": "2026-01-01T00:00:00", "tipomagnitud": "Mw",
         "profundidad": 30}
EVENTO_CNAT = {"id": 1, "fecha_hora": "2026-12-15T21:43:47Z", "evaluacion": "INFORMACIÓN",
               "lugar": "Pacasmayo", "latitud": -8.7, "longitud": -80.8}
NOTICIA = {"id": "n1", "titulo": "Noticia", "descripcion": "d", "valor": 10,
           "publicado": "2026-12-15T10:00:00Z", "enlace": "https://ejemplo.test/n1", "etiquetas": []}


def test_sismos_responde_con_datos_si_la_bd_cae(client, broken_db, override_auth):
    with patch("app.routes.sismos.sismos_service.fetch_reportes", return_value=[SISMO]):
        resp = client.get("/sismos/reportes", params={"year": 2026})
    assert resp.status_code == 200
    assert resp.json()["reportes"][0]["codigo"] == "2026-0001"


def test_cnat_responde_con_datos_si_la_bd_cae(client, broken_db, override_auth):
    with patch("app.routes.cnat.cnat_service.fetch_eventos", return_value=[EVENTO_CNAT]):
        resp = client.get("/cnat/eventos")
    assert resp.status_code == 200
    assert resp.json()["eventos"][0]["lugar"] == "Pacasmayo"


def test_noticias_responde_con_datos_si_la_bd_cae(client, broken_db, override_auth):
    with patch("app.routes.noticias.noticias_service.fetch_noticias", return_value=[NOTICIA]):
        resp = client.get("/noticias/")
    assert resp.status_code == 200
    assert resp.json()["noticias"][0]["titulo"] == "Noticia"
