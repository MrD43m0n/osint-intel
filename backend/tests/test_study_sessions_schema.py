"""Entradas de la API de sesiones del estudio: reglas de validación (sin base de datos)."""
from datetime import datetime

import pytest
from pydantic import ValidationError

from app.schemas.study_sessions import ManualTaskIn, ParticipantIn, SessionIn, VoidIn


def _sesion(**cambios) -> dict:
    base = {"template_id": 1, "fase": "pretest", "participante_codigo": "P01", "modo_captura": "manual"}
    base.update(cambios)
    return base


def test_pretest_solo_en_modo_manual():
    with pytest.raises(ValidationError, match="modo manual"):
        SessionIn(**_sesion(modo_captura="sistema"))


def test_postest_solo_en_modo_sistema():
    with pytest.raises(ValidationError, match="modo sistema"):
        SessionIn(**_sesion(fase="postest", modo_captura="manual"))


def test_postest_en_modo_sistema_es_valido():
    assert SessionIn(**_sesion(fase="postest", modo_captura="sistema")).fase == "postest"


@pytest.mark.parametrize("codigo", ["P1", "p01", "P001", "E01"])
def test_codigo_de_participante_con_formato_fijo(codigo):
    with pytest.raises(ValidationError):
        SessionIn(**_sesion(participante_codigo=codigo))
    with pytest.raises(ValidationError):
        ParticipantIn(codigo=codigo, perfil="operador")


def test_fin_debe_ser_posterior_al_inicio():
    inicio = datetime(2026, 12, 1, 9, 0, 0)
    with pytest.raises(ValidationError, match="posterior"):
        ManualTaskIn(orden=1, inicio=inicio, fin=inicio, correcta=True)
    with pytest.raises(ValidationError, match="posterior"):
        ManualTaskIn(orden=1, inicio=inicio, fin=datetime(2026, 12, 1, 8, 59, 59), correcta=True)


def test_fin_posterior_con_segundos_es_valido():
    t = ManualTaskIn(orden=1, inicio=datetime(2026, 12, 1, 9, 0, 0), fin=datetime(2026, 12, 1, 9, 0, 1),
                     correcta=True)
    assert t.fin > t.inicio


def test_anular_exige_motivo():
    with pytest.raises(ValidationError):
        VoidIn(motivo="no")
    assert VoidIn(motivo="Participante se desconectó").motivo.startswith("Participante")
