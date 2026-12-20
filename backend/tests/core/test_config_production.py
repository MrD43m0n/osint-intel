"""PR-27: validación de producción más estricta y sin filtrar la contraseña de la BD al log."""
import logging

import pytest

from app.core.config import Settings

STRONG = "x" * 40
BASE = dict(
    ENV="production",
    JWT_SECRET=STRONG,
    CORS_ORIGINS="https://osint.example.gob.pe",
    ADMIN_USERNAME="admin",
    ADMIN_PASSWORD="Xq9!vlong-unique-7731",
    DATABASE_URL="postgresql+psycopg2://app:Xq9!vlong-unique-7731@db:5432/osint",
)


def _settings(**overrides) -> Settings:
    return Settings(_env_file=None, **{**BASE, **overrides})


def test_strong_production_config_is_accepted():
    _settings().validate_production()  # no lanza


def test_short_jwt_secret_is_rejected():
    with pytest.raises(RuntimeError, match="JWT_SECRET es demasiado corto"):
        _settings(JWT_SECRET="corto").validate_production()


def test_default_admin_password_is_rejected():
    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD es un valor por defecto"):
        _settings(ADMIN_PASSWORD="password").validate_production()


def test_default_database_password_is_rejected():
    with pytest.raises(RuntimeError, match="contraseña de la base de datos"):
        _settings(DATABASE_URL="postgresql+psycopg2://osint:osint@db:5432/osint").validate_production()


def test_database_password_is_never_logged(caplog):
    """Aunque la contraseña sea por defecto, el mensaje no debe contener su valor."""
    s = _settings(DATABASE_URL="postgresql+psycopg2://osint:changeme@db:5432/osint")
    with caplog.at_level(logging.WARNING), pytest.raises(RuntimeError):
        s.validate_production()
    assert "changeme" not in caplog.text
    for record in caplog.records:
        assert "changeme" not in record.getMessage()


def test_development_skips_production_checks():
    _settings(ENV="development", JWT_SECRET="", ADMIN_PASSWORD="password").validate_production()
