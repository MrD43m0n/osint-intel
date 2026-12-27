"""Evaluación automática del estudio (plan, sección 4.5).

Cada resultado guarda en `detalle` el valor esperado, el obtenido y si coincide, de modo que el
observador pueda auditarlo. Reglas:

- Registro: correcta si algún objeto del repositorio, creado dentro de la ventana de la tarea,
  cumple todos los campos de `clave_respuesta`.
- Actualización: igual, pero el objeto debe haberse actualizado dentro de la ventana.
- Consulta: correcta si los IDs de semilla seleccionados son exactamente los esperados.
- Integración de F-02 (al cerrar): un registro requerido queda integrado si exactamente un objeto
  de la sesión cumple su criterio. Cero coincidencias o más de una (duplicado) lo dejan sin integrar.

Normalización: minúsculas, sin tildes, espacios recortados y espacios múltiples reducidos a uno.
Números: tolerancia por campo en `clave_respuesta["_tolerancias"]`; por defecto, 0.
Coordenadas: sin uso en E01 ni E02; cuando haga falta se añadirá con tolerancia en metros.
"""
import unicodedata
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.cop import Incident

# Campos del criterio y su columna en el repositorio. Cualquier otro campo no es evaluable.
CAMPOS_INCIDENTE = {"tipo_incidente": "incident_type", "region": "region", "severidad": "severity"}
TOLERANCIA_DEFECTO = 0.0


def normalizar(valor) -> str:
    if valor is None:
        return ""
    texto = unicodedata.normalize("NFD", str(valor))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.lower().split())


def _es_numero(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def comparar_campo(campo: str, esperado, obtenido, tolerancias: dict | None = None) -> dict:
    tolerancias = tolerancias or {}
    if _es_numero(esperado):
        try:
            tol = float(tolerancias.get(campo, TOLERANCIA_DEFECTO))
            coincide = obtenido is not None and abs(float(obtenido) - float(esperado)) <= tol
        except (TypeError, ValueError):
            coincide = False
    else:
        coincide = normalizar(obtenido) == normalizar(esperado)
    return {"campo": campo, "esperado": esperado, "obtenido": obtenido, "coincide": bool(coincide)}


def _campos(criterio: dict) -> dict:
    """Quita las claves internas (las que empiezan con «_», como «_tolerancias»)."""
    return {k: v for k, v in criterio.items() if not str(k).startswith("_")}


def _comparar_objeto(inc: Incident | None, campos: dict, tolerancias: dict) -> list[dict]:
    resultado = []
    for campo, esperado in campos.items():
        if campo not in CAMPOS_INCIDENTE:
            resultado.append({"campo": campo, "esperado": esperado, "obtenido": None,
                              "coincide": False, "nota": "campo no evaluable"})
            continue
        obtenido = getattr(inc, CAMPOS_INCIDENTE[campo]) if inc is not None else None
        resultado.append(comparar_campo(campo, esperado, obtenido, tolerancias))
    return resultado


def _objetos(db: Session, artefactos: list) -> dict[uuid.UUID, Incident]:
    ids = []
    for a in artefactos:
        try:
            ids.append(uuid.UUID(str(a)))
        except ValueError:
            continue
    if not ids:
        return {}
    return {r.id: r for r in db.query(Incident).filter(Incident.id.in_(ids)).all()}


def _buscar(objetos: dict, artefacto) -> Incident | None:
    try:
        return objetos.get(uuid.UUID(str(artefacto)))
    except ValueError:
        return None


def _evaluar_consulta(clave: dict, artefactos: list) -> tuple[str, bool, dict]:
    esperadas = sorted(str(c).strip().upper() for c in clave.get("claves", []))
    obtenidas = sorted({str(a).strip().upper() for a in artefactos if str(a).strip()})
    coincide = esperadas == obtenidas
    detalle = {"modo": "consulta", "esperado": esperadas, "obtenido": obtenidas, "coincide": coincide,
               "nota": "los artefactos de una consulta son las claves de semilla seleccionadas"}
    return ("correcta" if coincide else "incorrecta"), coincide, detalle


def _evaluar_objeto(db: Session, tipo: str, inicio: datetime, fin: datetime, clave: dict,
                    artefactos: list) -> tuple[str, bool, dict]:
    campos = _campos(clave)
    tolerancias = clave.get("_tolerancias", {}) or {}
    objetos = _objetos(db, artefactos)
    candidatos = []
    for a in artefactos:
        inc = _buscar(objetos, a)
        fecha = None
        if inc is not None:
            fecha = inc.created_at if tipo == "registro" else inc.updated_at
        en_ventana = fecha is not None and inicio <= fecha <= fin
        comparaciones = _comparar_objeto(inc, campos, tolerancias)
        cumple = inc is not None and en_ventana and all(c["coincide"] for c in comparaciones)
        candidatos.append({"artefacto": str(a), "encontrado": inc is not None, "en_ventana": en_ventana,
                           "campos": comparaciones, "coincide": cumple})
    correcta = any(c["coincide"] for c in candidatos)
    detalle = {"modo": tipo, "ventana": "creado" if tipo == "registro" else "actualizado",
               "esperado": campos, "artefactos": candidatos}
    if not artefactos:
        detalle["nota"] = "sin artefactos"
    return ("correcta" if correcta else "incorrecta"), correcta, detalle


def evaluar_tarea(db: Session, tipo: str, inicio: datetime, fin: datetime, clave: dict,
                  artefactos: list) -> tuple[str, bool | None, dict]:
    """Devuelve (evaluacion_auto, correcta, detalle) para una tarea finalizada."""
    if tipo == "consulta":
        return _evaluar_consulta(clave, artefactos)
    if tipo in ("registro", "actualizacion"):
        return _evaluar_objeto(db, tipo, inicio, fin, clave, artefactos)
    return "sin_evaluar", None, {"motivo": f"el tipo {tipo} no tiene evaluación automática"}


def evaluar_integracion(db: Session, sesion, hasta: datetime) -> None:
    """Marca integrado_auto y detalle de cada registro de F-02 de la sesión."""
    artefactos = [a for f in sesion.tareas for a in (f.artefactos or [])]
    objetos = _objetos(db, artefactos)
    creados = [o for o in objetos.values() if sesion.inicio <= o.created_at <= hasta]
    for fila in sesion.registros:
        criterio = _campos(fila.registro_plantilla.criterio or {})
        coincidencias = [str(o.id) for o in creados
                         if all(c["coincide"] for c in _comparar_objeto(o, criterio, {}))]
        integrado = len(coincidencias) == 1
        fila.integrado_auto = integrado
        fila.detalle = {
            "criterio": criterio,
            "coincidencias": coincidencias,
            "nota": ("integrado" if integrado else
                     "duplicado: más de un objeto cumple el criterio" if len(coincidencias) > 1 else
                     "ningún objeto de la sesión cumple el criterio"),
        }
