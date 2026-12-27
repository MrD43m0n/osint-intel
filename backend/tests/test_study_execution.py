"""Modo ejercicio del postest: cronómetros por tarea, marcas de información y contadores.

El reloj del servidor se controla con un fixture para comprobar tiempos exactos.
"""
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import app.services.study_sessions as servicio
from app.models.study_catalog import StudyTemplate
from app.models.study_sessions import StudySession
from app.schemas.study_sessions import ParticipantIn, SessionIn
from app.services.study_catalog import freeze_template, load_directory
from app.services.study_sessions import (
    StudyError, contadores, create_participant, create_session, finish_task, registrar_informacion,
    resumen_participante, start_session, start_task,
)

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"
T0 = datetime(2026, 12, 1, 9, 0, 0)


@pytest.fixture
def reloj(monkeypatch):
    """Reloj del servidor controlable. Avanzar: reloj.avanzar(segundos)."""
    class Reloj:
        ahora = T0

        def avanzar(self, segundos: float):
            self.ahora = self.ahora + timedelta(seconds=segundos)

    r = Reloj()
    monkeypatch.setattr(servicio, "utcnow", lambda: r.ahora)
    return r


@pytest.fixture
def estudio(db_session):
    assert load_directory(db_session, CATALOG).errors == []
    e01 = db_session.query(StudyTemplate).filter_by(codigo="E01", version=1).one()
    freeze_template(db_session, e01, "observador")
    create_participant(db_session, ParticipantIn(codigo="P02", perfil="operador"))
    return db_session


def _postest_en_curso(db) -> StudySession:
    tid = db.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()
    s = create_session(db, SessionIn(template_id=tid, fase="postest", participante_codigo="P02",
                                     modo_captura="sistema"), observador="observador")
    return start_session(db, s)


def _tarea(s, orden):
    return next(f for f in s.tareas if f.tarea_plantilla.orden == orden)


def _info(s, clave):
    return next(f for f in s.infos if f.info_plantilla.clave == clave)


# ── cronómetro por tarea ──

def test_iniciar_tarea_guarda_la_hora_del_servidor(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    t = _tarea(s, 1)
    assert t.estado == "en_curso"
    assert t.inicio == T0
    c = contadores(s)
    assert c["tarea_actual"] == 1 and c["en_curso"] is True


def test_solo_una_tarea_en_curso_a_la_vez(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    with pytest.raises(StudyError, match="ya hay una tarea en curso"):
        start_task(estudio, s, _tarea(s, 2).id)


def test_finalizar_calcula_la_duracion(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    reloj.avanzar(90)
    finish_task(estudio, s, _tarea(s, 1).id, incompleta=False, motivo=None, artefactos=["inc-12"])
    t = _tarea(s, 1)
    assert t.estado == "completada"
    assert t.duracion_seg == 90
    assert t.artefactos == ["inc-12"]


def test_no_se_finaliza_una_tarea_que_no_esta_en_curso(estudio, reloj):
    s = _postest_en_curso(estudio)
    with pytest.raises(StudyError, match="no está en curso"):
        finish_task(estudio, s, _tarea(s, 1).id, incompleta=False, motivo=None, artefactos=[])


def test_una_tarea_terminada_no_se_vuelve_a_iniciar(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    finish_task(estudio, s, _tarea(s, 1).id, incompleta=False, motivo=None, artefactos=[])
    with pytest.raises(StudyError, match="ya fue finalizada"):
        start_task(estudio, s, _tarea(s, 1).id)


def test_incompleta_exige_motivo(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    with pytest.raises(StudyError, match="motivo"):
        finish_task(estudio, s, _tarea(s, 1).id, incompleta=True, motivo="no", artefactos=[])
    finish_task(estudio, s, _tarea(s, 1).id, incompleta=True, motivo="El sistema no respondió", artefactos=[])
    assert _tarea(s, 1).estado == "incompleta"
    assert _tarea(s, 1).detalle_evaluacion["motivo"] == "El sistema no respondió"


def test_el_cronometro_solo_corre_en_sesiones_de_sistema(estudio, reloj):
    tid = estudio.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()
    pre = create_session(estudio, SessionIn(template_id=tid, fase="pretest", participante_codigo="P02",
                                            modo_captura="manual"), observador="observador")
    with pytest.raises(StudyError, match="modo sistema"):
        start_task(estudio, pre, _tarea(pre, 1).id)


def test_no_se_inicia_una_tarea_si_la_sesion_no_esta_en_curso(estudio, reloj):
    tid = estudio.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()
    s = create_session(estudio, SessionIn(template_id=tid, fase="postest", participante_codigo="P02",
                                          modo_captura="sistema"), observador="observador")
    with pytest.raises(StudyError, match="no está en curso"):
        start_task(estudio, s, _tarea(s, 1).id)


def test_tarea_de_otra_sesion_no_existe(estudio, reloj):
    s = _postest_en_curso(estudio)
    with pytest.raises(StudyError) as info:
        start_task(estudio, s, 999999)
    assert info.value.status == 404


# ── información requerida (F-03) ──

def test_minuto_igual_al_plazo_cuenta_como_a_tiempo(estudio, reloj):
    s = _postest_en_curso(estudio)
    reloj.avanzar(10 * 60)  # E01-I01 tiene plazo de 10 min
    registrar_informacion(estudio, s, _info(s, "E01-I01").id, "oficial", disponible=True)
    i = _info(s, "E01-I01")
    assert float(i.minuto_disponible) == 10.0
    assert i.a_tiempo is True
    assert i.confirmado_por == "oficial"


def test_minuto_fuera_de_plazo_no_cuenta(estudio, reloj):
    s = _postest_en_curso(estudio)
    reloj.avanzar(10 * 60 + 1)
    registrar_informacion(estudio, s, _info(s, "E01-I01").id, "oficial", disponible=True)
    assert _info(s, "E01-I01").a_tiempo is False


def test_informacion_nunca_disponible(estudio, reloj):
    s = _postest_en_curso(estudio)
    registrar_informacion(estudio, s, _info(s, "E01-I02").id, "oficial", disponible=False)
    i = _info(s, "E01-I02")
    assert i.a_tiempo is False and i.minuto_disponible is None and i.disponible_en is None


def test_una_informacion_solo_se_registra_una_vez(estudio, reloj):
    s = _postest_en_curso(estudio)
    registrar_informacion(estudio, s, _info(s, "E01-I03").id, "oficial", disponible=False)
    with pytest.raises(StudyError, match="ya tiene resultado"):
        registrar_informacion(estudio, s, _info(s, "E01-I03").id, "oficial", disponible=True)


# ── contadores y acumulado ──

def test_contadores_de_la_cabecera(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    reloj.avanzar(60)
    finish_task(estudio, s, _tarea(s, 1).id, incompleta=False, motivo=None, artefactos=[])
    start_task(estudio, s, _tarea(s, 2).id)
    c = contadores(s)
    assert c["total_tareas"] == 6
    assert c["tarea_actual"] == 2
    assert c["completadas"] == 1
    assert c["en_curso"] is True


def test_acumulado_del_participante_cuenta_tareas_finalizadas(estudio, reloj):
    s = _postest_en_curso(estudio)
    start_task(estudio, s, _tarea(s, 1).id)
    finish_task(estudio, s, _tarea(s, 1).id, incompleta=False, motivo=None, artefactos=[])
    resumen = resumen_participante(estudio, "P02", "postest")
    assert resumen["tareas_finalizadas"] == 1
    assert resumen["ejercicios_cerrados"] == 0
    assert resumen["ejercicios_total"] == 20


def test_el_acumulado_no_mezcla_fases(estudio, reloj):
    _postest_en_curso(estudio)
    assert resumen_participante(estudio, "P02", "pretest")["tareas_finalizadas"] == 0
