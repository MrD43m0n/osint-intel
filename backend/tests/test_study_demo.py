"""Datos DEMO del estudio: siembra, simulación de purga y purga confirmada."""
from pathlib import Path

import pytest

from app.models.study_catalog import StudyTemplate
from app.models.study_results import StudyResult
from app.models.study_sessions import StudyParticipant, StudySession
from app.services.study_catalog import freeze_template, load_directory
from app.services.study_demo import CODIGO_DEMO, DemoError, purgar_demo, sembrar_demo

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"


@pytest.fixture
def estudio(db_session):
    assert load_directory(db_session, CATALOG).errors == []
    freeze_template(db_session, db_session.query(StudyTemplate).filter_by(codigo="E01", version=1).one(), "obs")
    return db_session


def test_sembrar_crea_una_sesion_demo_cerrada_con_resultados_marcados(estudio):
    mensaje = sembrar_demo(estudio)
    assert "creada" in mensaje
    s = estudio.query(StudySession).filter_by(demo=True).one()
    assert s.estado == "cerrada" and s.fase == "postest"
    fila = estudio.query(StudyResult).filter_by(template_id=s.template_id, version=1, fase="postest").one()
    assert fila.demo is True and fila.n_sesiones == 1
    assert fila.registro_min is not None  # la corrección ficticia de la tarea 1 da datos a D1


def test_sembrar_dos_veces_no_duplica(estudio):
    sembrar_demo(estudio)
    assert "Ya existe" in sembrar_demo(estudio)
    assert estudio.query(StudySession).filter_by(demo=True).count() == 1


def test_sembrar_exige_plantilla_congelada(estudio):
    plantilla = estudio.query(StudyTemplate).filter_by(codigo="E01", version=1).one()
    plantilla.estado = "borrador"
    estudio.commit()
    with pytest.raises(DemoError, match="congelado"):
        sembrar_demo(estudio)


def test_purga_sin_confirmar_no_borra_nada(estudio):
    sembrar_demo(estudio)
    r = purgar_demo(estudio, confirmar=False)
    assert r["confirmado"] is False and r["sesiones"] == 1
    assert estudio.query(StudySession).filter_by(demo=True).count() == 1


def test_purga_confirmada_borra_sesion_participante_y_deja_resultados_limpios(estudio):
    sembrar_demo(estudio)
    purgar_demo(estudio, confirmar=True)
    assert estudio.query(StudySession).filter_by(demo=True).count() == 0
    assert estudio.query(StudyParticipant).filter_by(codigo=CODIGO_DEMO).count() == 0
    fila = estudio.query(StudyResult).filter_by(fase="postest").one()
    assert fila.demo is False and fila.n_sesiones == 0 and fila.registro_min is None
