"""Sesiones del estudio sobre PostgreSQL: alta, carga manual de fichas, cierre, anulación y unicidad."""
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.study_catalog import StudyTemplate
from app.models.study_sessions import StudySession
from app.schemas.study_sessions import ManualCaptureIn, ManualInfoIn, ManualRecordIn, ManualTaskIn, ParticipantIn, SessionIn
from app.services.study_catalog import freeze_template, load_directory
from app.services.study_sessions import (
    StudyError, close_session, create_participant, create_session, load_session, manual_capture,
    session_dict, start_session, void_session,
)

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"
T0 = datetime(2026, 12, 1, 9, 0, 0)


@pytest.fixture
def estudio(db_session):
    assert load_directory(db_session, CATALOG).errors == []
    plantilla = db_session.query(StudyTemplate).filter_by(codigo="E01", version=1).one()
    freeze_template(db_session, plantilla, "observador")
    create_participant(db_session, ParticipantIn(codigo="P01", perfil="operador"))
    create_participant(db_session, ParticipantIn(codigo="P02", perfil="operador"))
    create_participant(db_session, ParticipantIn(codigo="P09", perfil="oficial"))
    return db_session


def _id_e01(db) -> int:
    return db.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()


def _abrir(db, fase="pretest", participante="P01", demo=False, oficial=None, template_id=None):
    modo = "manual" if fase == "pretest" else "sistema"
    return create_session(
        db,
        SessionIn(template_id=template_id or _id_e01(db), fase=fase, participante_codigo=participante,
                  oficial_codigo=oficial, modo_captura=modo, demo=demo),
        observador="observador",
    )


def _ficha_completa(db, s: StudySession, minuto: float = 9, duracion_min: int = 10) -> ManualCaptureIn:
    s = load_session(db, s.id)
    return ManualCaptureIn(
        tareas=[ManualTaskIn(orden=f.tarea_plantilla.orden, inicio=T0,
                             fin=datetime(2026, 12, 1, 9, duracion_min, 0), correcta=True) for f in s.tareas],
        registros=[ManualRecordIn(clave=f.registro_plantilla.clave, integrado=True) for f in s.registros],
        informaciones=[ManualInfoIn(clave=f.info_plantilla.clave, minuto_disponible=minuto) for f in s.infos],
    )


# ── alta ──

def test_alta_crea_filas_f01_f02_y_f03_pendientes(estudio):
    s = _abrir(estudio)
    s = load_session(estudio, s.id)
    assert s.estado == "preparada"
    assert s.region == f"EST-S{s.id:03d}"
    assert len(s.tareas) == 6 and all(t.estado == "pendiente" for t in s.tareas)
    assert len(s.registros) == 4 and all(r.integrado_final is None for r in s.registros)
    assert len(s.infos) == 3 and all(i.a_tiempo is None for i in s.infos)


def test_sesion_real_exige_plantilla_congelada(estudio):
    e02 = estudio.query(StudyTemplate).filter_by(codigo="E02", version=1).one()
    with pytest.raises(StudyError, match="congelada"):
        _abrir(estudio, template_id=e02.id)


def test_demostracion_admite_borradores(estudio):
    e02 = estudio.query(StudyTemplate).filter_by(codigo="E02", version=1).one()
    s = _abrir(estudio, template_id=e02.id, demo=True)
    assert s.demo is True


def test_el_oficial_debe_tener_perfil_oficial(estudio):
    with pytest.raises(StudyError, match="perfil"):
        _abrir(estudio, oficial="P02")
    assert _abrir(estudio, participante="P02", oficial="P09").oficial_codigo == "P09"


def test_participante_inexistente_da_404(estudio):
    with pytest.raises(StudyError, match="no existe") as info:
        _abrir(estudio, participante="P07")
    assert info.value.status == 404


def test_no_hay_dos_sesiones_activas_del_mismo_participante(estudio):
    _abrir(estudio)
    with pytest.raises(StudyError, match="ya tiene una sesión"):
        _abrir(estudio)


def test_la_restriccion_de_base_impide_duplicar_aunque_se_salte_el_servicio(estudio):
    _abrir(estudio)
    with pytest.raises(IntegrityError):
        with estudio.begin_nested():
            estudio.add(StudySession(
                template_id=_id_e01(estudio), version=1, fase="pretest", participante_codigo="P01",
                modo_captura="manual", estado="preparada", demo=False,
            ))


def test_anulada_libera_el_cupo_del_participante(estudio):
    s = _abrir(estudio)
    void_session(estudio, s, "Fichas perdidas durante la captura")
    nueva = _abrir(estudio)
    assert nueva.id != s.id and nueva.estado == "preparada"


# ── carga manual (pretest) ──

def test_carga_manual_llena_las_tres_fichas(estudio):
    s = _abrir(estudio)
    manual_capture(estudio, s, _ficha_completa(estudio, s, minuto=9, duracion_min=10))
    s = load_session(estudio, s.id)
    assert s.estado == "en_curso"
    assert all(t.estado == "completada" and t.duracion_seg == 600 and t.correcta_final for t in s.tareas)
    assert all(r.integrado_final is True for r in s.registros)
    assert all(i.a_tiempo is True for i in s.infos)


def test_minuto_exacto_al_plazo_cuenta_como_a_tiempo(estudio):
    s = _abrir(estudio)
    plazo = {i.info_plantilla.clave: i.info_plantilla.plazo_min for i in load_session(estudio, s.id).infos}
    data = _ficha_completa(estudio, s)
    data.informaciones = [ManualInfoIn(clave=k, minuto_disponible=v) for k, v in plazo.items()]
    manual_capture(estudio, s, data)
    assert all(i.a_tiempo for i in load_session(estudio, s.id).infos)


def test_fuera_de_plazo_y_nunca_disponible_no_cuentan(estudio):
    s = _abrir(estudio)
    data = _ficha_completa(estudio, s)
    data.informaciones = [
        ManualInfoIn(clave="E01-I01", minuto_disponible=15),   # plazo 10: fuera
        ManualInfoIn(clave="E01-I02", minuto_disponible=None),  # nunca disponible
        ManualInfoIn(clave="E01-I03", minuto_disponible=5),     # plazo 20: a tiempo
    ]
    manual_capture(estudio, s, data)
    por_clave = {i.info_plantilla.clave: i for i in load_session(estudio, s.id).infos}
    assert por_clave["E01-I01"].a_tiempo is False
    assert por_clave["E01-I02"].a_tiempo is False and por_clave["E01-I02"].minuto_disponible is None
    assert por_clave["E01-I03"].a_tiempo is True


def test_la_captura_debe_cubrir_todas_las_filas(estudio):
    s = _abrir(estudio)
    data = _ficha_completa(estudio, s)
    data.tareas = data.tareas[:-1]
    with pytest.raises(StudyError, match="faltan"):
        manual_capture(estudio, s, data)


def test_la_captura_no_admite_filas_ajenas_a_la_plantilla(estudio):
    s = _abrir(estudio)
    data = _ficha_completa(estudio, s)
    data.registros.append(ManualRecordIn(clave="E01-R99", integrado=True))
    with pytest.raises(StudyError, match="no pertenecen"):
        manual_capture(estudio, s, data)


def test_la_captura_solo_en_modo_manual(estudio):
    s = _abrir(estudio, fase="postest", participante="P02")
    with pytest.raises(StudyError, match="modo manual"):
        manual_capture(estudio, s, _ficha_completa(estudio, s))


# ── cierre, inicio y anulación ──

def test_cerrar_sin_datos_se_rechaza(estudio):
    s = _abrir(estudio)
    with pytest.raises(StudyError, match="en curso"):
        close_session(estudio, s)


def test_cierre_tras_la_carga_manual(estudio):
    s = _abrir(estudio)
    manual_capture(estudio, s, _ficha_completa(estudio, s))
    s = close_session(estudio, s)
    assert s.estado == "cerrada" and s.fin is not None


def test_no_se_carga_una_sesion_cerrada(estudio):
    s = _abrir(estudio)
    manual_capture(estudio, s, _ficha_completa(estudio, s))
    close_session(estudio, s)
    with pytest.raises(StudyError, match="cerrada o anulada"):
        manual_capture(estudio, s, _ficha_completa(estudio, s))


def test_iniciar_solo_sesiones_de_sistema_y_una_vez(estudio):
    pre = _abrir(estudio)
    with pytest.raises(StudyError, match="modo sistema"):
        start_session(estudio, pre)

    post = _abrir(estudio, fase="postest", participante="P02")
    start_session(estudio, post)
    assert post.estado == "en_curso" and post.inicio is not None
    with pytest.raises(StudyError, match="ya fue iniciada"):
        start_session(estudio, post)


def test_cerrar_postest_con_fichas_pendientes_se_rechaza(estudio):
    post = _abrir(estudio, fase="postest", participante="P02")
    start_session(estudio, post)
    with pytest.raises(StudyError, match="faltan resultados"):
        close_session(estudio, post)


def test_anular_exige_una_sola_vez(estudio):
    s = _abrir(estudio)
    void_session(estudio, s, "Error de captura del observador")
    assert s.estado == "anulada"
    assert "ANULADA: Error de captura" in s.notas
    with pytest.raises(StudyError, match="ya está anulada"):
        void_session(estudio, s, "Otra vez")


def test_resumen_no_muestra_claves_a_participantes(estudio):
    s = _abrir(estudio)
    as_participant = session_dict(load_session(estudio, s.id), observador=False, detalle=True)
    assert all("criterio" not in r for r in as_participant["registros"])
    assert all("detalle_evaluacion" not in t for t in as_participant["tareas"])
    as_admin = session_dict(load_session(estudio, s.id), observador=True, detalle=True)
    assert all("criterio" in r for r in as_admin["registros"])
