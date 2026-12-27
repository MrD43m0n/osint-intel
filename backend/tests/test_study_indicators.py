"""Fórmulas de los indicadores (plan, sección 1.4 y ejemplo 1.6). Funciones puras, sin base de datos."""
from decimal import Decimal

import pytest

from app.services.study_indicators import (
    InfoDatos, RegistroDatos, TareaDatos, calcular, redondear, resumen, variacion_pct,
)


def T(tipo, minutos, correcta=True, estado="completada"):
    return TareaDatos(tipo=tipo, estado=estado, correcta=correcta,
                      duracion_seg=None if minutos is None else int(round(minutos * 60)))


# Ejemplo 1.6: E01, pretest, dos sesiones (P01 y P02).
P01 = [T("registro", 30), T("actualizacion", 20), T("registro", 48, correcta=False), T("consulta", 10)]
P02 = [T("registro", 25.5), T("consulta", 20), T("consulta", 30, correcta=False)]


def _e01_pretest():
    tareas = P01 + P02
    registros = [RegistroDatos(True)] * 3 + [RegistroDatos(False)] + [RegistroDatos(True)] * 2 + [RegistroDatos(False)] * 2
    infos = [InfoDatos(True), InfoDatos(True), InfoDatos(False), InfoDatos(False)]
    return calcular(tareas, registros, infos)


def test_ejemplo_del_plan_d1_agregado_es_25_17():
    assert redondear(_e01_pretest().registro_min) == Decimal("25.17")


def test_ejemplo_del_plan_d3_es_15_00():
    assert redondear(_e01_pretest().consulta_min) == Decimal("15.00")


def test_ejemplo_del_plan_d2_es_62_50():
    assert redondear(_e01_pretest().integracion_pct) == Decimal("62.50")


def test_ejemplo_del_plan_d4_es_50_00():
    assert redondear(_e01_pretest().disponibilidad_pct) == Decimal("50.00")


def test_ejemplo_del_plan_cuentas_auxiliares():
    v = _e01_pretest()
    assert v.n_tareas_registro_correctas == 3
    assert v.n_consultas_correctas == 2
    assert v.n_tareas_incorrectas == 2
    assert v.n_registros_integrados == 5 and v.n_registros_requeridos == 8


def test_agregado_no_es_promedio_de_promedios():
    # P01 promedia 25,00 y P02 promedia 25,50: el promedio de promedios daría 25,25, no 25,17.
    promedio_de_promedios = (Decimal("25") + Decimal("25.5")) / 2
    assert redondear(_e01_pretest().registro_min) != redondear(promedio_de_promedios)


def test_variacion_del_ejemplo_del_plan_es_menos_60_27():
    # Postest con D1 = 10,00 min frente al pretest de 25,17.
    assert variacion_pct(Decimal("25.17"), Decimal("10.00")) == Decimal("-60.27")


def test_la_tarea_incorrecta_no_entra_en_d1_ni_d3():
    v = calcular([T("registro", 100, correcta=False), T("consulta", 100, correcta=False)], [], [])
    assert v.registro_min is None and v.consulta_min is None


def test_la_tarea_incompleta_no_entra_en_d1():
    v = calcular([T("registro", None, correcta=None, estado="incompleta")], [], [])
    assert v.registro_min is None and v.n_tareas_incompletas == 1


def test_denominador_cero_da_none_nunca_cero():
    v = calcular([], [], [])
    assert v.registro_min is None and v.consulta_min is None
    assert v.integracion_pct is None and v.disponibilidad_pct is None


def test_informacion_sin_minuto_cuenta_en_denominador_no_en_numerador():
    v = calcular([], [], [InfoDatos(None), InfoDatos(True)])
    assert v.n_informaciones == 2 and v.n_informaciones_a_tiempo == 1
    assert redondear(v.disponibilidad_pct) == Decimal("50.00")


@pytest.mark.parametrize("valor, esperado", [
    (Decimal("2.345"), Decimal("2.35")),   # ROUND_HALF_UP
    (Decimal("0.125"), Decimal("0.13")),
    (Decimal("25.1666666"), Decimal("25.17")),
    (None, None),
])
def test_redondeo_half_up_con_decimal(valor, esperado):
    assert redondear(valor) == esperado


def test_variacion_nula_si_pretest_es_cero_o_falta():
    assert variacion_pct(Decimal("0"), Decimal("5")) is None
    assert variacion_pct(None, Decimal("5")) is None
    assert variacion_pct(Decimal("5"), None) is None


def test_resumen_promedia_valores_guardados_e_ignora_nulos():
    datos = {
        "pretest": [{"registro_min": Decimal("20.00"), "integracion_pct": None, "consulta_min": Decimal("10.00"),
                     "disponibilidad_pct": Decimal("50.00"), "n_sesiones": 2},
                    {"registro_min": Decimal("30.00"), "integracion_pct": Decimal("60.00"), "consulta_min": None,
                     "disponibilidad_pct": Decimal("50.00"), "n_sesiones": 1}],
        "postest": [{"registro_min": Decimal("10.00"), "integracion_pct": Decimal("90.00"), "consulta_min": Decimal("5.00"),
                     "disponibilidad_pct": Decimal("100.00"), "n_sesiones": 1}],
    }
    r = resumen(datos)
    assert r["registro_min"] == {"pretest": Decimal("25.00"), "postest": Decimal("10.00"),
                                 "variacion_pct": Decimal("-60.00")}
    assert r["integracion_pct"]["pretest"] == Decimal("60.00")  # solo un valor con dato
    assert r["n_ejercicios"] == {"pretest": 2, "postest": 1}
