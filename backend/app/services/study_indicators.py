"""Cálculo de los cuatro indicadores de la tesis (plan, sección 1.4).

Unidad de análisis: el ejercicio y la fase (cálculo agregado sobre todas las sesiones cerradas).

- D1. Tiempo promedio de registro y actualización (min) = Σ duración / N.º de tareas correctas.
- D2. Porcentaje de información integrada (%) = integrados / requeridos × 100.
- D3. Tiempo promedio de consulta y recuperación (min) = Σ duración / N.º de consultas correctas.
- D4. Porcentaje de información disponible oportunamente (%) = a tiempo / requeridas × 100.

Reglas:
- Solo cuentan las tareas correctas en D1 y D3; las incorrectas y las incompletas se reportan aparte.
- La duración se calcula a partir de los segundos exactos guardados (duracion_seg).
- Una información sin minuto disponible cuenta en el denominador de D4, nunca en el numerador.
- Denominador 0 → None (se muestra «—»), nunca 0.
- Precisión completa durante el cálculo; el redondeo a 2 decimales (ROUND_HALF_UP, como Excel)
  ocurre solo al guardar y al mostrar. No se usa float ni round().

Las funciones son puras: no dependen de la base de datos.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable, Optional

REGISTRO_TIPOS = frozenset({"registro", "actualizacion"})
CONSULTA_TIPOS = frozenset({"consulta"})
FASES = ("pretest", "postest")
INDICADORES = ("registro_min", "integracion_pct", "consulta_min", "disponibilidad_pct")
DOS_DECIMALES = Decimal("0.01")
SESENTA = Decimal(60)
CIEN = Decimal(100)


@dataclass(frozen=True)
class TareaDatos:
    tipo: str
    estado: str                 # completada | incompleta | ...
    correcta: Optional[bool]
    duracion_seg: Optional[int]


@dataclass(frozen=True)
class RegistroDatos:
    integrado: Optional[bool]


@dataclass(frozen=True)
class InfoDatos:
    a_tiempo: Optional[bool]


@dataclass(frozen=True)
class Indicadores:
    registro_min: Optional[Decimal]
    integracion_pct: Optional[Decimal]
    consulta_min: Optional[Decimal]
    disponibilidad_pct: Optional[Decimal]
    n_tareas_registro_correctas: int
    n_consultas_correctas: int
    n_tareas_incorrectas: int
    n_tareas_incompletas: int
    n_registros_requeridos: int
    n_registros_integrados: int
    n_informaciones: int
    n_informaciones_a_tiempo: int


def redondear(valor: Optional[Decimal]) -> Optional[Decimal]:
    """Redondeo a 2 decimales, ROUND_HALF_UP. Se aplica solo al guardar y al mostrar."""
    if valor is None:
        return None
    return Decimal(valor).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


def _promedio_minutos(tareas: list[TareaDatos], tipos: frozenset) -> tuple[Optional[Decimal], int]:
    correctas = [t for t in tareas if t.tipo in tipos and t.correcta is True and t.duracion_seg is not None]
    if not correctas:
        return None, 0
    total_seg = sum(Decimal(t.duracion_seg) for t in correctas)
    return total_seg / SESENTA / Decimal(len(correctas)), len(correctas)


def calcular(tareas: Iterable[TareaDatos], registros: Iterable[RegistroDatos],
             informaciones: Iterable[InfoDatos]) -> Indicadores:
    tareas = list(tareas)
    registros = list(registros)
    informaciones = list(informaciones)

    registro_min, n_reg = _promedio_minutos(tareas, REGISTRO_TIPOS)
    consulta_min, n_cons = _promedio_minutos(tareas, CONSULTA_TIPOS)

    integrados = sum(1 for r in registros if r.integrado is True)
    integracion = Decimal(integrados) / Decimal(len(registros)) * CIEN if registros else None

    a_tiempo = sum(1 for i in informaciones if i.a_tiempo is True)
    disponibilidad = Decimal(a_tiempo) / Decimal(len(informaciones)) * CIEN if informaciones else None

    return Indicadores(
        registro_min=registro_min,
        integracion_pct=integracion,
        consulta_min=consulta_min,
        disponibilidad_pct=disponibilidad,
        n_tareas_registro_correctas=n_reg,
        n_consultas_correctas=n_cons,
        n_tareas_incorrectas=sum(1 for t in tareas if t.correcta is False),
        n_tareas_incompletas=sum(1 for t in tareas if t.estado == "incompleta"),
        n_registros_requeridos=len(registros),
        n_registros_integrados=integrados,
        n_informaciones=len(informaciones),
        n_informaciones_a_tiempo=a_tiempo,
    )


def variacion_pct(pretest: Optional[Decimal], postest: Optional[Decimal]) -> Optional[Decimal]:
    """(postest − pretest) / pretest × 100, redondeado a 2 decimales. None si falta un valor o el pretest es 0."""
    if pretest is None or postest is None or pretest == 0:
        return None
    return redondear((Decimal(postest) - Decimal(pretest)) / Decimal(pretest) * CIEN)


def promedio_guardado(valores: Iterable[Optional[Decimal]]) -> Optional[Decimal]:
    """Promedio simple de valores ya redondeados, ignorando los None. Redondeado a 2 decimales."""
    vals = [Decimal(v) for v in valores if v is not None]
    if not vals:
        return None
    return redondear(sum(vals) / Decimal(len(vals)))


def resumen(por_fase: dict[str, list[dict]]) -> dict:
    """Promedio de cada indicador por fase (sobre ejercicios ya guardados) y variación entre fases."""
    salida: dict = {}
    for clave in INDICADORES:
        pre = promedio_guardado(r.get(clave) for r in por_fase.get("pretest", []))
        post = promedio_guardado(r.get(clave) for r in por_fase.get("postest", []))
        salida[clave] = {"pretest": pre, "postest": post, "variacion_pct": variacion_pct(pre, post)}
    salida["n_ejercicios"] = {f: sum(1 for r in por_fase.get(f, []) if r.get("n_sesiones", 0) > 0) for f in FASES}
    return salida
