"""Cálculo y almacenamiento de los resultados del estudio (plan, secciones 1.5 y 4.6).

- `calcular_ejercicio` junta TODAS las sesiones cerradas de un ejercicio en una fase (cálculo
  agregado) y guarda una fila en `study_results`. Solo esa fila es el valor oficial.
- `indicadores_sesion` calcula los cuatro indicadores de una sesión (informativo, no se guarda).
- `recalcular_y_auditar` se llama al cerrar, corregir o anular una sesión, y deja la bitácora
  `study.calculo`.
- `resumen_global` promedia los valores guardados por fase y calcula la variación.
"""
import csv
import io
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session, selectinload

from app.core.auth import log_audit
from app.models.study_catalog import StudyTemplate
from app.models.study_results import StudyResult
from app.models.study_sessions import StudyParticipant, StudySession, StudySessionTask
from app.services import study_indicators as ind
from app.utils.time_utils import utcnow


def _sesiones(db: Session, *filtros) -> list[StudySession]:
    return (
        db.query(StudySession)
        .options(
            selectinload(StudySession.tareas).selectinload(StudySessionTask.tarea_plantilla),
            selectinload(StudySession.registros),
            selectinload(StudySession.infos),
        )
        .filter(*filtros)
        .all()
    )


def _datos(sesiones: list[StudySession]):
    tareas = [ind.TareaDatos(tipo=f.tarea_plantilla.tipo, estado=f.estado, correcta=f.correcta_final,
                             duracion_seg=f.duracion_seg) for s in sesiones for f in s.tareas]
    registros = [ind.RegistroDatos(integrado=r.integrado_final) for s in sesiones for r in s.registros]
    infos = [ind.InfoDatos(a_tiempo=i.a_tiempo) for s in sesiones for i in s.infos]
    return tareas, registros, infos


def _valores(v: ind.Indicadores) -> dict:
    return {
        "registro_min": ind.redondear(v.registro_min),
        "integracion_pct": ind.redondear(v.integracion_pct),
        "consulta_min": ind.redondear(v.consulta_min),
        "disponibilidad_pct": ind.redondear(v.disponibilidad_pct),
        "n_tareas_registro_correctas": v.n_tareas_registro_correctas,
        "n_consultas_correctas": v.n_consultas_correctas,
        "n_tareas_incorrectas": v.n_tareas_incorrectas,
        "n_tareas_incompletas": v.n_tareas_incompletas,
        "n_registros_requeridos": v.n_registros_requeridos,
        "n_registros_integrados": v.n_registros_integrados,
        "n_informaciones": v.n_informaciones,
        "n_informaciones_a_tiempo": v.n_informaciones_a_tiempo,
    }


def calcular_ejercicio(db: Session, template_id: int, version: int, fase: str) -> StudyResult:
    """Recalcula y guarda el valor oficial de un ejercicio en una fase, sobre sus sesiones cerradas."""
    sesiones = _sesiones(db, StudySession.template_id == template_id, StudySession.version == version,
                         StudySession.fase == fase, StudySession.estado == "cerrada")
    fila = (db.query(StudyResult)
            .filter_by(template_id=template_id, version=version, fase=fase).one_or_none())
    if fila is None:
        fila = StudyResult(template_id=template_id, version=version, fase=fase)
        db.add(fila)
    for clave, valor in _valores(ind.calcular(*_datos(sesiones))).items():
        setattr(fila, clave, valor)
    fila.n_sesiones = len(sesiones)
    fila.demo = any(s.demo for s in sesiones)
    fila.calculado_en = utcnow()
    db.commit()
    return fila


def recalcular_todo(db: Session, user=None) -> int:
    """Recalcula todos los ejercicios con sesiones cerradas. Sirve para sesiones cerradas antes de existir el cálculo."""
    claves = (db.query(StudySession.template_id, StudySession.version, StudySession.fase)
              .filter(StudySession.estado == "cerrada").distinct().all())
    for template_id, version, fase in claves:
        calcular_ejercicio(db, template_id, version, fase)
    log_audit(db, user, "study.calculo", "study/results", f"recálculo masivo de {len(claves)} ejercicios y fases")
    return len(claves)


def indicadores_sesion(db: Session, sesion: StudySession) -> dict:
    """Los cuatro indicadores de una sola sesión (informativo; no se guarda)."""
    datos = _sesiones(db, StudySession.id == sesion.id)
    return _valores(ind.calcular(*_datos(datos)))


def _resumen_texto(fila: StudyResult) -> str:
    def f(v):
        return "—" if v is None else f"{v:.2f}"
    return (f"ejercicio {fila.template_id} v{fila.version} {fila.fase}: D1={f(fila.registro_min)} "
            f"D2={f(fila.integracion_pct)} D3={f(fila.consulta_min)} D4={f(fila.disponibilidad_pct)} "
            f"sesiones={fila.n_sesiones}")


def recalcular_y_auditar(db: Session, user, sesion: StudySession) -> StudyResult:
    """Recalcula el ejercicio de una sesión y deja la bitácora study.calculo."""
    fila = calcular_ejercicio(db, sesion.template_id, sesion.version, sesion.fase)
    log_audit(db, user, "study.calculo", f"study/results/{sesion.template_id}/{sesion.version}/{sesion.fase}",
              _resumen_texto(fila))
    return fila


def _fila_dict(fila: StudyResult, codigo: str) -> dict:
    return {
        "template_id": fila.template_id, "ejercicio": codigo, "version": fila.version, "fase": fila.fase,
        "registro_min": fila.registro_min, "integracion_pct": fila.integracion_pct,
        "consulta_min": fila.consulta_min, "disponibilidad_pct": fila.disponibilidad_pct,
        "n_sesiones": fila.n_sesiones,
        "n_tareas_registro_correctas": fila.n_tareas_registro_correctas,
        "n_consultas_correctas": fila.n_consultas_correctas,
        "n_tareas_incorrectas": fila.n_tareas_incorrectas,
        "n_tareas_incompletas": fila.n_tareas_incompletas,
        "n_registros_requeridos": fila.n_registros_requeridos,
        "n_registros_integrados": fila.n_registros_integrados,
        "n_informaciones": fila.n_informaciones,
        "n_informaciones_a_tiempo": fila.n_informaciones_a_tiempo,
        "demo": fila.demo,
        "calculado_en": fila.calculado_en.isoformat() if fila.calculado_en else None,
    }


def listar_resultados(db: Session) -> list[dict]:
    filas = (db.query(StudyResult, StudyTemplate.codigo)
             .join(StudyTemplate, StudyResult.template_id == StudyTemplate.id)
             .order_by(StudyTemplate.codigo, StudyResult.fase).all())
    return [_fila_dict(r, codigo) for r, codigo in filas]


def resumen_global(db: Session) -> dict:
    """Promedio por fase de los valores guardados y variación (plan 1.5, nivel 3)."""
    filas = listar_resultados(db)
    por_fase: dict[str, list[dict]] = {"pretest": [], "postest": []}
    for r in filas:
        por_fase.setdefault(r["fase"], []).append(r)
    resumen = ind.resumen(por_fase)
    codigos_pre = {r["ejercicio"] for r in por_fase["pretest"] if r["n_sesiones"] > 0}
    codigos_post = {r["ejercicio"] for r in por_fase["postest"] if r["n_sesiones"] > 0}
    resumen["pares_completos"] = len(codigos_pre & codigos_post)
    resumen["demo"] = any(r["demo"] for r in filas)
    return resumen


def progreso(db: Session) -> dict:
    """Avance de la recolección: qué sesiones están hechas, por ejercicio, participante y fase."""
    congeladas = (db.query(StudyTemplate).filter(StudyTemplate.estado == "congelado")
                  .order_by(StudyTemplate.codigo, StudyTemplate.version).all())
    # Solo cuenta la última versión congelada de cada ejercicio: las anteriores quedan como historial.
    plantillas = list({p.codigo: p for p in congeladas}.values())
    participantes = [p.codigo for p in db.query(StudyParticipant).filter(StudyParticipant.activo.is_(True))
                     .order_by(StudyParticipant.codigo).all()]
    ids = {p.id: (p.codigo, p.version) for p in plantillas}
    prioridad = {"cerrada": 3, "en_curso": 2, "preparada": 1}
    estados: dict[tuple, str] = {}
    if ids:
        for s in db.query(StudySession).filter(StudySession.estado != "anulada",
                                               StudySession.template_id.in_(list(ids))).all():
            clave = (s.template_id, s.fase, s.participante_codigo)
            if prioridad.get(s.estado, 0) > prioridad.get(estados.get(clave, ""), 0):
                estados[clave] = s.estado
    ejercicios = []
    for p in plantillas:
        celdas = {fase: {c: estados.get((p.id, fase, c), "pendiente") for c in participantes}
                  for fase in ("pretest", "postest")}
        ejercicios.append({"ejercicio": p.codigo, "version": p.version, "celdas": celdas})
    previstas = len(plantillas) * len(participantes) * 2
    realizadas = sum(1 for v in estados.values() if v == "cerrada")
    return {"previstas": previstas, "realizadas": realizadas, "participantes": participantes,
            "ejercicios": ejercicios}


def _f(v: Optional[Decimal]) -> str:
    return "" if v is None else f"{Decimal(v).quantize(ind.DOS_DECIMALES)}"


def csv_ancho(db: Session) -> str:
    cabecera = ["ejercicio", "version", "fase", "d1_min", "d2_pct", "d3_min", "d4_pct", "n_sesiones",
                "n_tareas_registro_correctas", "n_consultas_correctas", "n_tareas_incorrectas",
                "n_tareas_incompletas", "n_registros_requeridos", "n_registros_integrados",
                "n_informaciones", "n_informaciones_a_tiempo", "demo"]
    filas = [[r["ejercicio"], r["version"], r["fase"], _f(r["registro_min"]), _f(r["integracion_pct"]),
              _f(r["consulta_min"]), _f(r["disponibilidad_pct"]), r["n_sesiones"],
              r["n_tareas_registro_correctas"], r["n_consultas_correctas"], r["n_tareas_incorrectas"],
              r["n_tareas_incompletas"], r["n_registros_requeridos"], r["n_registros_integrados"],
              r["n_informaciones"], r["n_informaciones_a_tiempo"], int(r["demo"])]
             for r in listar_resultados(db)]
    return _escribir(cabecera, filas)


def csv_largo(db: Session) -> str:
    nombres = {"registro_min": "D1", "integracion_pct": "D2", "consulta_min": "D3", "disponibilidad_pct": "D4"}
    filas = []
    for r in listar_resultados(db):
        for clave, etiqueta in nombres.items():
            filas.append([r["ejercicio"], r["fase"], etiqueta, _f(r[clave])])
    return _escribir(["ejercicio", "fase", "indicador", "valor"], filas)


def csv_tareas(db: Session) -> str:
    cabecera = ["ejercicio", "version", "fase", "sesion_id", "participante", "demo", "orden", "tipo", "estado",
                "duracion_seg", "correcta_final", "evaluacion_auto", "motivo_correccion"]
    filas = []
    sesiones = _sesiones(db, StudySession.estado == "cerrada")
    sesiones.sort(key=lambda s: (s.template_id, s.version, s.fase, s.id))
    for s in sesiones:
        codigo = s.plantilla.codigo
        for f in sorted(s.tareas, key=lambda t: t.tarea_plantilla.orden):
            filas.append([codigo, s.version, s.fase, s.id, s.participante_codigo, int(s.demo),
                          f.tarea_plantilla.orden, f.tarea_plantilla.tipo, f.estado, f.duracion_seg,
                          "" if f.correcta_final is None else int(f.correcta_final),
                          f.evaluacion_auto or "", f.motivo_correccion or ""])
    return _escribir(cabecera, filas)


def _escribir(cabecera: list, filas: list) -> str:
    buf = io.StringIO()
    escritor = csv.writer(buf)
    escritor.writerow(cabecera)
    escritor.writerows(filas)
    return "\ufeff" + buf.getvalue()
