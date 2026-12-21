"""PR-10: tras cambiar la contraseña, los tokens emitidos antes dejan de valer."""
from types import SimpleNamespace

from app.core.auth import create_access_token, create_refresh_token, decode_token, token_matches_credentials


def _user(password_hash):
    return SimpleNamespace(id=7, username="jperez", role="analyst", hashed_password=password_hash, is_active=True)


def test_password_change_revokes_access_and_refresh_tokens():
    user = _user("$2b$12$hash-anterior")
    access = decode_token(create_access_token(user))
    refresh = decode_token(create_refresh_token(user))
    assert token_matches_credentials(access, user)
    assert token_matches_credentials(refresh, user)

    user.hashed_password = "$2b$12$hash-nuevo"  # lo que hace change_password

    assert not token_matches_credentials(access, user)
    assert not token_matches_credentials(refresh, user)


def test_token_without_fingerprint_is_rejected():
    user = _user("$2b$12$x")
    assert not token_matches_credentials({"sub": "7", "type": "access"}, user)
