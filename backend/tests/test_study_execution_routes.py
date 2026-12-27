"""Rutas del modo ejercicio del postest con tres roles."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.audit_log import AuditLog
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


def _postest_en_curso(app, db) -> dict:
    admin = _cliente(app, "admin")
    admin.post("/study/participants", json={"codigo": "P02", "perfil": "operador"})
    tid = db.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()
    res = admin.post("/study/sessions", json={
        "template_id": tid, "fase": "postest", "participante_codigo": "P02", "modo_captura": "sistema",
    })
    assert res.status_code == 201, res.text
    sid = res.json()["id"]
    res = _cliente(app, "analyst").post(f"/study/sessions/{sid}/start")
    assert res.status_code == 200, res.text
    return res.json()


def test_el_analista_inicia_y_finaliza_una_tarea(api, db_session):
    s = _postest_en_curso(api, db_session)
    tarea = s["tareas"][0]
    analista = _cliente(api, "analyst")

    res = analista.post(f"/study/sessions/{s['id']}/tasks/{tarea['id']}/start")
    assert res.status_code == 200, res.text
    assert res.json()["contadores"]["en_curso"] is True

    res = analista.post(f"/study/sessions/{s['id']}/tasks/{tarea['id']}/finish",
                        json={"artefactos": ["inc-7"]})
    assert res.status_code == 200, res.text
    t = res.json()["tareas"][0]
    assert t["estado"] == "completada" and t["duracion_seg"] is not None


def test_el_participante_de_lectura_no_inicia_tareas(api, db_session):
    s = _postest_en_curso(api, db_session)
    res = _cliente(api, "viewer").post(f"/study/sessions/{s['id']}/tasks/{s['tareas'][0]['id']}/start")
    assert res.status_code == 403


def test_incompleta_sin_motivo_se_rechaza(api, db_session):
    s = _postest_en_curso(api, db_session)
    analista = _cliente(api, "analyst")
    analista.post(f"/study/sessions/{s['id']}/tasks/{s['tareas'][0]['id']}/start")
    res = analista.post(f"/study/sessions/{s['id']}/tasks/{s['tareas'][0]['id']}/finish",
                        json={"incompleta": True})
    assert res.status_code == 422


def test_una_sola_tarea_en_curso_responde_409(api, db_session):
    s = _postest_en_curso(api, db_session)
    analista = _cliente(api, "analyst")
    analista.post(f"/study/sessions/{s['id']}/tasks/{s['tareas'][0]['id']}/start")
    res = analista.post(f"/study/sessions/{s['id']}/tasks/{s['tareas'][1]['id']}/start")
    assert res.status_code == 409


def test_el_oficial_marca_la_informacion(api, db_session):
    s = _postest_en_curso(api, db_session)
    info = s["infos"][0]
    res = _cliente(api, "analyst").post(f"/study/sessions/{s['id']}/infos/{info['id']}/available")
    assert res.status_code == 200, res.text
    marcada = next(i for i in res.json()["infos"] if i["id"] == info["id"])
    assert marcada["a_tiempo"] is True
    assert marcada["confirmado_por"] == "usuario_analyst"


def test_informacion_no_disponible(api, db_session):
    s = _postest_en_curso(api, db_session)
    info = s["infos"][1]
    res = _cliente(api, "analyst").post(f"/study/sessions/{s['id']}/infos/{info['id']}/no-disponible")
    assert res.status_code == 200
    marcada = next(i for i in res.json()["infos"] if i["id"] == info["id"])
    assert marcada["a_tiempo"] is False and marcada["minuto_disponible"] is None


def test_resumen_del_participante(api, db_session):
    _postest_en_curso(api, db_session)
    res = _cliente(api, "viewer").get("/study/participants/P02/resumen?fase=postest")
    assert res.status_code == 200
    assert res.json()["ejercicios_total"] == 20
    assert _cliente(api, "viewer").get("/study/participants/P99/resumen").status_code == 404


def test_la_hora_del_servidor_viene_en_el_detalle(api, db_session):
    s = _postest_en_curso(api, db_session)
    assert s["ahora"] is not None
    assert set(s["contadores"]) >= {"total_tareas", "tarea_actual", "en_curso", "completadas"}


def test_el_observador_corrige_una_tarea_y_queda_en_bitacora(api, db_session):
    s = _postest_en_curso(api, db_session)
    tarea = s["tareas"][0]
    _cliente(api, "analyst").post(f"/study/sessions/{s['id']}/tasks/{tarea['id']}/start")
    _cliente(api, "analyst").post(f"/study/sessions/{s['id']}/tasks/{tarea['id']}/finish", json={"artefactos": []})

    res = _cliente(api, "admin").patch(f"/study/sessions/{s['id']}/tasks/{tarea['id']}/override",
                                       json={"correcta_final": True, "motivo": "Objeto creado con otro nombre"})
    assert res.status_code == 200, res.text
    assert res.json()["tareas"][0]["correcta_final"] is True
    bitacora = db_session.query(AuditLog).filter(AuditLog.action == "study.evaluacion.override").all()
    assert len(bitacora) == 1 and "Objeto creado con otro nombre" in bitacora[0].detail


def test_la_correccion_solo_la_hace_el_observador(api, db_session):
    s = _postest_en_curso(api, db_session)
    tarea = s["tareas"][0]
    cuerpo = {"correcta_final": True, "motivo": "Motivo suficientemente largo"}
    assert _cliente(api, "analyst").patch(f"/study/sessions/{s['id']}/tasks/{tarea['id']}/override", json=cuerpo).status_code == 403


def test_la_correccion_exige_motivo(api, db_session):
    s = _postest_en_curso(api, db_session)
    res = _cliente(api, "admin").patch(f"/study/sessions/{s['id']}/tasks/{s['tareas'][0]['id']}/override",
                                       json={"correcta_final": True, "motivo": "no"})
    assert res.status_code == 422
