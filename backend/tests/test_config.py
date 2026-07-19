import pytest
from app.core.config import settings


def test_config_has_required_fields():
    assert hasattr(settings, "DATABASE_URL")
    assert hasattr(settings, "KAFKA_BOOTSTRAP_SERVERS")
    assert hasattr(settings, "REDIS_URL")


def test_config_has_risk_thresholds():
    assert settings.RISK_THRESHOLD_LOW == 0.3
    assert settings.RISK_THRESHOLD_MEDIUM == 0.6
    assert settings.RISK_THRESHOLD_HIGH == 0.8


def test_config_has_spike_settings():
    assert settings.SPIKE_WINDOW_HOURS >= 1
    assert settings.SPIKE_BASELINE_HOURS >= 1
    assert 0 < settings.SPIKE_THRESHOLD < 1.0


def test_config_pool_settings():
    assert settings.DB_POOL_SIZE >= 1
    assert settings.DB_MAX_OVERFLOW >= 1
