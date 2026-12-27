"""Sesiones del estudio: alta, inicio, carga manual de fichas (pretest), cierre y anulación.

Reglas principales:
- Una sesión real exige una plantilla congelada; una de demostración admite borradores.
- Pretest: el observador transcribe las fichas en bloque (modo manual). Postest: el sistema cronometra.
- Al crear la sesión se crean sus filas F-01, F-02 y F-03, todas pendientes.
- Cerrar exige que cada fila tenga resultado: tarea terminada, registro decidido e información resuelta.
"""
from datetime import timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.models.study_catalog import StudyTemplate
from app.models.study_sessions import (
    StudyParticipant, StudySession, StudySessionInfo, StudySessionRecord, StudySessionTask,
)
from app.schemas.study_sessions import ManualCaptureIn, ParticipantIn, SessionIn
from app.services.study_evaluation import evaluar_integracion, evaluar_tarea
from app.utils.time_utils import utcnow


class StudyError(Exception):
    """Operación rechazada por una regla del estudio. `status` es el código HTTP que corresponde."""

    def __init__(self, mensaje: str, status: int = 409):
        super().__init__(mensaje)
        self.status = status


def _naive(dt):
    return dt.replace(tzinfo=None) if dt.tzinfo else dt


def create_participant(db: Session, data: ParticipantIn) -> StudyParticipant:
    if db.query(StudyParticipant).filter(StudyParticipant.codigo == data.codigo).first():
        raise StudyError(f"ya existe el participante {data.codigo}")
    p = StudyParticipant(codigo=data.codigo, perfil=data.perfil, grado=data.grado, activo=True)
    db.add(p)
    db.commit()
    return p


def _participante(db: Session, codigo: str, perfil: str) -> StudyParticipant:
    p = db.query(StudyParticipant).filter(StudyParticipant.codigo == codigo).first()
    if p is None:
        raise StudyError(f"no existe el participante {codigo}", 404)
    if not p.activo:
        raise StudyError(f"el participante {codigo} está inactivo", 422)
    if p.perfil != perfil:
        raise StudyError(f"{codigo} tiene perfil {p.perfil}, no {perfil}", 422)
    return p


def create_session(db: Session, data: SessionIn, observador: str) -> StudySession:
    t = db.query(StudyTemplate).filter(StudyTemplate.id == data.template_id).first()
    if t is None:
        raise StudyError("plantilla no encontrada", 404)
    if not data.demo and t.estado != "congelado":
        raise StudyError("las sesiones reales exigen una plantilla congelada; las de demostración no")

    _participante(db, data.participante_codigo, "operador")
    if data.oficial_codigo:
        _participante(db, data.oficial_codigo, "oficial")

    duplicada = (
        db.query(StudySession)
        .filter(
            StudySession.template_id == t.id,
            StudySession.version == t.version,
            StudySession.fase == data.fase,
            StudySession.participante_codigo == data.participante_codigo,
            StudySession.estado != "anulada",
        )
        .first()
    )
    if duplicada is not None:
        raise StudyError(
            f"{data.participante_codigo} ya tiene una sesión de {t.codigo} v{t.version} en {data.fase}"
        )

    s = StudySession(
        template_id=t.id, version=t.version, fase=data.fase,
        participante_codigo=data.participante_codigo, oficial_codigo=data.oficial_codigo,
        observador=observador, modo_captura=data.modo_captura, estado="preparada",
        demo=data.demo, notas=data.notas,
    )
    s.tareas = [StudySessionTask(template_task_id=x.id) for x in sorted(t.tareas, key=lambda x: x.orden)]
    s.registros = [StudySessionRecord(template_record_id=x.id) for x in t.registros]
    s.infos = [StudySessionInfo(template_info_id=x.id) for x in t.informaciones]
    db.add(s)
    db.flush()
    s.region = f"EST-S{s.id:03d}"
    db.commit()
    return s


def start_session(db: Session, s: StudySession) -> StudySession:
    if s.modo_captura != "sistema":
        raise StudyError("solo las sesiones en modo sistema se inician con el cronómetro")
    if s.estado != "preparada":
        raise StudyError("la sesión ya fue iniciada, cerrada o anulada")
    s.estado = "en_curso"
    s.inicio = utcnow()
    db.commit()
    return s


def _faltan(esperadas: set, recibidas: list, nombre: str) -> None:
    if len(set(recibidas)) != len(recibidas):
        raise StudyError(f"{nombre} repetidas en la captura")
    faltan = sorted(esperadas - set(recibidas), key=str)
    sobran = sorted(set(recibidas) - esperadas, key=str)
    if faltan or sobran:
        partes = []
        if faltan:
            partes.append(f"faltan {faltan}")
        if sobran:
            partes.append(f"no pertenecen a la plantilla {sobran}")
        raise StudyError(f"captura incompleta en {nombre}: " + "; ".join(partes), 422)


def manual_capture(db: Session, s: StudySession, data: ManualCaptureIn) -> StudySession:
    """Carga en bloque las fichas F-01, F-02 y F-03 de una sesión de pretest (modo manual)."""
    if s.modo_captura != "manual":
        raise StudyError("solo las sesiones en modo manual aceptan fichas transcritas")
    if s.estado not in ("preparada", "en_curso"):
        raise StudyError("la sesión ya está cerrada o anulada")

    filas_tarea = {f.tarea_plantilla.orden: f for f in s.tareas}
    filas_registro = {f.registro_plantilla.clave: f for f in s.registros}
    filas_info = {f.info_plantilla.clave: f for f in s.infos}

    _faltan(set(filas_tarea), [t.orden for t in data.tareas], "tareas")
    _faltan(set(filas_registro), [r.clave for r in data.registros], "registros")
    _faltan(set(filas_info), [i.clave for i in data.informaciones], "informaciones")

    for t in data.tareas:
        f = filas_tarea[t.orden]
        f.inicio = _naive(t.inicio)
        f.fin = _naive(t.fin)
        f.duracion_seg = int(round((f.fin - f.inicio).total_seconds()))
        f.correcta_final = t.correcta
        f.evaluacion_auto = "sin_evaluar"
        f.detalle_evaluacion = {"origen": "ficha transcrita por el observador"}
        f.estado = "completada"

    for r in data.registros:
        f = filas_registro[r.clave]
        f.integrado_final = r.integrado
        f.integrado_auto = None

    for i in data.informaciones:
        f = filas_info[i.clave]
        plazo = f.info_plantilla.plazo_min
        if i.minuto_disponible is None:
            f.minuto_disponible = None
            f.a_tiempo = False
            f.disponible_en = None
        else:
            f.minuto_disponible = Decimal(str(i.minuto_disponible))
            f.a_tiempo = i.minuto_disponible <= plazo
            f.disponible_en = (s.inicio + timedelta(minutes=i.minuto_disponible)) if s.inicio else None
        f.confirmado_por = s.observador

    s.estado = "en_curso"
    db.commit()
    return s


def close_session(db: Session, s: StudySession) -> StudySession:
    if s.estado != "en_curso":
        raise StudyError("solo se cierra una sesión en curso: inícala o cárgala antes")

    tareas = [f for f in s.tareas if f.estado not in ("completada", "incompleta")]
    infos = [f for f in s.infos if f.a_tiempo is None]
    if tareas or infos:
        raise StudyError(
            "faltan resultados para cerrar: "
            f"{len(tareas)} tareas y {len(infos)} informaciones sin resultado"
        )
    if s.modo_captura == "sistema":
        # F-02 se evalúa al cerrar. El observador puede cambiar el resultado después (override).
        evaluar_integracion(db, s, hasta=utcnow())
        for f in s.registros:
            if f.integrado_final is None:
                f.integrado_final = f.integrado_auto
    registros = [f for f in s.registros if f.integrado_final is None]
    if registros:
        raise StudyError(f"faltan resultados para cerrar: {len(registros)} registros sin resultado")

    s.fin = utcnow()
    s.estado = "cerrada"
    db.commit()
    return s


def override_tarea(db: Session, s: StudySession, tarea_id: int, correcta: bool, motivo: str) -> tuple:
    """El observador cambia correcta_final de una tarea finalizada. Devuelve (anterior, nuevo)."""
    if s.estado == "anulada":
        raise StudyError("la sesión está anulada")
    t = _fila_por_id(s.tareas, tarea_id, "la tarea")
    if t.estado not in ("completada", "incompleta"):
        raise StudyError("solo se corrige una tarea finalizada")
    anterior = t.correcta_final
    t.correcta_final = correcta
    t.motivo_correccion = motivo.strip()
    db.commit()
    return anterior, correcta


def override_registro(db: Session, s: StudySession, registro_id: int, integrado: bool, motivo: str) -> tuple:
    """El observador cambia integrado_final de un registro. Devuelve (anterior, nuevo)."""
    if s.estado == "anulada":
        raise StudyError("la sesión está anulada")
    r = _fila_por_id(s.registros, registro_id, "el registro")
    anterior = r.integrado_final
    r.integrado_final = integrado
    r.motivo_correccion = motivo.strip()
    db.commit()
    return anterior, integrado


def void_session(db: Session, s: StudySession, motivo: str) -> StudySession:
    if s.estado == "anulada":
        raise StudyError("la sesión ya está anulada")
    s.estado = "anulada"
    s.notas = ((s.notas + "\n") if s.notas else "") + f"ANULADA: {motivo}"
    db.commit()
    return s


def load_session(db: Session, session_id: int) -> Optional[StudySession]:
    return (
        db.query(StudySession)
        .options(
            selectinload(StudySession.plantilla),
            selectinload(StudySession.tareas).selectinload(StudySessionTask.tarea_plantilla),
            selectinload(StudySession.registros).selectinload(StudySessionRecord.registro_plantilla),
            selectinload(StudySession.infos).selectinload(StudySessionInfo.info_plantilla),
        )
        .filter(StudySession.id == session_id)
        .first()
    )


def bloquear_sesion(db: Session, session_id: int) -> None:
    """Bloquea la fila de la sesión hasta terminar la transacción. Evita dos tareas en curso a la vez."""
    db.query(StudySession.id).filter(StudySession.id == session_id).with_for_update().first()


def _fila_por_id(filas, fila_id: int, nombre: str):
    for f in filas:
        if f.id == fila_id:
            return f
    raise StudyError(f"no existe {nombre} {fila_id} en esta sesión", 404)


def _exigir_en_curso(s: StudySession) -> None:
    if s.modo_captura != "sistema":
        raise StudyError("solo las sesiones en modo sistema usan el cronómetro por tarea")
    if s.estado != "en_curso":
        raise StudyError("la sesión no está en curso: iníciela antes")


def start_task(db: Session, s: StudySession, tarea_id: int) -> StudySessionTask:
    """Inicia el cronómetro de una tarea. La hora la guarda el servidor. Solo una tarea en curso a la vez."""
    _exigir_en_curso(s)
    t = _fila_por_id(s.tareas, tarea_id, "la tarea")
    if t.estado == "en_curso":
        raise StudyError("la tarea ya está en curso")
    if t.estado in ("completada", "incompleta"):
        raise StudyError("la tarea ya fue finalizada")
    otra = next((x for x in s.tareas if x.estado == "en_curso"), None)
    if otra is not None:
        raise StudyError(f"ya hay una tarea en curso (orden {otra.tarea_plantilla.orden}): finalícela primero")
    t.estado = "en_curso"
    t.inicio = utcnow()
    db.commit()
    return t


def finish_task(db: Session, s: StudySession, tarea_id: int, incompleta: bool,
                motivo: Optional[str], artefactos: list[str]) -> StudySessionTask:
    """Finaliza la tarea en curso: guarda la hora de fin y la duración. Una incompleta exige motivo."""
    _exigir_en_curso(s)
    t = _fila_por_id(s.tareas, tarea_id, "la tarea")
    if t.estado != "en_curso":
        raise StudyError("la tarea no está en curso")
    if incompleta and not (motivo and len(motivo.strip()) >= 5):
        raise StudyError("una tarea incompleta exige un motivo")
    fin = utcnow()
    t.fin = fin
    t.duracion_seg = int(round((fin - t.inicio).total_seconds()))
    t.estado = "incompleta" if incompleta else "completada"
    t.artefactos = list(artefactos)
    if incompleta:
        t.evaluacion_auto = "incompleta"
        t.correcta_final = False
        t.detalle_evaluacion = {"origen": "incompleta", "motivo": motivo.strip()}
    else:
        evaluacion, correcta, detalle = evaluar_tarea(
            db, t.tarea_plantilla.tipo, t.inicio, t.fin, t.tarea_plantilla.clave_respuesta or {}, t.artefactos)
        t.evaluacion_auto = evaluacion
        t.correcta_final = correcta
        t.detalle_evaluacion = detalle
    db.commit()
    return t


def registrar_informacion(db: Session, s: StudySession, info_id: int, username: str,
                          disponible: bool) -> StudySessionInfo:
    """El oficial marca si la información estuvo disponible. El minuto lo calcula el servidor desde el inicio."""
    _exigir_en_curso(s)
    i = _fila_por_id(s.infos, info_id, "la información")
    if i.a_tiempo is not None:
        raise StudyError("esta información ya tiene resultado")
    ahora = utcnow()
    if disponible:
        minuto = (Decimal(str((ahora - s.inicio).total_seconds())) / Decimal(60)).quantize(Decimal("0.0001"))
        plazo = Decimal(str(i.info_plantilla.plazo_min))
        i.disponible_en = ahora
        i.minuto_disponible = minuto
        i.a_tiempo = minuto <= plazo
    else:
        i.disponible_en = None
        i.minuto_disponible = None
        i.a_tiempo = False
    i.confirmado_por = username
    db.commit()
    return i


def contadores(s: StudySession) -> dict:
    """Cifras de la cabecera y de la lista de verificación de una sesión."""
    tareas = sorted(s.tareas, key=lambda f: f.tarea_plantilla.orden)
    en_curso = next((f for f in tareas if f.estado == "en_curso"), None)
    pendiente = next((f for f in tareas if f.estado == "pendiente"), None)
    actual = en_curso or pendiente
    finalizadas = [f for f in tareas if f.estado in ("completada", "incompleta")]
    return {
        "total_tareas": len(tareas),
        "tarea_actual": actual.tarea_plantilla.orden if actual else None,
        "en_curso": en_curso is not None,
        "completadas": sum(1 for f in tareas if f.estado == "completada"),
        "incompletas": sum(1 for f in tareas if f.estado == "incompleta"),
        "correctas": sum(1 for f in finalizadas if f.correcta_final is True),
        "incorrectas": sum(1 for f in finalizadas if f.correcta_final is False),
        "informaciones_total": len(s.infos),
        "informaciones_verificadas": sum(1 for i in s.infos if i.a_tiempo is not None),
    }


def resumen_participante(db: Session, codigo: str, fase: str) -> dict:
    """Acumulado del participante en una fase: ejercicios cerrados y tareas finalizadas."""
    ejercicios = (
        db.query(StudySession.template_id)
        .filter(StudySession.participante_codigo == codigo, StudySession.fase == fase,
                StudySession.estado == "cerrada")
        .distinct().count()
    )
    tareas = (
        db.query(func.count(StudySessionTask.id))
        .join(StudySession, StudySessionTask.session_id == StudySession.id)
        .filter(StudySession.participante_codigo == codigo, StudySession.fase == fase,
                StudySession.estado != "anulada",
                StudySessionTask.estado.in_(["completada", "incompleta"]))
        .scalar()
    )
    total = db.query(func.count(func.distinct(StudyTemplate.codigo))).scalar()
    return {"participante_codigo": codigo, "fase": fase, "ejercicios_cerrados": ejercicios,
            "ejercicios_total": total, "tareas_finalizadas": tareas}


def session_dict(s: StudySession, observador: bool, detalle: bool = False) -> dict:
    """Representación de la sesión. Claves, criterios y detalles de evaluación solo para el observador."""
    data = {
        "id": s.id,
        "codigo": s.plantilla.codigo,
        "template_id": s.template_id,
        "version": s.version,
        "fase": s.fase,
        "participante_codigo": s.participante_codigo,
        "oficial_codigo": s.oficial_codigo,
        "observador": s.observador,
        "modo_captura": s.modo_captura,
        "estado": s.estado,
        "demo": s.demo,
        "region": s.region,
        "inicio": s.inicio.isoformat() if s.inicio else None,
        "fin": s.fin.isoformat() if s.fin else None,
    }
    if not detalle:
        return data
    data["notas"] = s.notas if observador else None
    # Hora del servidor: el cronómetro del navegador se calcula desde aquí, no desde su reloj.
    data["ahora"] = utcnow().isoformat()
    data["contadores"] = contadores(s)
    data["semillas"] = [{"clave": x.clave, "fuente": x.fuente, "tipo": x.tipo, "contenido": x.contenido}
                        for x in sorted(s.plantilla.semillas, key=lambda x: x.clave)]
    data["tareas"] = [{
        "id": f.id, "orden": f.tarea_plantilla.orden, "tipo": f.tarea_plantilla.tipo,
        "perfil": f.tarea_plantilla.perfil, "instruccion": f.tarea_plantilla.instruccion,
        "estado": f.estado,
        "inicio": f.inicio.isoformat() if f.inicio else None,
        "fin": f.fin.isoformat() if f.fin else None,
        "duracion_seg": f.duracion_seg,
        "correcta_final": f.correcta_final,
        "evaluacion_auto": f.evaluacion_auto if observador else None,
        **({"detalle_evaluacion": f.detalle_evaluacion} if observador else {}),
        "motivo_correccion": f.motivo_correccion if observador else None,
    } for f in s.tareas]
    data["registros"] = [{
        "id": f.id, "clave": f.registro_plantilla.clave,
        "descripcion": f.registro_plantilla.descripcion,
        "fuente_origen": f.registro_plantilla.fuente_origen,
        "integrado_final": f.integrado_final,
        **({"criterio": f.registro_plantilla.criterio, "integrado_auto": f.integrado_auto,
            "detalle_integracion": f.detalle, "motivo_correccion": f.motivo_correccion} if observador else {}),
    } for f in s.registros]
    data["infos"] = [{
        "id": f.id, "clave": f.info_plantilla.clave,
        "descripcion": f.info_plantilla.descripcion,
        "plazo_min": f.info_plantilla.plazo_min,
        "minuto_disponible": float(f.minuto_disponible) if f.minuto_disponible is not None else None,
        "a_tiempo": f.a_tiempo,
        "confirmado_por": f.confirmado_por,
    } for f in s.infos]
    return data
