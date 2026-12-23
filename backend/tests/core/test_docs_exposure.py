"""PR-57: la documentacion de la API solo se expone fuera de produccion."""
import pytest

from app.core.config import docs_enabled


@pytest.mark.parametrize("env", ["development", "dev", "local", "test", "testing", " Development "])
def test_docs_disponibles_en_entornos_de_desarrollo(env):
    assert docs_enabled(env) is True


@pytest.mark.parametrize("env", ["production", "prod", " Production ", "staging", "", "desconocido"])
def test_docs_ocultas_en_produccion_y_entornos_desconocidos(env):
    assert docs_enabled(env) is False
