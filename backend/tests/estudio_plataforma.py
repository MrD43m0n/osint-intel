"""Apoyo para probar los ejercicios que se hacen en la plataforma, por la API real y con usuarios reales."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import create_access_token
from app.models.study_catalog import StudyTemplate
from app.models.user import User
from app.routes import bomberos, c2_enhanced, cnat, cop, militares, noticias, sismos, sitrep, sutran
from app.routes.study import register_study_routes
from app.schemas.study_catalog import ExerciseSpec
from app.services.study_catalog import load_spec

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"


def archivos_integrados() -> list[Path]:
    return [p for p in sorted(CATALOG.glob("E*.json"))
            if any(t.accion for t in ExerciseSpec.model_validate_json(p.read_text(encoding="utf-8")).tareas)]


def crear_app(enabled: bool = True) -> FastAPI:
    app = FastAPI()
    for r in (cop, c2_enhanced, sitrep, bomberos, sutran, sismos, cnat, noticias, militares):
        app.include_router(r.router)
    register_study_routes(app, enabled=enabled)
    return app


def cliente(app: FastAPI, db, username: str, rol: str) -> TestClient:
    u = db.query(User).filter_by(username=username).first()
    if u is None:
        u = User(username=username, email=f"{username}@prueba.test", hashed_password="x", role=rol, is_active=True)
        db.add(u)
        db.commit()
    return TestClient(app, headers={"Authorization": f"Bearer {create_access_token(u)}"})


def cargar(db, archivo: Path) -> StudyTemplate:
    spec = ExerciseSpec.model_validate_json(archivo.read_text(encoding="utf-8"))
    load_spec(db, spec)
    db.commit()
    return db.query(StudyTemplate).filter_by(codigo=spec.codigo, version=spec.version).one()


class Operador:
    """Resuelve las tareas con las mismas peticiones que hacen las pantallas de cada módulo."""

    def __init__(self, api: TestClient, sid: int, plantilla: StudyTemplate):
        self.api, self.sid, self.plantilla = api, sid, plantilla

    def ok(self, res):
        assert res.status_code < 300, f"{res.request.url}: {res.text}"
        return res.json()

    def tarea(self, orden: int) -> dict:
        return next(t for t in self.ok(self.api.get(f"/study/sessions/{self.sid}"))["tareas"] if t["orden"] == orden)

    def iniciar(self, orden: int):
        return self.ok(self.api.post(f"/study/sessions/{self.sid}/tasks/{self.tarea(orden)['id']}/start"))

    def terminar(self, orden: int, **cuerpo):
        return self.api.post(f"/study/sessions/{self.sid}/tasks/{self.tarea(orden)['id']}/finish", json=cuerpo)

    def incidente(self, clave: str) -> dict:
        return next(i for i in self.ok(self.api.get("/c2/incidents?page_size=200"))["incidents"]
                    if i["external_id"] == clave)

    def fuente(self, clave: str) -> dict:
        """Busca el evento en la página de su fuente y arma el envío al COP como la pantalla."""
        modulo = next(s.modulo for s in self.plantilla.semillas if s.clave == clave)
        if modulo == "bomberos":
            x = next(i for i in self.ok(self.api.get("/bomberos/incidents"))["incidents"] if i["id"] == clave)
            return {"title": x["detalle"], "incident_type": "bomberos", "lat": x["lat"], "lng": x["lng"]}
        if modulo == "sutran":
            d = self.ok(self.api.get("/sutran/alertas"))
            x = next(i for k in ("normal", "restringido", "interrumpido") for i in d[k] if i["id"] == clave)
            return {"title": x["evento"], "incident_type": "sutran", "lat": x["latitud"], "lng": x["longitud"]}
        if modulo == "sismos":
            x = next(i for i in self.ok(self.api.get("/sismos/reportes"))["reportes"] if i["codigo"] == clave)
            return {"title": x["referencia"], "incident_type": "sismo", "lat": x["latitud"], "lng": x["longitud"]}
        x = next(i for i in self.ok(self.api.get("/cnat/eventos"))["eventos"] if i["codigo"] == clave)
        return {"title": x["referencia"], "incident_type": "tsunami", "lat": x["latitud"], "lng": x["longitud"]}

    def hacer(self, accion: str, c: dict):
        """Ejecuta en los módulos la acción correcta descrita por la clave de respuesta."""
        if accion == "importar_fuente":
            datos = self.fuente(c["origen"]) | {"external_id": c["origen"], "severity": "alto"}
            return self.ok(self.api.post("/c2/incidents", json=datos))
        if accion == "crear_incidente":
            lugar = c.get("_ubicacion", {})
            return self.ok(self.api.post("/c2/incidents", json={
                "incident_type": c["tipo_incidente"], "title": "Creado por el operador", "severity": c["severidad"],
                "region": c["region"], "lat": lugar.get("lat"), "lng": lugar.get("lng")}))
        if accion == "generar_sitrep":
            return self.ok(self.api.post(f"/sitrep/generate?scope={c['alcance']}"))
        if accion == "completar_tarea":
            titulo = next(s.datos["title"] for s in self.plantilla.semillas if s.clave == c["tarea"])
            t = next(t for t in self.ok(self.api.get("/c2/tasks")) if t["title"] == titulo)
            return self.ok(self.api.post(f"/c2/tasks/{t['id']}/complete"))
        inc = self.incidente(c["incidente"])["id"]
        if accion == "cambiar_severidad":
            return self.ok(self.api.patch(f"/c2/incidents/{inc}", json={"severity": c["severidad"]}))
        if accion in ("confirmar", "descartar", "cerrar"):
            ruta = {"confirmar": "confirm", "descartar": "discard", "cerrar": "close"}[accion]
            return self.ok(self.api.post(f"/c2/incidents/{inc}/{ruta}"))
        if accion == "evaluar_riesgo":
            return self.ok(self.api.post(f"/c2/risk/evaluate/{inc}"))
        if accion == "asignar_recurso":
            indicativo = next(s.datos["call_sign"] for s in self.plantilla.semillas if s.clave == c["recurso"])
            u = next(u for u in self.ok(self.api.get("/c2/resources")) if u["call_sign"] == indicativo)
            assert u["status"] == "disponible", f"{indicativo} no se puede asignar desde la pantalla"
            return self.ok(self.api.post(f"/c2/resources/{u['id']}/assign?incident_id={inc}"))
        if accion == "crear_tarea":
            params = {"incident_id": inc, "title": "Tarea del operador", "priority": c["prioridad"]}
            if "responsable" in c:
                libres = [u["call_sign"] for u in self.ok(self.api.get("/c2/resources?status=disponible"))]
                assert c["responsable"] in libres, f"{c['responsable']} no aparece en el selector de Tareas"
                params["assigned_to"] = c["responsable"]
            return self.ok(self.api.post("/c2/tasks", params=params))
        raise AssertionError(f"acción sin solución de prueba: {accion}")

    def resolver(self, orden: int):
        t = next(t for t in self.plantilla.tareas if t.orden == orden)
        self.iniciar(orden)
        if t.accion == "consulta":
            return self.ok(self.terminar(orden, respuesta=str(t.clave_respuesta["correcta"])))
        self.hacer(t.accion, t.clave_respuesta)
        return self.ok(self.terminar(orden))
