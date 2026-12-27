"""Evaluación automática del estudio contra el repositorio real (cop_incidents)."""
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import app.services.study_sessions as servicio
from app.models.cop import Incident
from app.models.study_catalog import StudyTemplate
from app.schemas.study_sessions import ParticipantIn, SessionIn
from app.services.study_catalog import freeze_template, load_directory
from app.services.study_sessions import (
    StudyError, close_session, create_participant, create_session, finish_task, load_session,
    override_registro, override_tarea, registrar_informacion, start_session, start_task,
)

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"
T0 = datetime(2026, 12, 1, 9, 0, 0)
REGION = "Región Simulada Norte"


@pytest.fixture
def reloj(monkeypatch):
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
    freeze_template(db_session, db_session.query(StudyTemplate).filter_by(codigo="E01", version=1).one(), "obs")
    create_participant(db_session, ParticipantIn(codigo="P02", perfil="operador"))
    return db_session


def _postest(db):
    tid = db.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()
    s = create_session(db, SessionIn(template_id=tid, fase="postest", participante_codigo="P02",
                                     modo_captura="sistema"), observador="obs")
    return start_session(db, s)


def _fila(s, orden):
    return next(f for f in s.tareas if f.tarea_plantilla.orden == orden)


def _ejecutar(db, reloj, s, orden, artefactos, incompleta=False, motivo=None):
    t = _fila(s, orden)
    start_task(db, s, t.id)
    reloj.avanzar(60)
    finish_task(db, s, t.id, incompleta=incompleta, motivo=motivo, artefactos=artefactos)
    return _fila(s, orden)


def _incidente(db, momento, tipo="deslizamiento", severidad="medio", region=REGION, actualizado=None):
    inc = Incident(incident_type=tipo, title="Incidente de prueba", region=region, severity=severidad,
                   source_system="estudio", created_at=momento, updated_at=actualizado or momento)
    db.add(inc)
    db.flush()
    return inc


# ── tareas de registro y actualización ──

def test_registro_correcto_con_objeto_creado_en_la_ventana(estudio, reloj):
    s = _postest(estudio)
    reloj.avanzar(10)  # la tarea 1 empieza a T0+10
    inc = _incidente(estudio, reloj.ahora + timedelta(seconds=20))
    f = _ejecutar(estudio, reloj, s, 1, [str(inc.id)])
    assert f.evaluacion_auto == "correcta" and f.correcta_final is True
    assert f.detalle_evaluacion["artefactos"][0]["en_ventana"] is True


def test_registro_con_severidad_distinta_es_incorrecto(estudio, reloj):
    s = _postest(estudio)
    inc = _incidente(estudio, reloj.ahora + timedelta(seconds=5), severidad="alto")
    f = _ejecutar(estudio, reloj, s, 1, [str(inc.id)])
    assert f.correcta_final is False
    campos = f.detalle_evaluacion["artefactos"][0]["campos"]
    assert next(c for c in campos if c["campo"] == "severidad")["coincide"] is False


def test_objeto_creado_antes_de_la_tarea_no_cuenta(estudio, reloj):
    s = _postest(estudio)
    inc = _incidente(estudio, T0 - timedelta(hours=1))
    f = _ejecutar(estudio, reloj, s, 1, [str(inc.id)])
    assert f.correcta_final is False
    assert f.detalle_evaluacion["artefactos"][0]["en_ventana"] is False


def test_registro_sin_artefactos_es_incorrecto(estudio, reloj):
    s = _postest(estudio)
    f = _ejecutar(estudio, reloj, s, 1, [])
    assert f.correcta_final is False
    assert f.detalle_evaluacion["nota"] == "sin artefactos"


def test_artefacto_inexistente_o_invalido_no_rompe_la_evaluacion(estudio, reloj):
    s = _postest(estudio)
    f = _ejecutar(estudio, reloj, s, 1, ["no-es-un-uuid", "00000000-0000-0000-0000-000000000000"])
    assert f.correcta_final is False
    assert all(a["encontrado"] is False for a in f.detalle_evaluacion["artefactos"])


def test_actualizacion_mira_la_fecha_de_actualizacion(estudio, reloj):
    s = _postest(estudio)
    # Tareas 1 a 4 primero, para llegar a la 5 con su ventana.
    for orden in (1, 2, 3, 4):
        _ejecutar(estudio, reloj, s, orden, [])
    inc = _incidente(estudio, T0 - timedelta(hours=2), severidad="alto",
                     actualizado=reloj.ahora + timedelta(seconds=30))
    f = _ejecutar(estudio, reloj, s, 5, [str(inc.id)])
    assert f.evaluacion_auto == "correcta" and f.correcta_final is True


def test_consulta_con_las_claves_esperadas(estudio, reloj):
    s = _postest(estudio)
    for orden in (1, 2, 3, 4, 5):
        _ejecutar(estudio, reloj, s, orden, [])
    f = _ejecutar(estudio, reloj, s, 6, ["E01-S02", "e01-s04"])
    assert f.correcta_final is True


def test_tarea_incompleta_no_se_evalua(estudio, reloj):
    s = _postest(estudio)
    f = _ejecutar(estudio, reloj, s, 1, [], incompleta=True, motivo="El sistema no respondió")
    assert f.evaluacion_auto == "incompleta" and f.correcta_final is False


# ── integración de F-02 al cerrar ──

def _completar(db, reloj, s, artefactos_registro):
    for orden in range(1, 7):
        arte = artefactos_registro if orden == 1 else []
        if orden == 6:
            arte = ["E01-S02", "E01-S04"]
        _ejecutar(db, reloj, s, orden, arte)
    for info in s.infos:
        registrar_informacion(db, s, info.id, "obs", disponible=False)


def test_al_cerrar_un_registro_con_un_unico_objeto_se_integra(estudio, reloj):
    s = _postest(estudio)
    inc = _incidente(estudio, reloj.ahora + timedelta(seconds=5))
    _completar(estudio, reloj, s, [str(inc.id)])
    reloj.avanzar(10)
    cerrada = close_session(estudio, load_session(estudio, s.id))
    por_clave = {r.registro_plantilla.clave: r for r in cerrada.registros}
    assert por_clave["E01-R01"].integrado_auto is True
    assert por_clave["E01-R01"].integrado_final is True
    assert por_clave["E01-R02"].integrado_auto is False
    assert "ningún objeto" in por_clave["E01-R02"].detalle["nota"]


def test_dos_objetos_que_cumplen_el_criterio_son_duplicado(estudio, reloj):
    s = _postest(estudio)
    a = _incidente(estudio, reloj.ahora + timedelta(seconds=5))
    b = _incidente(estudio, reloj.ahora + timedelta(seconds=6))
    _completar(estudio, reloj, s, [str(a.id), str(b.id)])
    reloj.avanzar(10)
    cerrada = close_session(estudio, load_session(estudio, s.id))
    r1 = next(r for r in cerrada.registros if r.registro_plantilla.clave == "E01-R01")
    assert r1.integrado_auto is False
    assert r1.detalle["nota"].startswith("duplicado")


def test_no_se_cierra_con_tareas_pendientes(estudio, reloj):
    s = _postest(estudio)
    _ejecutar(estudio, reloj, s, 1, [])
    with pytest.raises(StudyError, match="faltan resultados"):
        close_session(estudio, load_session(estudio, s.id))


# ── corrección del observador ──

def test_el_observador_corrige_una_tarea_con_motivo(estudio, reloj):
    s = _postest(estudio)
    f = _ejecutar(estudio, reloj, s, 1, [])
    assert f.correcta_final is False
    anterior, nuevo = override_tarea(estudio, s, f.id, True, "El objeto existía con otro nombre")
    assert (anterior, nuevo) == (False, True)
    assert _fila(s, 1).correcta_final is True
    assert _fila(s, 1).motivo_correccion == "El objeto existía con otro nombre"
    assert _fila(s, 1).evaluacion_auto == "incorrecta"  # la evaluación automática no se borra


def test_no_se_corrige_una_tarea_que_no_terminó(estudio, reloj):
    s = _postest(estudio)
    with pytest.raises(StudyError, match="solo se corrige una tarea finalizada"):
        override_tarea(estudio, s, _fila(s, 2).id, True, "motivo válido")


def test_el_observador_corrige_la_integracion_de_un_registro(estudio, reloj):
    s = _postest(estudio)
    _completar(estudio, reloj, s, [])
    reloj.avanzar(10)
    close_session(estudio, load_session(estudio, s.id))
    r = next(r for r in load_session(estudio, s.id).registros if r.registro_plantilla.clave == "E01-R03")
    anterior, nuevo = override_registro(estudio, load_session(estudio, s.id), r.id, True, "Integrado por fuera del sistema")
    assert (anterior, nuevo) == (False, True)
