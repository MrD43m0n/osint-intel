"""Esquema del catálogo de ejercicios del estudio (tesis).

Cada archivo `app/data/study_exercises/E01.json` describe una versión de un ejercicio simulado con datos
ficticios. Los archivos solo pueden declarar estado "borrador" o "revisado"; congelar una plantilla se hace
por la API (`POST /study/templates/{id}/freeze`), nunca desde un archivo.

Claves: cada semilla, registro requerido e información lleva una clave única dentro de su ejercicio,
con el prefijo del código (E01-S01, E01-R01, E01-I01). Las consultas refieren a claves de semillas.
"""
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

TASK_TYPES = ("registro", "actualizacion", "consulta")
PROFILES = ("operador", "oficial")
SEED_TYPES = ("reporte", "nota", "dato_abierto")
FILE_STATES = ("borrador", "revisado")
CODE_RE = re.compile(r"^E\d{2}$")


class TaskSpec(BaseModel):
    orden: int = Field(..., ge=1)
    tipo: Literal["registro", "actualizacion", "consulta"]
    perfil: Literal["operador", "oficial"]
    instruccion: str = Field(..., min_length=5, max_length=1000)
    # Registro y actualización: campos esperados en el objeto. Consulta: {"claves": [claves de semillas]}.
    clave_respuesta: dict[str, Any]

    @model_validator(mode="after")
    def _check_answer(self) -> "TaskSpec":
        if self.tipo == "consulta":
            claves = self.clave_respuesta.get("claves")
            if not isinstance(claves, list) or not claves or not all(isinstance(c, str) for c in claves):
                raise ValueError("una consulta necesita clave_respuesta.claves: lista no vacía de claves de semillas")
            if set(self.clave_respuesta) != {"claves"}:
                raise ValueError("una consulta solo admite la clave 'claves' en clave_respuesta")
        else:
            if not self.clave_respuesta:
                raise ValueError("un registro o una actualización necesita clave_respuesta con los campos esperados")
            if "claves" in self.clave_respuesta:
                raise ValueError("solo una consulta puede usar 'claves' en clave_respuesta")
        return self


class SeedSpec(BaseModel):
    clave: str = Field(..., min_length=1, max_length=20)
    fuente: str = Field(..., min_length=1, max_length=120)
    tipo: Literal["reporte", "nota", "dato_abierto"]
    contenido: str = Field(..., min_length=5, max_length=2000)


class RequiredRecordSpec(BaseModel):
    clave: str = Field(..., min_length=1, max_length=20)
    descripcion: str = Field(..., min_length=5, max_length=300)
    fuente_origen: str = Field(..., min_length=1, max_length=120)
    # Campos que deben existir en el repositorio al final de la sesión, sin duplicados.
    criterio: dict[str, Any]

    @field_validator("criterio")
    @classmethod
    def _criterio_no_vacio(cls, v: dict[str, Any]) -> dict[str, Any]:
        if not v:
            raise ValueError("el criterio de integración no puede estar vacío")
        return v


class RequiredInfoSpec(BaseModel):
    clave: str = Field(..., min_length=1, max_length=20)
    descripcion: str = Field(..., min_length=5, max_length=300)
    # Minutos desde el inicio de la sesión en que la información debe estar disponible.
    plazo_min: float = Field(..., gt=0, le=1440)


def faltantes(titulo: str, escenario: str, n_tareas: int, n_registros: int, n_infos: int) -> list[str]:
    """Lo que impide revisar o congelar una plantilla. Lista vacía = completa."""
    errores = []
    if not titulo.strip():
        errores.append("falta el título")
    if not escenario.strip():
        errores.append("falta el escenario")
    if n_tareas == 0:
        errores.append("no hay tareas")
    if n_registros == 0:
        errores.append("no hay registros requeridos")
    if n_infos == 0:
        errores.append("no hay información requerida")
    return errores


class ExerciseSpec(BaseModel):
    codigo: str
    version: int = Field(1, ge=1)
    titulo: str = Field("", max_length=200)
    escenario: str = Field("", max_length=4000)
    estado: Literal["borrador", "revisado"] = "borrador"
    tareas: list[TaskSpec] = Field(default_factory=list)
    semillas: list[SeedSpec] = Field(default_factory=list)
    registros_requeridos: list[RequiredRecordSpec] = Field(default_factory=list)
    informaciones_requeridas: list[RequiredInfoSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_template(self) -> "ExerciseSpec":
        if not CODE_RE.match(self.codigo):
            raise ValueError("el código debe tener la forma E01 a E99")

        _unique([t.orden for t in self.tareas], "el orden de tarea")
        _unique([s.clave for s in self.semillas], "la clave de semilla")
        _unique([r.clave for r in self.registros_requeridos], "la clave de registro requerido")
        _unique([i.clave for i in self.informaciones_requeridas], "la clave de información requerida")

        _prefijo(self.codigo, "S", [s.clave for s in self.semillas])
        _prefijo(self.codigo, "R", [r.clave for r in self.registros_requeridos])
        _prefijo(self.codigo, "I", [i.clave for i in self.informaciones_requeridas])

        claves_semilla = {s.clave for s in self.semillas}
        for t in self.tareas:
            if t.tipo == "consulta":
                desconocidas = [c for c in t.clave_respuesta["claves"] if c not in claves_semilla]
                if desconocidas:
                    raise ValueError(f"la tarea {t.orden} referencia semillas inexistentes: {desconocidas}")

        if self.estado == "revisado":
            errores = faltantes(self.titulo, self.escenario, len(self.tareas),
                                len(self.registros_requeridos), len(self.informaciones_requeridas))
            if errores:
                raise ValueError("una plantilla revisada debe estar completa: " + "; ".join(errores))
        return self


def _unique(valores: list, nombre: str) -> None:
    if len(set(valores)) != len(valores):
        raise ValueError(f"se repite {nombre}")


def _prefijo(codigo: str, letra: str, claves: list[str]) -> None:
    patron = re.compile(rf"^{re.escape(codigo)}-{letra}\d{{2}}$")
    for clave in claves:
        if not patron.match(clave):
            raise ValueError(f"la clave '{clave}' debe tener la forma {codigo}-{letra}01")


def contenido_canonico(
    titulo: str,
    escenario: str,
    tareas: list[dict],
    semillas: list[dict],
    registros: list[dict],
    infos: list[dict],
) -> dict:
    """Forma comparable del contenido de una plantilla, sin estado ni versión.

    La carga idempotente usa esta forma para decidir si un archivo cambió respecto de la base de datos.
    """
    return {
        "titulo": titulo,
        "escenario": escenario,
        "tareas": sorted(tareas, key=lambda t: t["orden"]),
        "semillas": sorted(semillas, key=lambda s: s["clave"]),
        "registros_requeridos": sorted(registros, key=lambda r: r["clave"]),
        "informaciones_requeridas": sorted(infos, key=lambda i: i["clave"]),
    }


def contenido_de_spec(spec: ExerciseSpec) -> dict:
    return contenido_canonico(
        spec.titulo,
        spec.escenario,
        [t.model_dump() for t in spec.tareas],
        [s.model_dump() for s in spec.semillas],
        [r.model_dump() for r in spec.registros_requeridos],
        [i.model_dump() for i in spec.informaciones_requeridas],
    )
