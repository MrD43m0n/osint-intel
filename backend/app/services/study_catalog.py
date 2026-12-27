"""Catálogo de ejercicios del estudio: carga idempotente, congelamiento y nuevas versiones.

Reglas:
- La carga desde archivos es idempotente: sin cambios no toca nada.
- Una plantilla congelada no se modifica. Si un archivo difiere de una versión congelada, la carga se rechaza
  y hay que crear una versión nueva.
- Congelar exige una plantilla completa (título, escenario, tareas, registros e información).
- Una versión nueva solo puede partir de una plantilla congelada, y no puede haber dos versiones abiertas
  del mismo ejercicio.
"""
import copy
import logging
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.auth import log_audit
from app.models.study_catalog import (
    StudyTemplate, StudyTemplateInfo, StudyTemplateRecord, StudyTemplateSeed, StudyTemplateTask,
)
from app.models.study_sessions import StudySession
from app.schemas.study_catalog import ExerciseSpec, contenido_canonico, contenido_de_spec, faltantes
from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)

CATALOG_DIR = Path(__file__).resolve().parents[1] / "data" / "study_exercises"


class CatalogError(Exception):
    """Operación rechazada por una regla del catálogo. El mensaje va dirigido al operador."""


@dataclass
class LoadReport:
    lines: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def template_contenido(t: StudyTemplate) -> dict:
    """Forma canónica del contenido de una plantilla guardada (la misma que produce el archivo)."""
    return contenido_canonico(
        t.titulo,
        t.escenario,
        [{"orden": x.orden, "tipo": x.tipo, "perfil": x.perfil,
          "instruccion": x.instruccion, "clave_respuesta": x.clave_respuesta,
          "modulo": x.modulo, "accion": x.accion, "guia": x.guia} for x in t.tareas],
        [{"clave": x.clave, "fuente": x.fuente, "tipo": x.tipo, "contenido": x.contenido,
          "modulo": x.modulo, "datos": x.datos} for x in t.semillas],
        [{"clave": x.clave, "descripcion": x.descripcion, "fuente_origen": x.fuente_origen,
          "criterio": x.criterio} for x in t.registros],
        [{"clave": x.clave, "descripcion": x.descripcion, "plazo_min": x.plazo_min,
          "evidencia": x.evidencia} for x in t.informaciones],
    )


def _aplicar_contenido(t: StudyTemplate, contenido: dict) -> None:
    """Reemplaza título, escenario y todas las partes de la plantilla por `contenido`."""
    t.titulo = contenido["titulo"]
    t.escenario = contenido["escenario"]
    t.tareas = [StudyTemplateTask(**x) for x in contenido["tareas"]]
    t.semillas = [StudyTemplateSeed(**x) for x in contenido["semillas"]]
    t.registros = [StudyTemplateRecord(**x) for x in contenido["registros_requeridos"]]
    t.informaciones = [StudyTemplateInfo(**x) for x in contenido["informaciones_requeridas"]]


def load_spec(db: Session, spec: ExerciseSpec) -> str:
    """Crea, actualiza o deja igual una plantilla según el archivo. Devuelve "creada", "actualizada" o "sin cambios".

    No confirma la transacción: la confirma quien llama.
    """
    contenido = contenido_de_spec(spec)
    existente = (
        db.query(StudyTemplate)
        .filter(StudyTemplate.codigo == spec.codigo, StudyTemplate.version == spec.version)
        .first()
    )
    if existente is None:
        t = StudyTemplate(codigo=spec.codigo, version=spec.version, estado=spec.estado)
        _aplicar_contenido(t, contenido)
        db.add(t)
        db.flush()
        return "creada"

    if existente.estado == "congelado":
        if template_contenido(existente) == contenido:
            return "sin cambios"
        raise CatalogError(
            f"{spec.codigo} v{spec.version} está congelada y no puede modificarse. "
            "Crea una versión nueva desde la API antes de cambiar el contenido."
        )

    if template_contenido(existente) == contenido and existente.estado == spec.estado:
        return "sin cambios"
    if db.query(StudySession).filter(StudySession.template_id == existente.id).count():
        raise CatalogError(
            f"{spec.codigo} v{spec.version} tiene sesiones y no puede modificarse. Si son de demostración, "
            "bórralas con purge_study_demo y vuelve a cargar."
        )
    # Las partes anteriores se borran primero: sus claves son únicas y las nuevas repiten el mismo código.
    existente.tareas, existente.semillas, existente.registros, existente.informaciones = [], [], [], []
    db.flush()
    _aplicar_contenido(existente, contenido)
    existente.estado = spec.estado
    db.flush()
    return "actualizada"


def load_directory(db: Session, directory: Path = CATALOG_DIR) -> LoadReport:
    """Carga todos los archivos E*.json. Un archivo con error no impide cargar los demás."""
    report = LoadReport()
    for path in sorted(directory.glob("E*.json")):
        try:
            spec = ExerciseSpec.model_validate_json(path.read_text(encoding="utf-8"))
            # Nombre admitido: E01.json (versión 1) o E01_v2.json, según la versión que contiene el archivo.
            nombres = {spec.codigo, f"{spec.codigo}_v{spec.version}"}
            if path.stem not in nombres:
                raise CatalogError(f"el código {spec.codigo} v{spec.version} no coincide con el nombre del archivo")
            resultado = load_spec(db, spec)
            db.commit()
        except (ValidationError, CatalogError) as exc:
            db.rollback()
            report.errors.append(f"{path.name}: {_mensaje(exc)}")
            continue
        report.lines.append(f"{spec.codigo} v{spec.version}: {resultado}")
        if resultado != "sin cambios":
            log_audit(db, None, "study.catalogo.carga", f"study/templates/{spec.codigo}-v{spec.version}", resultado)
    return report


def freeze_template(db: Session, template: StudyTemplate, username: str) -> StudyTemplate:
    if template.estado == "congelado":
        raise CatalogError("la plantilla ya está congelada")
    errores = faltantes(template.titulo, template.escenario, len(template.tareas),
                        len(template.registros), len(template.informaciones))
    if errores:
        raise CatalogError("no se puede congelar: " + "; ".join(errores))
    template.estado = "congelado"
    template.revisado_por = username
    template.fecha_revision = utcnow()
    db.commit()
    return template


def new_version(db: Session, source: StudyTemplate) -> StudyTemplate:
    if source.estado != "congelado":
        raise CatalogError("solo se crea una versión nueva a partir de una plantilla congelada")
    abiertas = (
        db.query(StudyTemplate)
        .filter(StudyTemplate.codigo == source.codigo, StudyTemplate.estado != "congelado")
        .count()
    )
    if abiertas:
        raise CatalogError(f"{source.codigo} ya tiene una versión en borrador o revisión")
    ultima = (
        db.query(StudyTemplate.version)
        .filter(StudyTemplate.codigo == source.codigo)
        .order_by(StudyTemplate.version.desc())
        .first()
    )
    nueva = StudyTemplate(codigo=source.codigo, version=ultima[0] + 1, estado="borrador")
    contenido = copy.deepcopy(template_contenido(source))
    _aplicar_contenido(nueva, contenido)
    db.add(nueva)
    db.commit()
    return nueva


def _mensaje(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(f"{'.'.join(str(p) for p in e['loc']) or 'archivo'}: {e['msg']}" for e in exc.errors())
    return str(exc)
