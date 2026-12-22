"""PR-63: los GET de fuentes externas solo leen; la escritura la hace el job programado."""
from unittest.mock import MagicMock, patch

import pytest

from app.core import source_cache as sc
from app.services import external_persistence as ep
from app.services import militares_service


@pytest.fixture(autouse=True)
def _marcas_en_memoria(monkeypatch):
    """Las marcas de cambio viven también en Redis (24 h). En CI Redis responde y una marca de otro
    test contaminaría este; aquí se aíslan con un diccionario propio por test."""
    sc._clear()
    marcas = {}

    def changed(namespace, key_parts, value):
        return marcas.get((namespace, str(key_parts))) != str(value)

    def mark_done(namespace, key_parts, value):
        marcas[(namespace, str(key_parts))] = str(value)

    monkeypatch.setattr(ep, "changed", changed)
    monkeypatch.setattr(ep, "mark_done", mark_done)
    yield
    sc._clear()


NOTICIA = {"id": "n1", "titulo": "t", "descripcion": "d", "rama_principal": "FAP", "valor": 60,
           "enlace": "https://x", "publicado": "2026-12-22T10:00:00Z"}


def test_get_militares_does_not_write_to_the_database(auth_client, mock_db):
    with patch.object(militares_service, "fetch_noticias_militares", return_value=[NOTICIA]):
        resp = auth_client.get("/militares/")

    assert resp.status_code == 200
    mock_db.commit.assert_not_called()
    mock_db.add.assert_not_called()


def test_sync_militares_persists_changed_data():
    db = MagicMock(name="db")
    with patch.object(militares_service, "fetch_noticias_militares", return_value=[NOTICIA]), \
            patch.object(ep, "upsert_event") as upsert:
        assert ep.sync_militares(db) == 1

    upsert.assert_called_once()
    assert upsert.call_args.kwargs["source"] == "militares"
    assert upsert.call_args.kwargs["external_id"] == "n1"
    db.commit.assert_called_once()


def test_sync_skips_unchanged_data_on_second_run():
    db = MagicMock(name="db")
    with patch.object(militares_service, "fetch_noticias_militares", return_value=[NOTICIA]), \
            patch.object(ep, "upsert_event") as upsert:
        ep.sync_militares(db)
        assert ep.sync_militares(db) == 0

    assert upsert.call_count == 1
    assert db.commit.call_count == 1


def test_sync_rolls_back_on_database_error_without_raising():
    db = MagicMock(name="db")
    db.commit.side_effect = RuntimeError("BD caída")
    with patch.object(militares_service, "fetch_noticias_militares", return_value=[NOTICIA]), \
            patch.object(ep, "upsert_event"):
        assert ep.sync_militares(db) == 0

    db.rollback.assert_called_once()


def test_sync_external_sources_isolates_each_source_failure():
    def sync_roto(db):
        raise RuntimeError("fuente caída")

    def sync_ok(db):
        return 3

    with patch.object(ep, "SYNCERS", (sync_roto, sync_ok)), \
            patch.object(ep, "SessionLocal", MagicMock()):
        counts = ep.sync_external_sources()

    assert sorted(counts.values()) == [0, 3]
