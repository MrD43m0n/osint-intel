"""PR-84: validate_production() cerraba mal ENV="", aceptaba JWT_ALGORITHM=none y una clave de Redis de un carácter."""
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
    RATE_LIMIT_ENABLED=True,
)


def _settings(**overrides) -> Settings:
    return Settings(_env_file=None, **{**BASE, **overrides})


def test_env_vacio_se_valida_como_produccion():
    s = _settings(ENV="")
    assert s.ENV == "production"
    with pytest.raises(RuntimeError, match="FATAL"):
        _settings(ENV="", JWT_SECRET="corto").validate_production()


@pytest.mark.parametrize("alg", ["none", "RS256", ""])
def test_algoritmo_jwt_no_hmac_se_rechaza(alg):
    with pytest.raises(RuntimeError, match="JWT_ALGORITHM"):
        _settings(JWT_ALGORITHM=alg).validate_production()


@pytest.mark.parametrize("alg", ["HS256", "HS384", "HS512"])
def test_algoritmo_jwt_hmac_se_acepta(alg):
    _settings(JWT_ALGORITHM=alg).validate_production()


def test_redis_password_de_un_caracter_se_rechaza():
    with pytest.raises(RuntimeError, match="Redis"):
        _settings(REDIS_URL="redis://:x@redis:6379/0").validate_production()


def test_redis_password_fuerte_se_acepta():
    _settings().validate_production()


def test_configuracion_de_desarrollo_sigue_sin_validar():
    _settings(ENV="development", JWT_SECRET="", REDIS_URL="redis://redis:6379/0").validate_production()
