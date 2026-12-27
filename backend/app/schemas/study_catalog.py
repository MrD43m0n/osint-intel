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

# Ejercicios hechos en la plataforma: 6 tareas (4 de registro o actualización y 2 consultas),
# 4 registros requeridos y 3 informaciones. La misma estructura en todos los hace comparables.
ESTRUCTURA = {"registro_actualizacion": 4, "consulta": 2, "registros": 4, "informaciones": 3}

MODULOS_ESCENARIO = {
    # módulo: datos obligatorios de la semilla
    "cop": {"incident_type", "title", "description", "severity", "region", "location_text", "lat", "lng"},
    "recursos": {"name", "unit_type", "call_sign", "region"},
    "tareas": {"title", "priority", "incidente"},
    "activos": {"asset_type", "name", "lat", "lng", "region"},
    "bomberos": {"direccion", "distrito", "lat", "lng", "tipo", "detalle", "estado"},
    "sutran": {"tipo_estado", "motivo", "evento", "afectacion", "nombre_carretera", "lat", "lng"},
    "sismos": {"magnitud", "profundidad", "referencia", "lat", "lng"},
    "cnat": {"magnitud", "profundidad", "referencia", "evaluacion", "lat", "lng"},
    "noticias": {"titulo", "descripcion"},
}
MODULOS_TAREA = (*MODULOS_ESCENARIO, "riesgo", "sitrep")

# acción: (tipo de tarea, campos obligatorios, campos opcionales) de su clave de respuesta
ACCIONES = {
    "crear_incidente": ("registro", {"tipo_incidente", "severidad", "region"}, {"_ubicacion"}),
    "importar_fuente": ("registro", {"origen"}, set()),
    "crear_tarea": ("registro", {"incidente", "prioridad"}, {"responsable"}),
    "generar_sitrep": ("registro", {"alcance"}, set()),
    "cambiar_severidad": ("actualizacion", {"incidente", "severidad"}, set()),
    "confirmar": ("actualizacion", {"incidente"}, set()),
    "descartar": ("actualizacion", {"incidente"}, set()),
    "cerrar": ("actualizacion", {"incidente"}, set()),
    "evaluar_riesgo": ("actualizacion", {"incidente"}, set()),
    "asignar_recurso": ("actualizacion", {"recurso", "incidente"}, set()),
    "completar_tarea": ("actualizacion", {"tarea"}, set()),
    "consulta": ("consulta", {"correcta"}, {"opciones"}),
}
# Campo de la clave que apunta a una semilla y módulos donde puede estar.
REFERENCIAS = {"origen": ("bomberos", "sutran", "sismos", "cnat"), "recurso": ("recursos",),
               "tarea": ("tareas",), "incidente": ("cop", "bomberos", "sutran", "sismos", "cnat")}


def errores_clave(accion: str, clave: dict) -> list[str]:
    """Problemas de una clave de respuesta (o criterio, o evidencia) para la acción indicada."""
    if accion not in ACCIONES:
        return [f"acción desconocida: {accion}"]
    _, obligatorios, opcionales = ACCIONES[accion]
    faltan, sobran = obligatorios - set(clave), set(clave) - obligatorios - opcionales
    errores = []
    if faltan:
        errores.append(f"{accion}: faltan {sorted(faltan)}")
    if sobran:
        errores.append(f"{accion}: campos no evaluables {sorted(sobran)}")
    if accion == "consulta" and "opciones" in clave and clave.get("correcta") not in clave["opciones"]:
        errores.append("la respuesta correcta no está entre las opciones")
    return errores


class TaskSpec(BaseModel):
    orden: int = Field(..., ge=1)
    tipo: Literal["registro", "actualizacion", "consulta"]
    perfil: Literal["operador", "oficial"]
    instruccion: str = Field(..., min_length=5, max_length=1000)
    # Registro y actualización: campos esperados en el objeto. Consulta: {"claves": [claves de semillas]}.
    clave_respuesta: dict[str, Any]
    # Ejercicio hecho en la plataforma: dónde se resuelve, qué acción se evalúa y cómo llegar (solo postest).
    modulo: str | None = None
    accion: str | None = None
    guia: str | None = Field(None, max_length=1000)

    @model_validator(mode="after")
    def _check_answer(self) -> "TaskSpec":
        if self.accion is not None:
            errores = errores_clave(self.accion, self.clave_respuesta)
            if self.accion in ACCIONES and ACCIONES[self.accion][0] != self.tipo:
                errores.append(f"la acción {self.accion} no corresponde a una tarea de {self.tipo}")
            if self.modulo not in MODULOS_TAREA:
                errores.append(f"módulo desconocido: {self.modulo}")
            if not self.guia:
                errores.append("falta la guía de uso de la plataforma")
            if errores:
                raise ValueError("; ".join(errores))
            return self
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
    modulo: str | None = None
    datos: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _check_datos(self) -> "SeedSpec":
        if self.modulo is None and self.datos is None:
            return self
        if self.modulo not in MODULOS_ESCENARIO:
            raise ValueError(f"módulo de escenario desconocido: {self.modulo}")
        faltan = MODULOS_ESCENARIO[self.modulo] - set(self.datos or {})
        if faltan:
            raise ValueError(f"{self.clave}: faltan datos para {self.modulo}: {sorted(faltan)}")
        return self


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
    evidencia: dict[str, Any] | None = None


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

        if any(t.accion for t in self.tareas):
            self._check_integrada()

        claves_semilla = {s.clave for s in self.semillas}
        for t in self.tareas:
            if t.accion:
                continue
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

    def _check_integrada(self) -> None:
        """Reglas de un ejercicio que se resuelve en los módulos de la plataforma."""
        errores = []
        if not all(t.accion for t in self.tareas):
            errores.append("todas las tareas deben declarar acción")
        consultas = sum(t.tipo == "consulta" for t in self.tareas)
        obtenida = {"registro_actualizacion": len(self.tareas) - consultas, "consulta": consultas,
                    "registros": len(self.registros_requeridos), "informaciones": len(self.informaciones_requeridas)}
        if obtenida != ESTRUCTURA:
            errores.append(f"estructura {obtenida}; se espera {ESTRUCTURA}")

        modulos = {s.clave: s.modulo for s in self.semillas}
        errores += [f"{c}: la semilla no indica módulo" for c, m in modulos.items() if m is None]
        for s in self.semillas:
            ref = (s.datos or {}).get("incidente")
            if ref is not None and modulos.get(ref) != "cop":
                errores.append(f"{s.clave}: el incidente {ref} no está en el COP")

        claves = [(f"tarea {t.orden}", t.accion, t.clave_respuesta) for t in self.tareas if t.accion]
        for clave, criterio in ([(r.clave, r.criterio) for r in self.registros_requeridos]
                                + [(i.clave, i.evidencia or {}) for i in self.informaciones_requeridas]):
            resto = {k: v for k, v in criterio.items() if k != "accion"}
            errores += [f"{clave}: {e}" for e in errores_clave(criterio.get("accion", ""), resto)]
            claves.append((clave, criterio.get("accion"), resto))
        for nombre, _, clave in claves:
            for campo, admitidos in REFERENCIAS.items():
                if campo in clave and modulos.get(clave[campo]) not in admitidos:
                    errores.append(f"{nombre}: {campo} {clave[campo]} no existe en el escenario")
        if errores:
            raise ValueError("; ".join(errores))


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
