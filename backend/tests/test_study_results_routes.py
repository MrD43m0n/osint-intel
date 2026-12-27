"""Rutas de resultados del estudio: lectura, exportación CSV y recálculo al corregir."""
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


@pytest.mark.parametrize("ruta", [
    "/study/results/exercises", "/study/results/summary", "/study/results/progress",
])
@pytest.mark.parametrize("rol", ["viewer", "analyst", "admin"])
def test_lectura_de_resultados_para_cualquier_rol(api, ruta, rol):
    res = _cliente(api, rol).get(ruta)
    assert res.status_code == 200, res.text


def test_resumen_vacio_no_inventa_valores(api):
    datos = _cliente(api, "analyst").get("/study/results/summary").json()
    assert datos["registro_min"] == {"pretest": None, "postest": None, "variacion_pct": None}
    assert datos["pares_completos"] == 0


@pytest.mark.parametrize("formato", ["ancho", "largo", "tareas"])
def test_exportacion_csv_con_cabecera_de_descarga(api, formato):
    res = _cliente(api, "analyst").get(f"/study/export/{formato}.csv")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert f'filename="estudio_{formato}.csv"' in res.headers["content-disposition"]
    assert res.content.decode("utf-8-sig").splitlines()[0]


def test_exportacion_con_formato_desconocido_se_rechaza(api):
    assert _cliente(api, "analyst").get("/study/export/otro.csv").status_code == 422


def test_sesion_inexistente_en_resultados_da_404(api):
    assert _cliente(api, "analyst").get("/study/results/sessions/999999").status_code == 404


def test_corregir_una_tarea_por_la_api_deja_bitacora_de_calculo(api, db_session):
    res = _cliente(api, "admin").post("/study/participants", json={"codigo": "P02", "perfil": "operador"})
    assert res.status_code == 201, res.text
    tid = db_session.query(StudyTemplate.id).filter_by(codigo="E01", version=1).scalar()
    res = _cliente(api, "admin").post("/study/sessions", json={
        "template_id": tid, "fase": "postest", "participante_codigo": "P02", "modo_captura": "sistema",
    })
    assert res.status_code == 201, res.text
    sid = res.json()["id"]
    res = _cliente(api, "analyst").post(f"/study/sessions/{sid}/start")
    assert res.status_code == 200, res.text
    s = res.json()
    tarea = s["tareas"][0]
    res = _cliente(api, "analyst").post(f"/study/sessions/{sid}/tasks/{tarea['id']}/start")
    assert res.status_code == 200, res.text
    res = _cliente(api, "analyst").post(f"/study/sessions/{sid}/tasks/{tarea['id']}/finish", json={"artefactos": []})
    assert res.status_code == 200, res.text

    res = _cliente(api, "admin").patch(f"/study/sessions/{sid}/tasks/{tarea['id']}/override",
                      json={"correcta_final": True, "motivo": "Objeto existía con otro nombre"})
    assert res.status_code == 200, res.text
    entradas = db_session.query(AuditLog).filter(AuditLog.action == "study.calculo").all()
    assert len(entradas) == 1
