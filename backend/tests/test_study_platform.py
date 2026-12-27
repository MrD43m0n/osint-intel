"""Ejercicios hechos en los módulos de la plataforma: escenario, captura de acciones y evaluación."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core import database
from app.core.database import get_db
from app.models.cop import CriticalAsset, Incident, OperationalTask, OwnUnit
from app.models.sitrep import SituationReport
from app.models.study_sessions import StudyPlatformEvent, StudySession
from app.services import study_capture
from app.services.websocket_manager import ws_manager
from app.utils.time_utils import utcnow
from tests.estudio_plataforma import CATALOG, Operador, archivos_integrados, cargar, cliente, crear_app

pytestmark = pytest.mark.integration
E01 = CATALOG / "E01_v3.json"


@pytest.fixture
def entorno(db_session, monkeypatch):
    """App con los módulos reales. Todas las sesiones comparten la conexión y se deshacen al final."""
    fabrica = sessionmaker(bind=db_session.connection(), join_transaction_mode="create_savepoint")
    monkeypatch.setattr(database, "SessionLocal", fabrica)
    monkeypatch.setattr(ws_manager, "broadcast_sync", lambda *_: None)

    def _db():
        db = fabrica()
        try:
            yield db
        finally:
            db.close()

    app = crear_app()
    app.dependency_overrides[get_db] = _db
    return app, fabrica()


def _abrir(entorno, archivo=E01, codigo="P02", usuario="operador_p02", iniciar=True):
    app, db = entorno
    admin = cliente(app, db, "observador", "admin")
    oper = cliente(app, db, usuario, "analyst")
    plantilla = cargar(db, archivo)
    assert admin.post("/study/participants", json={"codigo": codigo, "perfil": "operador",
                                                   "usuario": usuario}).status_code == 201
    res = admin.post("/study/sessions", json={"template_id": plantilla.id, "fase": "postest", "demo": True,
                                              "participante_codigo": codigo, "modo_captura": "sistema"})
    assert res.status_code == 201, res.text
    sid = res.json()["id"]
    if iniciar:
        res = oper.post(f"/study/sessions/{sid}/start")
        assert res.status_code == 200, res.text
    return admin, Operador(oper, sid, plantilla)


# ── los ejercicios, resueltos de principio a fin ──

@pytest.mark.parametrize("archivo", archivos_integrados(), ids=lambda p: p.stem)
def test_cada_ejercicio_se_puede_resolver_en_la_plataforma(entorno, archivo):
    admin, op = _abrir(entorno, archivo)
    for orden in range(1, 7):
        op.resolver(orden)
    res = admin.post(f"/study/sessions/{op.sid}/close")
    assert res.status_code == 200, res.text
    s = res.json()
    assert [t["orden"] for t in s["tareas"] if not t["correcta_final"]] == []
    assert [r["clave"] for r in s["registros"] if not r["integrado_final"]] == []
    assert [i["clave"] for i in s["infos"] if not i["a_tiempo"]] == []
    assert all(i["confirmado_por"] == "sistema" for i in s["infos"])
    assert s["captura_fallida"] is False


@pytest.mark.parametrize("archivo", archivos_integrados(), ids=lambda p: p.stem)
def test_una_respuesta_equivocada_no_se_acepta(entorno, archivo):
    admin, op = _abrir(entorno, archivo)
    for t in op.plantilla.tareas:
        if t.accion != "consulta":
            continue
        op.iniciar(t.orden)
        otra = next((o for o in t.clave_respuesta.get("opciones", []) if o != t.clave_respuesta["correcta"]), "999")
        op.ok(op.terminar(t.orden, respuesta=otra))
        vista = admin.get(f"/study/sessions/{op.sid}").json()["tareas"]
        assert next(x for x in vista if x["orden"] == t.orden)["correcta_final"] is False


# ── tiempos ──

def test_el_fin_es_la_hora_de_la_accion_y_no_la_del_clic(entorno):
    _, db = entorno
    admin, op = _abrir(entorno)
    op.iniciar(1)
    op.hacer("importar_fuente", {"origen": "E01-S01"})
    # El operador tarda en volver al panel: la acción quedó guardada 40 s después de iniciar.
    s = db.query(StudySession).filter_by(id=op.sid).one()
    tarea = next(t for t in s.tareas if t.tarea_plantilla.orden == 1)
    tarea.inicio = utcnow() - timedelta(seconds=100)
    evento = db.query(StudyPlatformEvent).filter_by(session_id=op.sid).one()
    evento.creado_en = tarea.inicio + timedelta(seconds=40)
    db.commit()
    op.ok(op.terminar(1))
    vista = admin.get(f"/study/sessions/{op.sid}").json()["tareas"][0]
    assert vista["duracion_seg"] == 40 and vista["correcta_final"] is True


def test_terminar_sin_haber_hecho_nada_avisa_y_no_cierra(entorno):
    _, op = _abrir(entorno)
    op.iniciar(1)
    res = op.terminar(1)
    assert res.status_code == 409 and "ninguna acción" in res.json()["detail"]
    assert op.tarea(1)["estado"] == "en_curso"
    assert op.terminar(1, incompleta=True, motivo="no lo encontré").status_code == 200


def test_el_operador_puede_corregirse_antes_de_terminar(entorno):
    admin, op = _abrir(entorno)
    inc = op.incidente("E01-S06")["id"]
    op.iniciar(3)
    op.ok(op.api.patch(f"/c2/incidents/{inc}", json={"severity": "bajo"}))
    op.ok(op.api.patch(f"/c2/incidents/{inc}", json={"severity": "critico"}))
    op.ok(op.terminar(3))
    assert admin.get(f"/study/sessions/{op.sid}").json()["tareas"][2]["correcta_final"] is True


def test_si_deja_mal_el_ultimo_valor_es_incorrecta(entorno):
    admin, op = _abrir(entorno)
    inc = op.incidente("E01-S06")["id"]
    op.iniciar(3)
    op.ok(op.api.patch(f"/c2/incidents/{inc}", json={"severity": "critico"}))
    op.ok(op.api.patch(f"/c2/incidents/{inc}", json={"severity": "bajo"}))
    op.ok(op.terminar(3))
    assert admin.get(f"/study/sessions/{op.sid}").json()["tareas"][2]["correcta_final"] is False


@pytest.mark.parametrize("cambio", [{"incident_type": "incendio"}, {"severity": "bajo"}, {"region": "Cusco"},
                                    {"lat": -13.5, "lng": -71.9}, {"lat": None, "lng": None}])
def test_incidente_nuevo_con_un_dato_mal_es_incorrecto(entorno, cambio):
    admin, op = _abrir(entorno)
    op.iniciar(2)
    datos = {"incident_type": "corte_energia", "title": "Puesto de salud", "severity": "alto", "region": "lima",
             "lat": -11.976, "lng": -76.77} | cambio
    op.ok(op.api.post("/c2/incidents", json=datos))
    op.ok(op.terminar(2))
    assert admin.get(f"/study/sessions/{op.sid}").json()["tareas"][1]["correcta_final"] is False


def test_importar_dos_veces_deja_el_registro_sin_integrar(entorno):
    admin, op = _abrir(entorno)
    op.iniciar(1)
    op.hacer("importar_fuente", {"origen": "E01-S01"})
    op.hacer("importar_fuente", {"origen": "E01-S01"})
    op.ok(op.terminar(1))
    for orden in range(2, 7):
        op.resolver(orden)
    s = admin.post(f"/study/sessions/{op.sid}/close").json()
    r = next(r for r in s["registros"] if r["clave"] == "E01-R01")
    assert r["integrado_final"] is False and "duplicado" in r["detalle_integracion"]["nota"]


def test_informacion_fuera_de_plazo_y_correccion_del_observador(entorno):
    _, db = entorno
    admin, op = _abrir(entorno)
    s = db.query(StudySession).filter_by(id=op.sid).one()
    s.inicio = utcnow() - timedelta(minutes=12)   # el primer plazo es de 10 minutos
    db.commit()
    for orden in range(1, 7):
        op.resolver(orden)
    infos = admin.post(f"/study/sessions/{op.sid}/close").json()["infos"]
    assert [i["a_tiempo"] for i in infos] == [False, True, True]
    assert 12 <= infos[0]["minuto_disponible"] < 13
    ruta = f"/study/sessions/{op.sid}/infos/{infos[0]['id']}/override"
    assert op.api.patch(ruta, json={"a_tiempo": True, "motivo": "yo sí llegué"}).status_code == 403
    assert admin.patch(ruta, json={"a_tiempo": True, "motivo": "reloj mal ajustado"}).json()["infos"][0]["a_tiempo"]


# ── quién actúa ──

def test_las_acciones_de_otro_usuario_no_cuentan(entorno):
    app, db = entorno
    _, op = _abrir(entorno)
    otro = cliente(app, db, "otro_analista", "analyst")
    op.iniciar(1)
    Operador(otro, op.sid, op.plantilla).hacer("importar_fuente", {"origen": "E01-S01"})
    assert op.terminar(1).status_code == 409
    assert db.query(StudyPlatformEvent).filter_by(session_id=op.sid).count() == 0
    assert otro.post(f"/study/sessions/{op.sid}/tasks/{op.tarea(1)['id']}/finish", json={}).status_code == 403


def test_el_participante_no_ve_respuestas_ni_resultados(entorno):
    _, op = _abrir(entorno)
    op.resolver(5)
    texto = op.api.get("/study/my-session").text
    s = op.api.get("/study/my-session").json()
    assert s["id"] == op.sid and s["semillas"] == [] and s["registros"] == [] and s["infos"] == []
    assert all(t["correcta_final"] is None for t in s["tareas"])
    assert "clave_respuesta" not in texto and '"correcta"' not in texto and "criterio" not in texto
    assert s["tareas"][5]["opciones"] and s["tareas"][0]["guia"]


def test_sin_usuario_vinculado_no_se_abre_y_solo_se_vincula_un_analista(entorno):
    app, db = entorno
    admin = cliente(app, db, "observador", "admin")
    cliente(app, db, "operador_p03", "analyst")
    t = cargar(db, E01)
    admin.post("/study/participants", json={"codigo": "P03", "perfil": "operador"})
    datos = {"template_id": t.id, "fase": "postest", "demo": True, "participante_codigo": "P03",
             "modo_captura": "sistema"}
    assert admin.post("/study/sessions", json=datos).status_code == 422
    assert admin.put("/study/participants/P03/usuario", json={"usuario": "observador"}).status_code == 422
    assert admin.put("/study/participants/P03/usuario", json={"usuario": "nadie"}).status_code == 404
    assert admin.put("/study/participants/P03/usuario", json={"usuario": "operador_p03"}).json()["usuario"] == "operador_p03"
    assert admin.post("/study/sessions", json=datos).status_code == 201


# ── escenario ──

def test_solo_un_postest_en_curso(entorno):
    admin, op = _abrir(entorno)
    _, otro = _abrir(entorno, codigo="P04", usuario="operador_p04", iniciar=False)
    res = otro.api.post(f"/study/sessions/{otro.sid}/start")
    assert res.status_code == 409 and "ya hay un postest en curso" in res.json()["detail"]


def test_no_se_inicia_ni_se_borra_nada_si_hay_datos_ajenos(entorno):
    _, db = entorno
    _, op = _abrir(entorno, iniciar=False)
    db.add(Incident(title="Ajeno", incident_type="sismo"))
    db.commit()
    res = op.api.post(f"/study/sessions/{op.sid}/start")
    assert res.status_code == 409 and "1 incidentes" in res.json()["detail"]
    db.expire_all()
    assert [i.title for i in db.query(Incident)] == ["Ajeno"]
    assert db.query(OwnUnit).count() == 0


def test_al_cerrar_se_retira_lo_de_la_sesion_y_queda_la_evidencia(entorno):
    _, db = entorno
    admin, op = _abrir(entorno)
    ajeno = CriticalAsset(name="Hospital ajeno", asset_type="hospital", lat=-12, lng=-77)
    incidente_ajeno = Incident(title="Llegó después", incident_type="sismo", source_system="manual")
    db.add_all([ajeno, incidente_ajeno])
    db.commit()
    for orden in range(1, 7):
        op.resolver(orden)
    assert admin.post(f"/study/sessions/{op.sid}/close").status_code == 200
    db.expire_all()
    assert [i.title for i in db.query(Incident)] == ["Llegó después"]
    assert db.query(OwnUnit).count() == db.query(OperationalTask).count() == db.query(SituationReport).count() == 0
    assert db.query(CriticalAsset).count() == 1
    evidencia = db.query(StudySession).filter_by(id=op.sid).one().evidencia
    assert len(evidencia["acciones"]) == 4
    assert any(o["datos"].get("title") == "Creado por el operador" for o in evidencia["objetos"])


def test_anular_tambien_retira_el_escenario(entorno):
    _, db = entorno
    admin, op = _abrir(entorno)
    assert db.query(Incident).count() > 0
    assert admin.post(f"/study/sessions/{op.sid}/void", json={"motivo": "se cortó la luz"}).status_code == 200
    db.expire_all()
    assert db.query(Incident).count() == 0 and db.query(OwnUnit).count() == 0


def test_las_fuentes_muestran_el_escenario_solo_durante_la_sesion(entorno, monkeypatch):
    app, _ = entorno
    from app.services import sutran_service
    monkeypatch.setattr(sutran_service, "fetch_alertas", lambda: {
        "normal": [], "restringido": [], "interrumpido": [{"id": "real"}], "total_alertas": 1})
    admin, op = _abrir(entorno, iniciar=False)
    assert [a["id"] for a in op.api.get("/sutran/alertas").json()["interrumpido"]] == ["real"]
    op.ok(op.api.post(f"/study/sessions/{op.sid}/start"))
    assert [a["id"] for a in op.api.get("/sutran/alertas").json()["interrumpido"]] == ["E01-S01", "E01-S03"]
    assert op.api.get("/sutran/alertas").json()["numeros"] == {
        "num_alertas_normal": 0, "num_alertas_restringido": 1, "num_alertas_interrumpido": 2}
    noticias = op.api.get("/noticias/").json()["noticias"]
    assert len(noticias) == 2
    assert any("-11.9760, -76.7700" in n["titulo"] for n in noticias)   # la página solo muestra el título
    assert len(op.api.get("/noticias/?busqueda=feria").json()["noticias"]) == 1
    assert TestClient(app).get("/sutran/alertas").status_code == 401   # sin sesión de usuario no se expone
    admin.post(f"/study/sessions/{op.sid}/void", json={"motivo": "fin de la prueba"})
    assert [a["id"] for a in op.api.get("/sutran/alertas").json()["interrumpido"]] == ["real"]


# ── robustez ──

def test_si_falla_la_captura_la_accion_sigue_y_la_sesion_queda_marcada(entorno, monkeypatch):
    admin, op = _abrir(entorno)
    op.iniciar(1)

    def romper(*_):
        raise RuntimeError("fallo simulado")
    monkeypatch.setattr(study_capture, "_precisar", romper)
    assert op.hacer("importar_fuente", {"origen": "E01-S01"})["id"]
    assert admin.get(f"/study/sessions/{op.sid}").json()["captura_fallida"] is True


def test_con_el_modulo_apagado_no_se_instala_nada():
    assert crear_app(enabled=False).user_middleware == []
    assert len(crear_app(enabled=True).user_middleware) == 1


def test_los_kpis_del_cop_reflejan_el_escenario_desde_el_inicio(entorno):
    admin, op = _abrir(entorno, iniciar=False)
    assert op.api.get("/c2/kpis").json()["active_incidents"] == 0   # queda en caché 30 s
    op.ok(op.api.post(f"/study/sessions/{op.sid}/start"))
    assert op.api.get("/c2/kpis").json()["active_incidents"] == 3
    admin.post(f"/study/sessions/{op.sid}/void", json={"motivo": "fin de la prueba"})
    assert op.api.get("/c2/kpis").json()["active_incidents"] == 0
