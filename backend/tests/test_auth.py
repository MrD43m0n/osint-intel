import pytest
from datetime import datetime
from unittest.mock import MagicMock

from app.core.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_token,
    ROLE_HIERARCHY,
)
from app.models.user import User


def test_hash_and_verify_password():
    hashed = hash_password("test123")
    assert hashed != "test123"
    assert verify_password("test123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_create_and_decode_token():
    user = User(id=1, username="testuser", role="admin")
    token = create_access_token(user)
    payload = decode_token(token)
    assert payload["sub"] == "1"
    assert payload["username"] == "testuser"
    assert payload["role"] == "admin"
    assert "exp" in payload


def test_decode_invalid_token():
    with pytest.raises(Exception):
        decode_token("invalid.token.here")


def test_role_hierarchy():
    assert ROLE_HIERARCHY["admin"] > ROLE_HIERARCHY["analyst"]
    assert ROLE_HIERARCHY["analyst"] > ROLE_HIERARCHY["viewer"]
    assert ROLE_HIERARCHY["admin"] == 3
    assert ROLE_HIERARCHY["viewer"] == 1


def test_password_salting():
    h1 = hash_password("samepass")
    h2 = hash_password("samepass")
    assert h1 != h2


def test_token_with_expiration():
    user = User(id=5, username="temp", role="viewer")
    token = create_access_token(user)
    payload = decode_token(token)
    assert payload["sub"] == "5"
    assert payload["username"] == "temp"
    assert payload["role"] == "viewer"
