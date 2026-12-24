"""PR-27: validación de producción más estricta y sin filtrar la contraseña de la BD al log."""
import logging

import pytest

from app.core.config import Settings

STRONG = "Qz7pL2mK9vR4xN8bT1cW6yH3sF5dG0aJ"
BASE = dict(
    ENV="production",
    JWT_SECRET=STRONG,
    CORS_ORIGINS="https://osint.example.gob.pe",
    ADMIN_USERNAME="coordinador-cop",
    ADMIN_PASSWORD="Xq9!vlong-unique-7731",
    DATABASE_URL="postgresql+psycopg2://app:Xq9!vlong-unique-7731@db:5432/osint",
    REDIS_URL="redis://:Xq9-redis-unique-7731@redis:6379/0",
    RATE_LIMIT_ENABLED=True,  # explícito: tests/conftest.py fija false en el entorno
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


@pytest.mark.parametrize("env", ["Production", " prod ", "PRODUCTION", "prod"])
def test_env_variants_are_treated_as_production(env):
    """PR-27: estas variantes saltaban validate_production() antes de normalizar ENV."""
    s = _settings(ENV=env, JWT_SECRET="corto")
    assert s.ENV == "production"
    with pytest.raises(RuntimeError, match="JWT_SECRET es demasiado corto"):
        s.validate_production()


def test_unknown_env_fails_closed():
    with pytest.raises(RuntimeError, match="JWT_SECRET es demasiado corto"):
        _settings(ENV="staging", JWT_SECRET="corto").validate_production()


@pytest.mark.parametrize("origins", ["*,https://a.gob.pe", "https://a.gob.pe,*"])
def test_wildcard_cors_anywhere_in_list_is_rejected(origins):
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        _settings(CORS_ORIGINS=origins).validate_production()


def test_numeric_admin_password_is_rejected():
    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD es un valor por defecto"):
        _settings(ADMIN_PASSWORD="123456").validate_production()


def test_redis_url_without_password_is_rejected():
    with pytest.raises(RuntimeError, match="REDIS_URL no tiene contraseña"):
        _settings(REDIS_URL="redis://redis:6379/0").validate_production()


def test_long_jwt_expiration_is_rejected():
    with pytest.raises(RuntimeError, match="JWT_EXPIRATION_HOURS"):
        _settings(JWT_EXPIRATION_HOURS=8760).validate_production()


def test_rate_limit_cannot_be_disabled_in_production():
    # PR-69: RATE_LIMIT_ENABLED=false no es válido en producción.
    with pytest.raises(RuntimeError, match="RATE_LIMIT_ENABLED"):
        _settings(RATE_LIMIT_ENABLED=False).validate_production()


def test_rate_limit_enabled_is_accepted_in_production():
    _settings(RATE_LIMIT_ENABLED=True).validate_production()
