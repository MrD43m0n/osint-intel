"""Evaluación automática del estudio: reglas puras (sin base de datos)."""
from datetime import datetime

import pytest

from app.services.study_evaluation import comparar_campo, evaluar_tarea, normalizar

T0 = datetime(2026, 12, 1, 9, 0, 0)


@pytest.mark.parametrize("entrada, esperado", [
    ("Región Simulada Norte", "region simulada norte"),
    ("  Corte   de   VÍA  ", "corte de via"),
    ("Incendio", "incendio"),
    (None, ""),
])
def test_normalizacion(entrada, esperado):
    assert normalizar(entrada) == esperado


def test_texto_coincide_sin_tildes_ni_mayusculas():
    c = comparar_campo("region", "Región Simulada Norte", "REGION  simulada norte")
    assert c["coincide"] is True


def test_texto_distinto_no_coincide():
    assert comparar_campo("severidad", "alto", "medio")["coincide"] is False


def test_numero_sin_tolerancia_debe_ser_exacto():
    assert comparar_campo("nivel", 3, 3)["coincide"] is True
    assert comparar_campo("nivel", 3, 4)["coincide"] is False


def test_numero_con_tolerancia_configurada():
    assert comparar_campo("nivel", 3, 3.4, {"nivel": 0.5})["coincide"] is True
    assert comparar_campo("nivel", 3, 3.6, {"nivel": 0.5})["coincide"] is False


def test_numero_sin_valor_obtenido_no_coincide():
    assert comparar_campo("nivel", 3, None)["coincide"] is False


def test_consulta_exige_exactamente_las_claves_esperadas():
    clave = {"claves": ["E01-S02", "E01-S04"]}
    ok = evaluar_tarea(None, "consulta", T0, T0, clave, [" e01-s04 ", "E01-S02"])
    assert ok[0] == "correcta" and ok[1] is True
    falta = evaluar_tarea(None, "consulta", T0, T0, clave, ["E01-S02"])
    assert falta[0] == "incorrecta" and falta[1] is False
    sobra = evaluar_tarea(None, "consulta", T0, T0, clave, ["E01-S02", "E01-S04", "E01-S05"])
    assert sobra[0] == "incorrecta"


def test_consulta_sin_seleccion_es_incorrecta():
    evaluacion, correcta, detalle = evaluar_tarea(None, "consulta", T0, T0, {"claves": ["E01-S02"]}, [])
    assert evaluacion == "incorrecta" and correcta is False
    assert detalle["obtenido"] == []


def test_tipo_sin_evaluacion_queda_sin_evaluar():
    evaluacion, correcta, detalle = evaluar_tarea(None, "otro", T0, T0, {}, [])
    assert evaluacion == "sin_evaluar" and correcta is None
    assert "no tiene evaluación automática" in detalle["motivo"]


@pytest.mark.parametrize("texto, correcta, esperado", [
    ("4,6", 4.6, True), ("4.6", 4.6, True), (" 60 ", 60, True),
    ("2900", 2900, True), ("2,900", 2900, True), ("2.900", 2900, True), ("2 900", 2900, True),
    ("2.9", 2900, False), ("4,7", 4.6, False), ("sesenta", 60, False), ("", 60, False),
])
def test_respuesta_numerica_escrita_a_mano(texto, correcta, esperado):
    from app.services.study_actions import evaluar_respuesta
    assert evaluar_respuesta({"correcta": correcta}, texto)[0] is esperado
