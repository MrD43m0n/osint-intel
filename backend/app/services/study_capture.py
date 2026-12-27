"""Middleware del estudio: registra las acciones del participante y sirve el escenario de las fuentes.

Solo se instala con STUDY_MODULE_ENABLED=true y solo actúa mientras hay una sesión de postest en curso:

- Escrituras (crear incidente, asignar recurso, evaluar riesgo…): si las hace el participante de la sesión y
  terminan bien, se guarda la acción con la hora del servidor antes de responder. Varias de esas operaciones
  no guardan en la plataforma quién las hizo.
- Lecturas de las páginas de fuentes: responde con el escenario (ver study_scenario).

Un fallo aquí nunca interrumpe la operación del usuario: se anota y la sesión queda marcada para revisión.
"""
import json
import logging
import re
from urllib.parse import parse_qsl

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from app.core import database
from app.core.auth import get_current_user
from app.models.study_sessions import StudyParticipant, StudyPlatformEvent, StudySession, StudySessionTask
from app.services.study_scenario import respuesta_fuente, sesion_en_curso
from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)

_ID = r"(?P<id>[0-9a-fA-F-]{36})"
# (método, ruta, acción, campo de la respuesta con el ID del objeto creado)
_RUTAS = [(m, re.compile(f"^{p}$"), a, c) for m, p, a, c in [
    ("POST", r"/c2/incidents", "crear_incidente", "id"),
    ("PATCH", rf"/c2/incidents/{_ID}", "actualizar_incidente", None),
    ("POST", rf"/c2/incidents/{_ID}/confirm", "confirmar", None),
    ("POST", rf"/c2/incidents/{_ID}/discard", "descartar", None),
    ("POST", rf"/c2/incidents/{_ID}/close", "cerrar", None),
    ("DELETE", rf"/c2/incidents/{_ID}", "eliminar_incidente", None),
    ("POST", rf"/c2/risk/evaluate/{_ID}", "evaluar_riesgo", None),
    ("POST", r"/c2/correlation/merge", "consolidar", "incident_id"),
    ("POST", r"/c2/resources", "crear_recurso", "id"),
    ("POST", rf"/c2/resources/{_ID}/assign", "asignar_recurso", None),
    ("POST", r"/c2/tasks", "crear_tarea", "id"),
    ("PATCH", rf"/c2/tasks/{_ID}", "actualizar_tarea", None),
    ("POST", rf"/c2/tasks/{_ID}/complete", "completar_tarea", None),
    ("POST", r"/sitrep/generate", "generar_sitrep", "id"),
]]
_FUENTES = ("/bomberos", "/sutran", "/sismos", "/cnat", "/noticias", "/militares")


def reconocer(metodo: str, ruta: str) -> tuple[str, str | None, str | None] | None:
    """(acción, ID en la ruta, campo del ID en la respuesta) de una escritura que interesa al estudio."""
    for m, patron, accion, campo in _RUTAS:
        if m == metodo and (hallado := patron.match(ruta.rstrip("/"))):
            return accion, hallado.groupdict().get("id"), campo
    return None


def _json(cuerpo: bytes) -> dict:
    try:
        datos = json.loads(cuerpo or b"{}")
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def _precisar(accion: str, parametros: dict) -> str:
    if accion == "actualizar_incidente" and "severity" in parametros:
        return "cambiar_severidad"
    if accion == "actualizar_incidente" and parametros.get("status") == "confirmado":
        return "confirmar"
    if accion == "actualizar_tarea" and parametros.get("status") == "cancelada":
        return "cancelar_tarea"
    if accion == "actualizar_tarea" and parametros.get("status") == "completada":
        return "completar_tarea"
    return accion


def _usuario(db, encabezados: dict):
    esquema, _, token = encabezados.get(b"authorization", b"").decode("latin-1").partition(" ")
    if esquema.lower() != "bearer" or not token:
        return None
    try:
        return get_current_user(HTTPAuthorizationCredentials(scheme=esquema, credentials=token), None, db)
    except HTTPException:
        return None


def _leer_fuente(ruta: str, consulta: dict, encabezados: dict) -> dict | None:
    db = database.SessionLocal()
    try:
        s = sesion_en_curso(db)
        if s is None or _usuario(db, encabezados) is None:
            return None  # sin sesión, o sin permiso: responde la ruta normal
        return respuesta_fuente(s, ruta, consulta)
    finally:
        db.close()


def _guardar(hallado, metodo: str, ruta: str, consulta: dict, encabezados: dict, entrada: bytes, salida: bytes,
             codigo: int) -> None:
    accion, objeto_id, campo = hallado
    db = database.SessionLocal()
    session_id = None
    try:
        s = sesion_en_curso(db)
        if s is None:
            return
        session_id = s.id
        usuario = _usuario(db, encabezados)
        participante = db.query(StudyParticipant).filter_by(codigo=s.participante_codigo).one()
        if usuario is None or participante.usuario_id != usuario.id:
            return
        parametros = {**consulta, **_json(entrada)}
        if campo:
            objeto_id = str(_json(salida)[campo])
        tarea = db.query(StudySessionTask).filter_by(session_id=s.id, estado="en_curso").first()
        db.add(StudyPlatformEvent(
            session_id=s.id, session_task_id=tarea.id if tarea else None, usuario=usuario.username,
            accion=_precisar(accion, parametros), metodo=metodo, ruta=ruta[:300], parametros=parametros,
            objeto_id=objeto_id.lower() if objeto_id and campo is None else objeto_id,
            codigo_http=codigo, creado_en=utcnow()))
        db.commit()
    except Exception:
        logger.exception("Estudio: no se pudo registrar %s %s", metodo, ruta)
        db.rollback()
        if session_id is not None:
            db.query(StudySession).filter_by(id=session_id).update({"captura_fallida": True})
            db.commit()
    finally:
        db.close()


class StudyMiddleware:
    """ASGI puro. Se instala como la capa más interna: ve las respuestas antes de comprimirse."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        metodo, ruta = scope["method"], scope["path"]
        consulta = dict(parse_qsl(scope.get("query_string", b"").decode("latin-1")))
        encabezados = dict(scope["headers"])

        if metodo == "GET" and ruta.startswith(_FUENTES):
            try:
                datos = await run_in_threadpool(_leer_fuente, ruta, consulta, encabezados)
            except Exception:
                logger.exception("Estudio: no se pudo servir el escenario en %s", ruta)
                # Nunca se cae a la fuente real: mezclaría datos en vivo con el ejercicio.
                return await JSONResponse({"detail": "Escenario no disponible"}, status_code=503)(scope, receive, send)
            if datos is not None:
                return await JSONResponse(datos)(scope, receive, send)
            return await self.app(scope, receive, send)

        hallado = reconocer(metodo, ruta)
        if hallado is None:
            return await self.app(scope, receive, send)

        entrada, salida, mensajes = bytearray(), bytearray(), []

        async def recibir():
            m = await receive()
            if m["type"] == "http.request":
                entrada.extend(m.get("body", b""))
            return m

        async def retener(m):
            mensajes.append(m)
            if m["type"] == "http.response.body":
                salida.extend(m.get("body", b""))

        await self.app(scope, recibir, retener)
        codigo = next((m["status"] for m in mensajes if m["type"] == "http.response.start"), 500)
        if 200 <= codigo < 300:
            try:
                # Antes de responder: si el participante pulsa «Terminé» enseguida, la acción ya está guardada.
                await run_in_threadpool(_guardar, hallado, metodo, ruta, consulta, encabezados, bytes(entrada),
                                        bytes(salida), codigo)
            except Exception:
                logger.exception("Estudio: fallo al registrar una acción en %s", ruta)
        for m in mensajes:
            await send(m)
