"""La suite borra todas las tablas al terminar: solo puede correr contra una base de prueba."""
import pytest

from tests.conftest import exigir_base_de_prueba


@pytest.mark.parametrize("nombre", ["osint_db_test", "osint_test_db", "osint_estudio_test"])
def test_admite_bases_de_prueba(nombre):
    exigir_base_de_prueba(f"postgresql://u:c@localhost:5433/{nombre}")


@pytest.mark.parametrize("nombre", ["osint_db", "osint_estudio", "osint_estudio_mig", "contest", ""])
def test_rechaza_cualquier_otra_base(nombre):
    with pytest.raises(RuntimeError, match="rechazada"):
        exigir_base_de_prueba(f"postgresql://u:c@localhost:5433/{nombre}")
