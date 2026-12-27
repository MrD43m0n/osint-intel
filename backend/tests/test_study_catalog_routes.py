"""Rutas del catálogo del estudio con tres roles: lectura, congelado y nueva versión."""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.study_catalog import StudyTemplate
from app.routes.study import register_study_routes
from app.services.study_catalog import CATALOG_DIR, load_directory

pytestmark = pytest.mark.integration


@pytest.fixture
def app_con_datos(db_session):
    assert load_directory(db_session, CATALOG_DIR).errors == []
    app = FastAPI()
    register_study_routes(app, enabled=True)
    app.dependency_overrides[get_db] = lambda: db_session
    return app, db_session


def _cliente(app, rol: str) -> TestClient:
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=7, username=f"usuario_{rol}", role=rol, is_active=True
    )
    return TestClient(app)


def _id(db, codigo: str, version: int = 1) -> int:
    return db.query(StudyTemplate.id).filter_by(codigo=codigo, version=version).scalar()


def test_lectura_para_cualquier_rol(app_con_datos):
    app, _ = app_con_datos
    res = _cliente(app, "viewer").get("/study/templates")
    assert res.status_code == 200
    assert len(res.json()) == 23
    assert res.json()[0]["codigo"] == "E01"


def test_detalle_incluye_tareas_semillas_y_cotejos(app_con_datos):
    app, db = app_con_datos
    res = _cliente(app, "viewer").get(f"/study/templates/{_id(db, 'E01')}")
    assert res.status_code == 200
    body = res.json()
    assert len(body["tareas"]) == 6
    assert len(body["semillas"]) == 6
    assert len(body["registros_requeridos"]) == 4
    assert len(body["informaciones_requeridas"]) == 3


def test_participante_no_ve_claves_ni_criterios(app_con_datos):
    """Decisión 2: solo el observador ve las claves de respuesta y los criterios de integración."""
    app, db = app_con_datos
    tid = _id(db, "E01")

    como_participante = _cliente(app, "viewer").get(f"/study/templates/{tid}").json()
    assert all("clave_respuesta" not in t for t in como_participante["tareas"])
    assert all("criterio" not in r for r in como_participante["registros_requeridos"])

    como_observador = _cliente(app, "admin").get(f"/study/templates/{tid}").json()
    assert all("clave_respuesta" in t for t in como_observador["tareas"])
    assert all("criterio" in r for r in como_observador["registros_requeridos"])


def test_plantilla_inexistente_da_404(app_con_datos):
    app, _ = app_con_datos
    assert _cliente(app, "admin").get("/study/templates/999999").status_code == 404


@pytest.mark.parametrize("rol", ["viewer", "analyst"])
def test_congelar_solo_para_admin(app_con_datos, rol):
    app, db = app_con_datos
    res = _cliente(app, rol).post(f"/study/templates/{_id(db, 'E01')}/freeze")
    assert res.status_code == 403


def test_admin_congela_y_luego_crea_version(app_con_datos):
    app, db = app_con_datos
    cliente = _cliente(app, "admin")

    # Sin versiones abiertas: se congelan v1, v2 y v3 de E01; de v3 sale la versión 4.
    assert cliente.post(f"/study/templates/{_id(db, 'E01', 1)}/freeze").status_code == 200
    assert cliente.post(f"/study/templates/{_id(db, 'E01', 2)}/freeze").status_code == 200
    congelada = cliente.post(f"/study/templates/{_id(db, 'E01', 3)}/freeze")
    assert congelada.status_code == 200
    assert congelada.json()["estado"] == "congelado"
    assert congelada.json()["revisado_por"] == "usuario_admin"

    nueva = cliente.post(f"/study/templates/{_id(db, 'E01', 3)}/new-version")
    assert nueva.status_code == 201
    assert nueva.json()["version"] == 4
    assert nueva.json()["estado"] == "borrador"


def test_admin_no_congela_plantilla_incompleta(app_con_datos):
    app, db = app_con_datos
    db.query(StudyTemplate).filter_by(codigo="E03").update({"escenario": ""})
    res = _cliente(app, "admin").post(f"/study/templates/{_id(db, 'E03')}/freeze")
    assert res.status_code == 409
    assert "no se puede congelar" in res.json()["detail"]


def test_nueva_version_desde_borrador_da_409(app_con_datos):
    app, db = app_con_datos
    res = _cliente(app, "admin").post(f"/study/templates/{_id(db, 'E02')}/new-version")
    assert res.status_code == 409
