"""PR-55: política mínima de contraseñas en registro, alta/edición y cambio."""
import pytest
from pydantic import ValidationError

from app.schemas.user import PasswordChange, UserCreate, UserUpdate


@pytest.mark.parametrize("bad", ["1", "short1A", "sololetrasmuylarga", "123456789012", "password"])
def test_weak_passwords_are_rejected_on_create(bad):
    with pytest.raises(ValidationError):
        UserCreate(username="jperez", email="j@x.pe", password=bad)


def test_password_equal_to_username_is_rejected():
    with pytest.raises(ValidationError):
        UserCreate(username="jperez2026", email="j@x.pe", password="jperez2026")


def test_strong_password_is_accepted_on_create():
    assert UserCreate(username="jperez", email="j@x.pe", password="ClaveSegura123!").password == "ClaveSegura123!"


def test_policy_applies_to_password_change_and_update():
    with pytest.raises(ValidationError):
        PasswordChange(current_password="ClaveSegura123!", new_password="1")
    with pytest.raises(ValidationError):
        UserUpdate(password="corta1")
    assert UserUpdate(role="viewer").password is None
