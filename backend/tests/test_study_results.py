"""Resultados del estudio contra la base de datos: cálculo al cerrar, corregir y anular, y exportación."""
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

import app.services.study_sessions as servicio
from app.models.audit_log import AuditLog
from app.models.study_catalog import StudyTemplate
from app.models.study_results import StudyResult
from app.schemas.study_sessions import ParticipantIn, SessionIn
from app.services.study_catalog import freeze_template, load_directory
from app.services.study_results import (
    calcular_ejercicio, csv_ancho, csv_largo, csv_tareas, progreso, recalcular_todo, recalcular_y_auditar, resumen_global,
)
from app.services.study_sessions import (
    close_session, create_participant, create_session, finish_task, load_session, override_tarea,
    registrar_informacion, start_session, start_task, void_session,
)

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"
T0 = datetime(2026, 12, 1, 9, 0, 0)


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
    for codigo in ("P02", "P03"):
        create_participant(db_session, ParticipantIn(codigo=codigo, perfil="operador"))
    return db_session


def _tid(db):
    return db.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()


def _sesion(db, codigo):
    s = create_session(db, SessionIn(template_id=_tid(db), fase="postest", participante_codigo=codigo,
                                     modo_captura="sistema"), observador="obs")
    return start_session(db, s)


def _fila(s, orden):
    return next(f for f in s.tareas if f.tarea_plantilla.orden == orden)


def _tarea(db, reloj, s, orden, minutos, artefactos=()):
    t = _fila(s, orden)
    start_task(db, s, t.id)
    reloj.avanzar(minutos * 60)
    finish_task(db, s, t.id, incompleta=False, motivo=None, artefactos=list(artefactos))


def _cerrar(db, reloj, s, minutos: dict):
    for orden in range(1, 7):
        arte = ["E01-S02", "E01-S04"] if orden == 6 else ()
        _tarea(db, reloj, s, orden, minutos[orden], arte)
    for info in s.infos:
        registrar_informacion(db, s, info.id, "obs", disponible=False)
    reloj.avanzar(60)
    return close_session(db, load_session(db, s.id))


def _todas_a_un_minuto():
    return {n: 1 for n in range(1, 7)}


def _resultado(db, fase="postest"):
    return db.query(StudyResult).filter_by(template_id=_tid(db), version=1, fase=fase).one_or_none()


def test_cerrar_y_recalcular_guarda_el_valor_oficial(estudio, reloj):
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    override_tarea(estudio, load_session(estudio, s.id), _fila(s, 1).id, True, "Objeto existía con otro nombre")
    fila = calcular_ejercicio(estudio, _tid(estudio), 1, "postest")
    assert fila.registro_min == Decimal("1.00")
    assert fila.consulta_min == Decimal("1.00")
    assert fila.disponibilidad_pct == Decimal("0.00")
    assert fila.n_sesiones == 1


def test_corregir_una_tarea_recalcula_d1(estudio, reloj):
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    s = load_session(estudio, s.id)
    override_tarea(estudio, s, _fila(s, 1).id, True, "Objeto existía con otro nombre")
    assert calcular_ejercicio(estudio, _tid(estudio), 1, "postest").registro_min == Decimal("1.00")
    override_tarea(estudio, load_session(estudio, s.id), _fila(s, 1).id, False, "Se revisó y no cumple el criterio")
    assert calcular_ejercicio(estudio, _tid(estudio), 1, "postest").registro_min is None


def test_anular_una_sesion_la_saca_del_resultado(estudio, reloj):
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    s = load_session(estudio, s.id)
    override_tarea(estudio, s, _fila(s, 1).id, True, "Objeto existía con otro nombre")
    assert calcular_ejercicio(estudio, _tid(estudio), 1, "postest").n_sesiones == 1
    void_session(estudio, load_session(estudio, s.id), "Sesión de prueba anulada")
    fila = calcular_ejercicio(estudio, _tid(estudio), 1, "postest")
    assert fila.n_sesiones == 0 and fila.registro_min is None


def test_el_agregado_de_dos_sesiones_no_es_promedio_de_promedios(estudio, reloj):
    # P02: dos registros correctos de 1 min cada uno (promedio 1,00).
    # P03: un registro correcto de 4 min (promedio 4,00). Agregado: 360 s / 3 / 60 = 2,00.
    # Promedio de promedios: (1 + 4) / 2 = 2,50. El oficial es 2,00.
    a = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, a, {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1})
    a = load_session(estudio, a.id)
    override_tarea(estudio, a, _fila(a, 1).id, True, "Objeto existía con otro nombre")
    override_tarea(estudio, a, _fila(a, 2).id, True, "Objeto existía con otro nombre")
    b = _sesion(estudio, "P03")
    _cerrar(estudio, reloj, b, {1: 4, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1})
    b = load_session(estudio, b.id)
    override_tarea(estudio, b, _fila(b, 1).id, True, "Objeto existía con otro nombre")
    fila = calcular_ejercicio(estudio, _tid(estudio), 1, "postest")
    assert fila.n_sesiones == 2
    assert fila.registro_min == Decimal("2.00")


def test_recalcular_deja_bitacora_study_calculo(estudio, reloj):
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    recalcular_y_auditar(estudio, None, load_session(estudio, s.id))
    entradas = estudio.query(AuditLog).filter(AuditLog.action == "study.calculo").all()
    assert len(entradas) >= 1 and "ejercicio" in entradas[-1].detail


def test_resumen_y_progreso_reflejan_la_sesion(estudio, reloj):
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    s = load_session(estudio, s.id)
    override_tarea(estudio, s, _fila(s, 1).id, True, "Objeto existía con otro nombre")
    calcular_ejercicio(estudio, _tid(estudio), 1, "postest")
    resumen = resumen_global(estudio)
    assert resumen["registro_min"]["postest"] == Decimal("1.00")
    assert resumen["n_ejercicios"]["postest"] == 1
    assert resumen["pares_completos"] == 0
    avance = progreso(estudio)
    assert avance["realizadas"] == 1
    assert "P02" in avance["participantes"]
    assert avance["previstas"] == 1 * len(avance["participantes"]) * 2  # solo E01 está congelado


def test_exportaciones_csv_tienen_cabecera_y_filas(estudio, reloj):
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    calcular_ejercicio(estudio, _tid(estudio), 1, "postest")
    ancho = csv_ancho(estudio).lstrip("\ufeff").splitlines()
    assert ancho[0].startswith("ejercicio,version,fase,d1_min,d2_pct,d3_min,d4_pct")
    assert ancho[1].startswith("E01,1,postest,")
    largo = csv_largo(estudio).lstrip("\ufeff").splitlines()
    assert largo[0] == "ejercicio,fase,indicador,valor"
    assert len([x for x in largo if x.startswith("E01,postest,")]) == 4
    tareas = csv_tareas(estudio).lstrip("\ufeff").splitlines()
    assert len(tareas) == 1 + 6  # cabecera + 6 tareas de la sesión cerrada


def test_recalcular_todo_rellena_sesiones_cerradas_sin_resultado(estudio, reloj):
    # Simula una sesión cerrada antes de existir el cálculo: cerrada, sin fila en study_results.
    s = _sesion(estudio, "P02")
    _cerrar(estudio, reloj, s, _todas_a_un_minuto())
    estudio.query(StudyResult).delete()
    estudio.commit()
    assert _resultado(estudio) is None
    assert recalcular_todo(estudio) == 1
    assert _resultado(estudio).n_sesiones == 1


def test_el_avance_solo_cuenta_la_ultima_version_congelada(estudio):
    """E01 v1 y v3 congeladas son un solo ejercicio de la tesis, no dos."""
    freeze_template(estudio, estudio.query(StudyTemplate).filter_by(codigo="E01", version=3).one(), "obs")
    avance = progreso(estudio)
    assert [(e["ejercicio"], e["version"]) for e in avance["ejercicios"]] == [("E01", 3)]
    assert avance["previstas"] == len(avance["participantes"]) * 2
