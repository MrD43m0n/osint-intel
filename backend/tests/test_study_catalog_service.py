"""Catálogo del estudio sobre PostgreSQL: carga idempotente, congelado, versiones y restricción única."""
import json
from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.study_catalog import StudyTemplate
from app.schemas.study_catalog import ExerciseSpec
from app.schemas.study_sessions import ParticipantIn, SessionIn
from app.services.study_catalog import CatalogError, freeze_template, load_directory, load_spec, new_version
from app.services.study_sessions import create_participant, create_session

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"


@pytest.fixture
def catalogo(db_session):
    report = load_directory(db_session, CATALOG)
    assert report.errors == []
    assert len(report.lines) == 23
    return db_session


def _plantilla(db, codigo: str, version: int = 1) -> StudyTemplate:
    return db.query(StudyTemplate).filter_by(codigo=codigo, version=version).one()


def _congelar_e01(db):
    # Sin versiones abiertas no se crea una nueva: se congelan las tres de E01 y se devuelve la última.
    for version in (1, 2, 3):
        plantilla = _plantilla(db, "E01", version)
        if plantilla.estado != "congelado":
            freeze_template(db, plantilla, "observador")
    return _plantilla(db, "E01", 3)


def test_primera_carga_crea_todas_las_plantillas(catalogo):
    assert catalogo.query(StudyTemplate).count() == 23
    e01 = _plantilla(catalogo, "E01")
    assert e01.estado == "borrador"
    assert len(e01.tareas) == 6 and len(e01.registros) == 4 and len(e01.informaciones) == 3


def test_segunda_carga_no_cambia_nada(catalogo):
    report = load_directory(catalogo, CATALOG)
    assert report.errors == []
    assert all(line.endswith("sin cambios") for line in report.lines)


def test_archivo_distinto_de_plantilla_congelada_se_rechaza(catalogo, tmp_path):
    freeze_template(catalogo, _plantilla(catalogo, "E01"), "observador")

    doc = json.loads((CATALOG / "E01.json").read_text(encoding="utf-8"))
    doc["titulo"] = "Título modificado después de congelar"
    (tmp_path / "E01.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    report = load_directory(catalogo, tmp_path)
    assert len(report.errors) == 1
    assert "congelada" in report.errors[0]
    assert report.lines == []


def test_load_spec_no_toca_una_plantilla_congelada(catalogo):
    t = freeze_template(catalogo, _plantilla(catalogo, "E01"), "observador")
    titulo_original = t.titulo

    doc = json.loads((CATALOG / "E01.json").read_text(encoding="utf-8"))
    doc["titulo"] = "Título modificado después de congelar"
    spec = ExerciseSpec.model_validate(doc)

    with pytest.raises(CatalogError, match="congelada"):
        load_spec(catalogo, spec)
    catalogo.refresh(t)
    assert t.titulo == titulo_original
    assert t.estado == "congelado"


def test_congelar_exige_plantilla_completa(catalogo):
    t = _plantilla(catalogo, "E03")
    t.escenario = ""
    with pytest.raises(CatalogError, match="no se puede congelar"):
        freeze_template(catalogo, t, "observador")


def test_congelar_dos_veces_se_rechaza(catalogo):
    t = _plantilla(catalogo, "E01")
    freeze_template(catalogo, t, "observador")
    with pytest.raises(CatalogError, match="ya está congelada"):
        freeze_template(catalogo, t, "observador")


def test_congelar_guarda_quien_y_cuando(catalogo):
    t = freeze_template(catalogo, _plantilla(catalogo, "E01"), "observador")
    assert t.estado == "congelado"
    assert t.revisado_por == "observador"
    assert t.fecha_revision is not None


def test_nueva_version_copia_el_contenido_en_borrador(catalogo):
    # E01 v3 ya viene en el catálogo; la nueva versión que sale de ella es la 4.
    origen = _congelar_e01(catalogo)
    nueva = new_version(catalogo, origen)
    assert nueva.version == 4
    assert nueva.estado == "borrador"
    assert nueva.revisado_por is None
    assert len(nueva.tareas) == len(origen.tareas)
    assert len(nueva.semillas) == len(origen.semillas)
    assert {t.clave for t in nueva.registros} == {t.clave for t in origen.registros}
    # También se copian los datos que cargan el escenario y evalúan las acciones.
    assert [t.accion for t in nueva.tareas] == [t.accion for t in origen.tareas]
    assert [s.datos for s in nueva.semillas] == [s.datos for s in origen.semillas]
    assert all(i.evidencia for i in nueva.informaciones)


def test_no_se_puede_abrir_dos_versiones_a_la_vez(catalogo):
    origen = _congelar_e01(catalogo)
    new_version(catalogo, origen)
    with pytest.raises(CatalogError, match="ya tiene una versión"):
        new_version(catalogo, origen)


def test_nueva_version_solo_desde_congelada(catalogo):
    with pytest.raises(CatalogError, match="solo se crea una versión nueva"):
        new_version(catalogo, _plantilla(catalogo, "E02"))


def test_no_se_repite_codigo_y_version(catalogo):
    with pytest.raises(IntegrityError):
        with catalogo.begin_nested():
            catalogo.add(StudyTemplate(codigo="E01", version=1, estado="borrador"))


def _editado(codigo_archivo: str) -> ExerciseSpec:
    doc = json.loads((CATALOG / codigo_archivo).read_text(encoding="utf-8"))
    doc["escenario"] = "Escenario corregido en la revisión."
    return ExerciseSpec.model_validate(doc)


def test_un_borrador_completo_se_actualiza_desde_el_archivo(catalogo):
    """Las claves (E05-S01, E05-I01…) se repiten entre lo anterior y lo nuevo: no deben chocar."""
    assert load_spec(catalogo, _editado("E05.json")) == "actualizada"
    catalogo.commit()
    t = _plantilla(catalogo, "E05")
    assert t.escenario == "Escenario corregido en la revisión."
    assert (len(t.tareas), len(t.registros), len(t.informaciones)) == (6, 4, 3)


def test_un_borrador_con_sesiones_no_se_actualiza(catalogo):
    t = _plantilla(catalogo, "E05")
    create_participant(catalogo, ParticipantIn(codigo="P01", perfil="operador"))
    create_session(catalogo, SessionIn(template_id=t.id, fase="pretest", participante_codigo="P01",
                                       modo_captura="manual", demo=True), "observador")
    with pytest.raises(CatalogError, match="tiene sesiones"):
        load_spec(catalogo, _editado("E05.json"))
