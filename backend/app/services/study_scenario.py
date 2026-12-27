"""Escenario del ejercicio dentro de los módulos de la plataforma.

Las semillas de una plantilla se reparten así:
- cop, recursos, tareas, activos: se insertan como objetos reales (incidentes, unidades, tareas, activos
  críticos) al iniciar la sesión. Sus IDs quedan en `StudySession.escenario_ids`.
- bomberos, sutran, sismos, cnat, noticias: esas páginas consultan fuentes en vivo. Mientras hay una sesión
  en curso, `respuesta_fuente` entrega el escenario con el mismo formato (lo sirve el middleware del estudio).
  Así todos los participantes ven los mismos datos.

Al cerrar o anular se borran, por ID exacto, los objetos del escenario y los que creó el participante.
Nunca se borra por filtro. Si hay datos ajenos al estudio, la sesión no se inicia.
"""
import uuid
from datetime import timedelta, timezone

from sqlalchemy.orm import Session

from app.core.cached import _get_client
from app.models.cop import CriticalAsset, Incident, OperationalTask, OwnUnit
from app.models.sitrep import SituationReport
from app.models.study_catalog import StudyTemplate
from app.models.study_sessions import StudyPlatformEvent, StudySession
from app.services.study_errors import StudyError
from app.utils.time_utils import utcnow

ORIGEN = "estudio"
TABLAS = {"cop": Incident, "recursos": OwnUnit, "tareas": OperationalTask, "activos": CriticalAsset}
# Acciones que crean un objeto y la tabla donde queda.
CREAN = {"crear_incidente": Incident, "consolidar": Incident, "crear_tarea": OperationalTask,
         "crear_recurso": OwnUnit, "generar_sitrep": SituationReport}
LIMA = timezone(timedelta(hours=-5))


def es_integrada(t: StudyTemplate) -> bool:
    """True si el ejercicio se resuelve en los módulos (sus tareas declaran acción)."""
    return any(x.accion for x in t.tareas)


# ── carga ──

def _exigir_plataforma_limpia(db: Session) -> None:
    conteos = {"incidentes": db.query(Incident).count(), "recursos": db.query(OwnUnit).count(),
               "tareas operacionales": db.query(OperationalTask).count()}
    ajenos = [f"{n} {nombre}" for nombre, n in conteos.items() if n]
    if ajenos:
        raise StudyError(
            "la plataforma tiene datos que no son del ejercicio (" + ", ".join(ajenos) + "). "
            "Se mezclarían con el escenario: retíralos o usa una instalación solo para el estudio"
        )


def cargar_escenario(db: Session, s: StudySession) -> None:
    """Inserta el escenario en los módulos. No confirma la transacción: la confirma quien llama."""
    _exigir_plataforma_limpia(db)
    semillas = sorted(s.plantilla.semillas, key=lambda x: x.clave)
    ids = {x.clave: uuid.uuid4() for x in semillas if x.modulo in TABLAS}
    ahora = utcnow()
    for x in semillas:
        if x.modulo not in TABLAS:
            continue
        d = dict(x.datos or {})
        creado = ahora - timedelta(minutes=d.pop("hace_min", 0))
        fila = {"id": ids[x.clave], "created_at": creado}
        if x.modulo == "cop":
            fila |= {"external_id": x.clave, "source_system": ORIGEN, "source_name": x.fuente,
                     "created_by": "escenario", "updated_at": creado, "status": "nuevo", "tags": [ORIGEN]}
        elif x.modulo == "recursos":
            fila |= {"status": "disponible"}
            if d.get("incidente"):
                fila["assigned_incident_id"] = ids[d.pop("incidente")]
        elif x.modulo == "tareas":
            fila |= {"created_by": "escenario", "status": "pendiente"}
            if d.get("incidente"):
                fila["incident_id"] = str(ids[d.pop("incidente")])
        elif x.modulo == "activos":
            fila |= {"tags": [ORIGEN]}
        db.add(TABLAS[x.modulo](**(fila | d)))
    s.escenario_ids = {x.clave: {"modulo": x.modulo, "id": str(ids[x.clave])} for x in semillas if x.clave in ids}
    db.flush()


# ── retiro ──

def _objetos_de_sesion(db: Session, s: StudySession) -> dict[type, set[str]]:
    objetos: dict[type, set[str]] = {}
    for ref in (s.escenario_ids or {}).values():
        objetos.setdefault(TABLAS[ref["modulo"]], set()).add(ref["id"])
    creados = db.query(StudyPlatformEvent.accion, StudyPlatformEvent.objeto_id).filter(
        StudyPlatformEvent.session_id == s.id, StudyPlatformEvent.accion.in_(list(CREAN)),
        StudyPlatformEvent.objeto_id.isnot(None))
    for accion, objeto_id in creados:
        objetos.setdefault(CREAN[accion], set()).add(objeto_id)
    return objetos


def _clave_pk(modelo: type, valor: str):
    return valor if modelo is SituationReport else uuid.UUID(valor)


def _copia(objeto) -> dict:
    return {c.name: v if isinstance(v := getattr(objeto, c.name), (int, float, bool, list, dict, type(None)))
            else str(v) for c in objeto.__table__.columns}


def guardar_evidencia(db: Session, s: StudySession) -> None:
    """Copia en la sesión el estado final de los objetos y las acciones, antes de retirar el escenario."""
    objetos = []
    for modelo, ids in _objetos_de_sesion(db, s).items():
        for objeto_id in sorted(ids):
            o = db.get(modelo, _clave_pk(modelo, objeto_id))
            if o is not None:
                objetos.append({"tabla": modelo.__tablename__, "datos": _copia(o)})
    eventos = db.query(StudyPlatformEvent).filter_by(session_id=s.id).order_by(StudyPlatformEvent.id)
    s.evidencia = {"objetos": objetos, "acciones": [
        {"accion": e.accion, "objeto_id": e.objeto_id, "parametros": e.parametros, "usuario": e.usuario,
         "session_task_id": e.session_task_id, "creado_en": e.creado_en.isoformat()} for e in eventos]}


def olvidar_kpis() -> None:
    """Descarta los KPI del COP guardados en caché (30 s): son de antes de cargar o retirar el escenario."""
    try:
        cliente = _get_client()
        for clave in cliente.scan_iter(match="cache:app.routes.cop:get_kpis:*"):
            cliente.delete(clave)
    except Exception:
        pass   # sin Redis no hay caché que descartar; en el peor caso se corrige sola en 30 s


def retirar_escenario(db: Session, s: StudySession) -> None:
    """Borra solo los objetos de esta sesión, por ID. No confirma la transacción."""
    objetos = _objetos_de_sesion(db, s)
    # Las tareas primero: pueden apuntar a unidades.
    for modelo in sorted(objetos, key=lambda m: m is not OperationalTask):
        ids = [_clave_pk(modelo, i) for i in objetos[modelo]]
        db.query(modelo).filter(modelo.id.in_(ids)).delete(synchronize_session=False)
    db.flush()


# ── fuentes ──

def sesion_en_curso(db: Session) -> StudySession | None:
    s = db.query(StudySession).filter(
        StudySession.estado == "en_curso", StudySession.modo_captura == "sistema").first()
    return s if s is not None and es_integrada(s.plantilla) else None


def _momento(s: StudySession, x) -> "tuple":
    """Hora del hecho en UTC y en Lima: el inicio de la sesión menos `hace_min`."""
    utc = (s.inicio - timedelta(minutes=(x.datos or {}).get("hace_min", 0))).replace(tzinfo=timezone.utc)
    return utc, utc.astimezone(LIMA)


def _bombero(s, x) -> dict:
    d, (_, lima) = x.datos, _momento(s, x)
    return {"id": x.clave, "fecha": lima.strftime("%d/%m/%Y %I:%M:%S %p"), "direccion": d["direccion"],
            "distrito": d["distrito"], "lat": d["lat"], "lng": d["lng"], "tipo": d["tipo"], "detalle": d["detalle"],
            "estado": d["estado"], "maquinas": d.get("maquinas", []), "tiene_mapa": False}


def _alerta(s, x) -> dict:
    d, (_, lima) = x.datos, _momento(s, x)
    fecha = lima.strftime("%Y-%m-%d %H:%M:%S")
    return {"id": x.clave, "estado": d["tipo_estado"].upper(), "motivo": d["motivo"], "evento": d["evento"],
            "afectacion": d["afectacion"], "nombre_carretera": d["nombre_carretera"],
            "codigo_via": d.get("codigo_via", ""), "ubigeo": d.get("ubigeo", ""), "fecha_evento": fecha,
            "fecha_actualizacion": fecha, "fuente": x.fuente, "tipo_alerta": "", "visualizacion": "",
            "alerta_activa_24h": "SI", "cant_pasajeros": d.get("cant_pasajeros", 0),
            "cant_mercancias": d.get("cant_mercancias", 0), "latitud": d["lat"], "longitud": d["lng"],
            "tipo_estado": d["tipo_estado"]}


def _sismo(s, x) -> dict:
    d, (_, lima) = x.datos, _momento(s, x)
    return {"codigo": x.clave, "magnitud": d["magnitud"], "profundidad": d["profundidad"],
            "referencia": d["referencia"], "intensidad": d.get("intensidad", ""), "latitud": d["lat"],
            "longitud": d["lng"], "fecha_local": lima.isoformat(),
            "hora_local": lima.strftime("%H:%M:%S"), "tipomagnitud": "M",
            "mapa_url": "", "informe_url": ""}


def _cnat(s, x) -> dict:
    d, (_, lima) = x.datos, _momento(s, x)
    return {"id": x.clave, "codigo": x.clave, "fecha": lima.strftime("%Y-%m-%d %H:%M:%S"), "tipo": "SISMO",
            "fuente": x.fuente, "referencia": d["referencia"], "region": d["referencia"], "magnitud": d["magnitud"],
            "profundidad": d["profundidad"], "latitud": d["lat"], "longitud": d["lng"],
            "evaluacion": d["evaluacion"], "mode_tsunami": "1", "imagen": "", "created_at": "", "updated_at": "",
            "id_evaluation": "", "id_source": "", "id_type": "", "id_reference": ""}


def _noticia(s, x) -> dict:
    # La página de Noticias solo muestra el título: el texto completo va ahí para que el operador pueda leerlo.
    d, (utc, _) = x.datos, _momento(s, x)
    return {"id": x.clave, "titulo": f"{d['titulo']}. {d['descripcion']}", "fuente": x.fuente, "descripcion": d["descripcion"],
            "publicado": utc.isoformat(), "enlace": "", "valor": d.get("valor", 50),
            "etiquetas": d.get("etiquetas", [])}


def respuesta_fuente(s: StudySession, ruta: str, params: dict) -> dict | None:
    """Respuesta de una página de fuentes durante el ejercicio, o None si la ruta no es de una fuente.

    Se ignoran los filtros de fecha: todo el escenario ocurre el día de la sesión.
    """
    ruta = ruta.rstrip("/")

    def de(modulo: str) -> list:
        return [x for x in sorted(s.plantilla.semillas, key=lambda x: x.clave) if x.modulo == modulo]

    if ruta == "/bomberos/incidents":
        items = [_bombero(s, x) for x in de("bomberos")]
        return {"incidents": items, "total": len(items), "total_raw": len(items)}
    if ruta == "/sutran/alertas":
        items = [_alerta(s, x) for x in de("sutran")]
        grupos = {k: [i for i in items if i["tipo_estado"] == k] for k in ("normal", "restringido", "interrumpido")}
        return {**grupos, "fecha_hora_actualizacion": _ahora_lima(), "numeros": {f"num_alertas_{k}": len(v) for k, v in grupos.items()},
                "total_alertas": len(items)}
    if ruta == "/sismos/reportes":
        return {"reportes": [_sismo(s, x) for x in de("sismos")]}
    if ruta == "/sismos/ultimo":
        semillas = de("sismos")
        if not semillas:
            return {}
        x = min(semillas, key=lambda x: x.datos.get("hace_min", 0))
        return {**_sismo(s, x), "fecha_hora": _momento(s, x)[1].isoformat(), "intensidades": "", "tipo_evento": "",
                "mapa_sismico_url": "", "mapa_acelerometrico_url": ""}
    if ruta == "/cnat/eventos":
        minimo = float(params.get("magnitud_min") or 0)
        eventos = [e for e in (_cnat(s, x) for x in de("cnat")) if e["magnitud"] >= minimo]
        return {"eventos": eventos, "total": len(eventos)}
    if ruta == "/noticias":
        texto = (params.get("busqueda") or "").lower()
        fuente = (params.get("fuente") or "").lower()
        minimo = int(params.get("valor_min") or 0)
        items = [n for n in (_noticia(s, x) for x in de("noticias"))
                 if texto in f"{n['titulo']} {n['descripcion']}".lower() and fuente in n["fuente"].lower()
                 and n["valor"] >= minimo]
        return {"noticias": sorted(items, key=lambda n: n["publicado"], reverse=True)}
    if ruta == "/noticias/fuentes":
        return {"fuentes": sorted({x.fuente for x in de("noticias")})}
    if ruta == "/militares":
        return {"noticias": []}
    return None


def _ahora_lima() -> str:
    return utcnow().replace(tzinfo=timezone.utc).astimezone(LIMA).strftime("%Y-%m-%d %H:%M:%S")
