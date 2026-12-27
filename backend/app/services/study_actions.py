"""Evaluación de las tareas que se hacen en los módulos de la plataforma.

`cumplimientos` responde una sola pregunta: qué objetos cumplen una acción esperada y a qué hora quedó
guardado ese resultado. De ahí salen los tres datos del estudio:

- F-01: la tarea es correcta si hay al menos un cumplimiento entre las acciones de su ventana, y su fin
  es la hora de ese cumplimiento.
- F-02: el registro queda integrado si exactamente un objeto de la sesión cumple. Cero o un duplicado, no.
- F-03: la información estuvo disponible desde la hora del primer cumplimiento.

Las acciones salen de `study_platform_events`, que solo guarda las del participante de la sesión.
"""
import math
import re
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.cop import Incident, OperationalTask
from app.models.study_sessions import StudyPlatformEvent, StudySession
from app.services.study_evaluation import normalizar

RADIO_KM_DEFECTO = 5.0


def acciones_de(db: Session, s: StudySession, tarea_id: int | None = None) -> list[StudyPlatformEvent]:
    q = db.query(StudyPlatformEvent).filter(StudyPlatformEvent.session_id == s.id)
    if tarea_id is not None:
        q = q.filter(StudyPlatformEvent.session_task_id == tarea_id)
    return q.order_by(StudyPlatformEvent.creado_en, StudyPlatformEvent.id).all()


def _distancia_km(lat1, lng1, lat2, lng2) -> float:
    dlat, dlng = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(a))


def _objeto(db: Session, modelo, objeto_id: str | None):
    try:
        return db.get(modelo, uuid.UUID(str(objeto_id)))
    except ValueError:
        return None


def _es_importacion(e: StudyPlatformEvent) -> bool:
    return bool(e.parametros.get("external_id"))


def _ids(s: StudySession, eventos_sesion: list, clave: str) -> set[str]:
    """IDs reales de una semilla: el objeto cargado o, si es de una fuente, los incidentes importados de ella."""
    ref = (s.escenario_ids or {}).get(clave)
    if ref:
        return {ref["id"]}
    return {e.objeto_id for e in eventos_sesion
            if e.accion == "crear_incidente" and e.parametros.get("external_id") == clave and e.objeto_id}


def _incidente_creado_cumple(inc: Incident | None, clave: dict) -> bool:
    if inc is None:
        return False
    for campo, columna in (("tipo_incidente", "incident_type"), ("severidad", "severity"), ("region", "region")):
        if normalizar(getattr(inc, columna)) != normalizar(clave[campo]):
            return False
    lugar = clave.get("_ubicacion")
    if lugar:
        if inc.lat is None or inc.lng is None:
            return False
        if _distancia_km(inc.lat, inc.lng, lugar["lat"], lugar["lng"]) > lugar.get("km", RADIO_KM_DEFECTO):
            return False
    return True


def _ultimas(eventos: list, *acciones: str) -> dict[str, StudyPlatformEvent]:
    """Última acción de cada objeto: si el operador se corrige, vale lo último que dejó."""
    return {e.objeto_id: e for e in eventos if e.accion in acciones and e.objeto_id}


def cumplimientos(db: Session, s: StudySession, accion: str, clave: dict, eventos: list,
                  eventos_sesion: list) -> dict[str, datetime]:
    """{id del objeto: hora en que quedó cumplido} para la acción esperada, dentro de `eventos`."""
    if accion == "crear_incidente":
        salida = {}
        for e in eventos:
            if e.accion != "crear_incidente" or _es_importacion(e):
                continue
            if _incidente_creado_cumple(_objeto(db, Incident, e.objeto_id), clave):
                # Si después corrigió la severidad, el registro quedó bien en ese momento.
                cambios = [x.creado_en for x in eventos
                           if x.accion == "cambiar_severidad" and x.objeto_id == e.objeto_id]
                salida[e.objeto_id] = max([e.creado_en, *cambios])
        return salida
    if accion == "importar_fuente":
        return {e.objeto_id: e.creado_en for e in eventos
                if e.accion == "crear_incidente" and e.parametros.get("external_id") == clave["origen"]
                and _objeto(db, Incident, e.objeto_id) is not None}
    if accion == "crear_tarea":
        incidentes = _ids(s, eventos_sesion, clave["incidente"])
        salida = {}
        for e in eventos:
            t = _objeto(db, OperationalTask, e.objeto_id) if e.accion == "crear_tarea" else None
            if (t is not None and t.status != "cancelada" and t.incident_id in incidentes
                    and normalizar(t.priority) == normalizar(clave["prioridad"])
                    and ("responsable" not in clave or normalizar(t.assigned_to) == normalizar(clave["responsable"]))):
                salida[e.objeto_id] = e.creado_en
        return salida
    if accion == "generar_sitrep":
        return {e.objeto_id: e.creado_en for e in eventos
                if e.accion == "generar_sitrep" and e.parametros.get("scope") == clave["alcance"]}
    if accion == "asignar_recurso":
        recurso = _ids(s, eventos_sesion, clave["recurso"])
        incidentes = _ids(s, eventos_sesion, clave["incidente"])
        return {i: e.creado_en for i, e in _ultimas(eventos, "asignar_recurso").items()
                if i in recurso and e.parametros.get("incident_id") in incidentes}
    if accion == "completar_tarea":
        tarea = _ids(s, eventos_sesion, clave["tarea"])
        return {i: e.creado_en for i, e in _ultimas(eventos, "completar_tarea", "cancelar_tarea").items()
                if i in tarea and e.accion == "completar_tarea"}

    incidentes = _ids(s, eventos_sesion, clave["incidente"])
    if accion == "cambiar_severidad":
        return {i: e.creado_en for i, e in _ultimas(eventos, "cambiar_severidad").items()
                if i in incidentes and normalizar(e.parametros.get("severity")) == normalizar(clave["severidad"])}
    if accion == "evaluar_riesgo":
        return {i: e.creado_en for i, e in _ultimas(eventos, "evaluar_riesgo").items() if i in incidentes}
    if accion in ("confirmar", "descartar", "cerrar"):
        return {i: e.creado_en for i, e in _ultimas(eventos, "confirmar", "descartar", "cerrar").items()
                if i in incidentes and e.accion == accion}
    return {}


def _es_del_tipo(accion: str, e: StudyPlatformEvent) -> bool:
    if accion == "importar_fuente":
        return e.accion == "crear_incidente" and _es_importacion(e)
    if accion == "crear_incidente":
        return e.accion == "crear_incidente" and not _es_importacion(e)
    if accion in ("confirmar", "descartar", "cerrar"):
        return e.accion in ("confirmar", "descartar", "cerrar")
    return e.accion == accion


def evaluar_accion(db: Session, s: StudySession, tarea) -> tuple[bool, datetime, dict] | None:
    """(correcta, hora de fin, detalle) de una tarea en curso, o None si aún no hay ninguna acción que evaluar."""
    plantilla = tarea.tarea_plantilla
    eventos = acciones_de(db, s, tarea.id)
    intentos = [e for e in eventos if _es_del_tipo(plantilla.accion, e)]
    if not intentos:
        return None
    clave = plantilla.clave_respuesta or {}
    hechos = cumplimientos(db, s, plantilla.accion, clave, eventos, acciones_de(db, s))
    fin = max(hechos.values()) if hechos else intentos[-1].creado_en
    detalle = {"modo": "plataforma", "accion": plantilla.accion, "esperado": clave, "cumplen": sorted(hechos),
               "acciones": [{"accion": e.accion, "objeto_id": e.objeto_id, "parametros": e.parametros,
                             "hora": e.creado_en.isoformat()} for e in eventos]}
    return bool(hechos), fin, detalle


def a_numero(texto: str) -> float:
    """Número escrito a mano: «4,6» y «4.6» son 4.6; «2,900», «2.900» y «2 900» son 2900."""
    limpio = texto.strip().replace(" ", "")
    if re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", limpio):
        return float(re.sub(r"[.,]", "", limpio))
    return float(limpio.replace(",", "."))


def evaluar_respuesta(clave: dict, respuesta: str) -> tuple[bool, dict]:
    """Consulta: compara la respuesta escrita o elegida en el panel. Los números admiten coma o punto."""
    correcta = clave["correcta"]
    if isinstance(correcta, (int, float)):
        try:
            coincide = a_numero(respuesta) == float(correcta)
        except ValueError:
            coincide = False
    else:
        coincide = normalizar(respuesta) == normalizar(correcta)
    return coincide, {"modo": "consulta", "esperado": correcta, "obtenido": respuesta, "coincide": coincide}


def _criterio(datos: dict | None) -> tuple[str, dict]:
    datos = dict(datos or {})
    return datos.pop("accion", ""), datos


def evaluar_registros(db: Session, s: StudySession) -> None:
    """F-02 al cerrar: un registro queda integrado si exactamente un objeto de la sesión cumple."""
    eventos = acciones_de(db, s)
    for fila in s.registros:
        accion, clave = _criterio(fila.registro_plantilla.criterio)
        ids = sorted(cumplimientos(db, s, accion, clave, eventos, eventos))
        fila.integrado_auto = len(ids) == 1
        fila.detalle = {"criterio": fila.registro_plantilla.criterio, "coincidencias": ids,
                        "nota": "integrado" if len(ids) == 1 else
                        "duplicado: más de un objeto cumple el criterio" if ids else
                        "ningún objeto de la sesión cumple el criterio"}


def disponibilidad(db: Session, s: StudySession) -> dict[int, datetime | None]:
    """F-03: {id de la fila: hora en que la información quedó guardada, o None}."""
    eventos = acciones_de(db, s)
    salida = {}
    for fila in s.infos:
        accion, clave = _criterio(fila.info_plantilla.evidencia)
        horas = cumplimientos(db, s, accion, clave, eventos, eventos).values()
        salida[fila.id] = min(horas) if horas else None
    return salida
