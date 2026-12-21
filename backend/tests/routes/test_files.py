import tempfile
from unittest.mock import MagicMock

import pytest

from app.models.user import User


def _make_file(file_id="11111111-1111-1111-1111-111111111111", uploaded_by_id=1,
               storage_path="/nonexistent/path/does-not-exist.txt", thumbnail_path=None,
               mime_type="text/plain", original_filename="test.txt"):
    f = MagicMock()
    f.id = file_id
    f.uploaded_by_id = uploaded_by_id
    f.storage_path = storage_path
    f.thumbnail_path = thumbnail_path
    f.mime_type = mime_type
    f.original_filename = original_filename
    return f


def _user(user_id, role):
    user = MagicMock(spec=User)
    user.id = user_id
    user.username = f"user{user_id}"
    user.email = f"user{user_id}@test.com"
    user.role = role
    user.is_active = True
    user.hashed_password = "$2b$12$test"
    return user


@pytest.fixture
def make_auth_client(client, mock_db):
    """Returns a factory that configures the TestClient to authenticate as `user`
    and to use `mock_db` as the DB session, for tests that need a specific
    (non-default) current_user (e.g. non-admin / non-owner).
    """
    from app.main import app
    from app.core.auth import get_current_user
    from app.core.database import get_db

    def _make(user):
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_db] = lambda: mock_db
        return client

    yield _make
    app.dependency_overrides.clear()


def test_delete_file_requires_auth(client):
    resp = client.delete("/files/11111111-1111-1111-1111-111111111111")
    assert resp.status_code == 401


def test_delete_file_owner_can_delete_own_file(make_auth_client, mock_db):
    owner = _user(2, "viewer")
    db_file = _make_file(uploaded_by_id=2)
    mock_db.query.return_value.filter.return_value.first.return_value = db_file

    resp = make_auth_client(owner).delete(f"/files/{db_file.id}")

    assert resp.status_code == 204
    mock_db.delete.assert_called_once_with(db_file)
    mock_db.commit.assert_called()


def test_delete_file_admin_can_delete_others_file(make_auth_client, mock_db):
    admin = _user(1, "admin")
    db_file = _make_file(uploaded_by_id=999)  # uploaded by a different user
    mock_db.query.return_value.filter.return_value.first.return_value = db_file

    resp = make_auth_client(admin).delete(f"/files/{db_file.id}")

    assert resp.status_code == 204
    mock_db.delete.assert_called_once_with(db_file)


def test_delete_file_non_owner_non_admin_gets_403(make_auth_client, mock_db):
    other_viewer = _user(2, "viewer")
    db_file = _make_file(uploaded_by_id=999)  # uploaded by yet another user
    mock_db.query.return_value.filter.return_value.first.return_value = db_file

    resp = make_auth_client(other_viewer).delete(f"/files/{db_file.id}")

    assert resp.status_code == 403
    mock_db.delete.assert_not_called()


def test_delete_file_without_author_requires_admin(make_auth_client, mock_db):
    """Archivo legado/de sistema sin uploaded_by_id: un no-admin no puede borrarlo,
    aunque no haya ningun 'autor' con quien comparar."""
    viewer = _user(2, "viewer")
    db_file = _make_file(uploaded_by_id=None)
    mock_db.query.return_value.filter.return_value.first.return_value = db_file

    resp = make_auth_client(viewer).delete(f"/files/{db_file.id}")

    assert resp.status_code == 403
    mock_db.delete.assert_not_called()


def test_delete_file_not_found_returns_404(make_auth_client, mock_db):
    admin = _user(1, "admin")
    mock_db.query.return_value.filter.return_value.first.return_value = None

    resp = make_auth_client(admin).delete("/files/11111111-1111-1111-1111-111111111111")

    assert resp.status_code == 404


def test_download_file_works_for_any_authenticated_user(make_auth_client, mock_db):
    """Regresion: la descarga no se restringe por autoria, solo requiere autenticacion."""
    some_other_user = _user(2, "viewer")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
        tmp.write(b"hello evidence file")
        tmp_path = tmp.name

    try:
        db_file = _make_file(
            uploaded_by_id=999,  # not the requesting user
            storage_path=tmp_path,
            mime_type="text/plain",
            original_filename="evidence.txt",
        )
        mock_db.query.return_value.filter.return_value.first.return_value = db_file

        resp = make_auth_client(some_other_user).get(f"/files/{db_file.id}/download")

        assert resp.status_code == 200
        assert resp.content == b"hello evidence file"
    finally:
        import os
        os.unlink(tmp_path)


@pytest.mark.parametrize("path", ["/files/no-es-uuid", "/files/no-es-uuid/download"])
def test_non_uuid_file_id_is_422_not_500(make_auth_client, mock_db, path):
    """PR-61: un id no UUID llegaba a Postgres y daba 500."""
    resp = make_auth_client(_user(1, "viewer")).get(path)

    assert resp.status_code == 422
    mock_db.query.assert_not_called()
