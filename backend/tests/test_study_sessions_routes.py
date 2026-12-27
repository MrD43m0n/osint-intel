"""Rutas de sesiones y participantes del estudio con tres roles."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.study_catalog import StudyTemplate
from app.routes.study import register_study_routes
from app.services.study_catalog import freeze_template, load_directory

pytestmark = pytest.mark.integration

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"


@pytest.fixture
def api(db_session):
    assert load_directory(db_session, CATALOG).errors == []
    freeze_template(db_session, db_session.query(StudyTemplate).filter_by(codigo="E01", version=1).one(), "obs")
    app = FastAPI()
    register_study_routes(app, enabled=True)
    app.dependency_overrides[get_db] = lambda: db_session
    return app


def _cliente(app, rol: str) -> TestClient:
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=9, username=f"usuario_{rol}", role=rol, is_active=True
    )
    return TestClient(app)


def _alta_participantes(app):
    admin = _cliente(app, "admin")
    assert admin.post("/study/participants", json={"codigo": "P01", "perfil": "operador"}).status_code == 201
    assert admin.post("/study/participants", json={"codigo": "P09", "perfil": "oficial"}).status_code == 201


def _template_id(db) -> int:
    return db.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()


def _abrir(app, db, fase="pretest", participante="P01"):
    modo = "manual" if fase == "pretest" else "sistema"
    res = _cliente(app, "admin").post("/study/sessions", json={
        "template_id": _template_id(db), "fase": fase, "participante_codigo": participante,
        "modo_captura": modo,
    })
    assert res.status_code == 201, res.text
    return res.json()


def test_solo_el_observador_da_de_alta_participantes(api):
    assert _cliente(api, "analyst").post("/study/participants", json={"codigo": "P03", "perfil": "operador"}).status_code == 403
    assert _cliente(api, "viewer").post("/study/participants", json={"codigo": "P03", "perfil": "operador"}).status_code == 403


def test_el_padron_es_legible_para_todos(api):
    _alta_participantes(api)
    codigos = [p["codigo"] for p in _cliente(api, "viewer").get("/study/participants").json()]
    assert codigos == ["P01", "P09"]


def test_abrir_sesion_solo_para_el_observador(api, db_session):
    _alta_participantes(api)
    body = {"template_id": _template_id(db_session), "fase": "pretest",
            "participante_codigo": "P01", "modo_captura": "manual"}
    assert _cliente(api, "analyst").post("/study/sessions", json=body).status_code == 403


def test_sesion_detalle_oculta_claves_al_participante(api, db_session):
    _alta_participantes(api)
    sesion = _abrir(api, db_session)

    como_participante = _cliente(api, "viewer").get(f"/study/sessions/{sesion['id']}").json()
    assert len(como_participante["tareas"]) == 6
    assert all("detalle_evaluacion" not in t for t in como_participante["tareas"])
    assert all("criterio" not in r for r in como_participante["registros"])

    como_observador = _cliente(api, "admin").get(f"/study/sessions/{sesion['id']}").json()
    assert all("criterio" in r for r in como_observador["registros"])


def test_iniciar_postest_lo_puede_hacer_el_analista(api, db_session):
    _alta_participantes(api)
    post = _abrir(api, db_session, fase="postest")
    res = _cliente(api, "analyst").post(f"/study/sessions/{post['id']}/start")
    assert res.status_code == 200
    assert res.json()["estado"] == "en_curso"


def test_el_pretest_no_se_inicia_con_cronometro(api, db_session):
    _alta_participantes(api)
    pre = _abrir(api, db_session)
    res = _cliente(api, "analyst").post(f"/study/sessions/{pre['id']}/start")
    assert res.status_code == 409


def test_carga_manual_solo_para_el_observador(api, db_session):
    _alta_participantes(api)
    pre = _abrir(api, db_session)
    res = _cliente(api, "analyst").post(f"/study/sessions/{pre['id']}/manual", json={
        "tareas": [], "registros": [], "informaciones": [],
    })
    assert res.status_code == 403


def test_anular_exige_motivo_y_solo_observador(api, db_session):
    _alta_participantes(api)
    pre = _abrir(api, db_session)
    assert _cliente(api, "analyst").post(f"/study/sessions/{pre['id']}/void", json={"motivo": "motivo largo"}).status_code == 403
    assert _cliente(api, "admin").post(f"/study/sessions/{pre['id']}/void", json={"motivo": "no"}).status_code == 422
    res = _cliente(api, "admin").post(f"/study/sessions/{pre['id']}/void", json={"motivo": "Captura duplicada del observador"})
    assert res.status_code == 200
    assert res.json()["estado"] == "anulada"


def test_sesion_inexistente_da_404(api):
    assert _cliente(api, "admin").get("/study/sessions/999999").status_code == 404


def test_listado_filtra_por_fase(api, db_session):
    _alta_participantes(api)
    _abrir(api, db_session, fase="pretest")
    assert len(_cliente(api, "viewer").get("/study/sessions?fase=pretest").json()) == 1
    assert _cliente(api, "viewer").get("/study/sessions?fase=postest").json() == []
