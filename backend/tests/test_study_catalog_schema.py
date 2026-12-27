"""Esquema de las plantillas del estudio: archivos reales y reglas de validación (sin base de datos)."""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.study_catalog import ExerciseSpec, contenido_de_spec, faltantes

CATALOG = Path(__file__).resolve().parents[1] / "app" / "data" / "study_exercises"


def _load(codigo: str) -> dict:
    return json.loads((CATALOG / f"{codigo}.json").read_text(encoding="utf-8"))


def _spec(doc: dict) -> ExerciseSpec:
    return ExerciseSpec.model_validate(doc)


# ── archivos reales ──

def test_veinte_ejercicios_mas_versiones_nuevas():
    # E01..E20 en su versión 1, más las versiones posteriores de E01 y E02.
    nombres = sorted(p.stem for p in CATALOG.glob("E*.json"))
    assert nombres == sorted([f"E{n:02d}" for n in range(1, 21)] + ["E01_v2", "E01_v3", "E02_v2"])


@pytest.mark.parametrize("codigo", [f"E{n:02d}" for n in range(1, 21)])
def test_cada_archivo_valida(codigo):
    spec = _spec(_load(codigo))
    assert spec.codigo == codigo
    assert spec.estado == "borrador"


@pytest.mark.parametrize("codigo", ["E01", "E02"])
def test_ejemplos_completos_tienen_la_estructura_de_la_tesis(codigo):
    spec = _spec(_load(codigo))
    assert 4 <= len(spec.tareas) <= 6
    assert len(spec.registros_requeridos) == 4
    assert 3 <= len(spec.informaciones_requeridas) <= 4
    assert faltantes(spec.titulo, spec.escenario, len(spec.tareas),
                     len(spec.registros_requeridos), len(spec.informaciones_requeridas)) == []


def test_consultas_de_los_ejemplos_apuntan_a_semillas_existentes():
    for codigo in ("E01", "E02"):
        spec = _spec(_load(codigo))
        claves = {s.clave for s in spec.semillas}
        for t in spec.tareas:
            if t.tipo == "consulta":
                assert set(t.clave_respuesta["claves"]) <= claves


def test_contenido_canonico_es_estable_al_reordenar():
    doc = _load("E01")
    otro = copy.deepcopy(doc)
    otro["tareas"] = list(reversed(doc["tareas"]))
    otro["semillas"] = list(reversed(doc["semillas"]))
    assert contenido_de_spec(_spec(doc)) == contenido_de_spec(_spec(otro))


# ── reglas de rechazo ──

def _mutar(doc: dict, cambio) -> dict:
    d = copy.deepcopy(doc)
    cambio(d)
    return d


@pytest.mark.parametrize("cambio, fragmento", [
    (lambda d: d.update(codigo="E1"), "E01 a E99"),
    (lambda d: d["tareas"][0].update(tipo="analisis"), "tipo"),
    (lambda d: d["tareas"][0].update(perfil="jefe"), "perfil"),
    (lambda d: d["tareas"][0].update(clave_respuesta={}), "necesita clave_respuesta"),
    (lambda d: d["tareas"][0].update(clave_respuesta={"claves": ["E01-S02"]}), "solo una consulta"),
    (lambda d: d["tareas"][5].update(clave_respuesta={"claves": ["E01-S99"]}), "inexistentes"),
    (lambda d: d["tareas"][5].update(clave_respuesta={"claves": []}), "claves"),
    (lambda d: d["tareas"][5].update(clave_respuesta={"claves": ["E01-S02"], "x": 1}), "solo admite"),
    (lambda d: d["tareas"][1].update(orden=1), "se repite el orden"),
    (lambda d: d["semillas"][0].update(clave="E02-S01"), "E01-S01"),
    (lambda d: d["semillas"][1].update(clave="E01-S01"), "se repite la clave de semilla"),
    (lambda d: d["registros_requeridos"][0].update(criterio={}), "criterio"),
    (lambda d: d["informaciones_requeridas"][0].update(plazo_min=0), "plazo_min"),
    (lambda d: d["informaciones_requeridas"][0].update(plazo_min=2000), "plazo_min"),
    (lambda d: d["semillas"][0].update(tipo="rumor"), "tipo"),
])
def test_rechaza_archivos_invalidos(cambio, fragmento):
    doc = _mutar(_load("E01"), cambio)
    with pytest.raises(ValidationError) as info:
        _spec(doc)
    assert fragmento in str(info.value)


def test_revisado_exige_plantilla_completa():
    doc = _mutar(_load("E03"), lambda d: d.update(estado="revisado", escenario=""))
    with pytest.raises(ValidationError) as info:
        _spec(doc)
    assert "debe estar completa" in str(info.value)


def test_no_se_puede_declarar_congelado_desde_un_archivo():
    doc = _mutar(_load("E01"), lambda d: d.update(estado="congelado"))
    with pytest.raises(ValidationError):
        _spec(doc)


def test_faltantes_lista_cada_carencia():
    assert faltantes("", "", 0, 0, 0) == [
        "falta el título", "falta el escenario", "no hay tareas",
        "no hay registros requeridos", "no hay información requerida",
    ]


# ── ejercicios hechos en la plataforma ──

@pytest.fixture
def integrado():
    return _load("E01_v3")


def test_un_ejercicio_de_la_plataforma_valida(integrado):
    assert _spec(integrado).tareas[0].accion == "importar_fuente"


@pytest.mark.parametrize("cambio, mensaje", [
    (lambda d: d["tareas"].pop(), "estructura"),
    (lambda d: d["tareas"][0].update(accion=None, clave_respuesta={"x": 1}), "todas las tareas"),
    (lambda d: d["tareas"][0].update(guia=None), "falta la guía"),
    (lambda d: d["tareas"][0].update(accion="volar"), "acción desconocida"),
    (lambda d: d["tareas"][0]["clave_respuesta"].update(origen="E01-S99"), "no existe en el escenario"),
    (lambda d: d["tareas"][3]["clave_respuesta"].update(recurso="E01-S01"), "no existe en el escenario"),
    (lambda d: d["tareas"][5]["clave_respuesta"].update(correcta="Otro"), "no está entre las opciones"),
    (lambda d: d["semillas"][0]["datos"].pop("lat"), "faltan datos"),
    (lambda d: d["informaciones_requeridas"][0].update(evidencia=None), "acción desconocida"),
])
def test_un_ejercicio_de_la_plataforma_mal_armado_se_rechaza(integrado, cambio, mensaje):
    cambio(integrado)
    with pytest.raises(ValidationError, match=mensaje):
        _spec(integrado)


# ── contenido de los veinte ejercicios vigentes ──

VIGENTES = ["E01_v3", "E02_v2"] + [f"E{n:02d}" for n in range(3, 21)]


@pytest.mark.parametrize("codigo", VIGENTES)
def test_contenido_que_el_operador_puede_ver_y_ubicar(codigo):
    doc = _load(codigo)
    spec = _spec(doc)
    assert spec.escenario and spec.tareas[0].accion
    cop = [s for s in spec.semillas if s.modulo == "cop"]
    # Recursos recorta los títulos a 40 caracteres en su lista de incidentes.
    assert [s.datos["title"] for s in cop if len(s.datos["title"]) > 40] == []
    nombres = [s.datos.get("title") or s.datos.get("name") or s.datos.get("titulo") for s in spec.semillas
               if s.modulo in ("cop", "recursos", "tareas", "noticias")]
    assert len(nombres) == len(set(nombres))
    # Todos los puntos están en el Perú o frente a su costa, y los del COP no quedan encimados (1 km).
    puntos = [(s.datos["lat"], s.datos["lng"]) for s in spec.semillas if "lat" in s.datos]
    puntos_cop = [(s.datos["lat"], s.datos["lng"]) for s in cop]
    for t in spec.tareas:
        if t.accion == "crear_incidente":
            u = t.clave_respuesta["_ubicacion"]
            puntos_cop.append((u["lat"], u["lng"]))
            assert any(f"{u['lat']:.4f}, {u['lng']:.4f}" in s.contenido for s in spec.semillas if s.modulo == "noticias")
        if t.accion == "importar_fuente":
            puntos_cop.append(next((s.datos["lat"], s.datos["lng"]) for s in spec.semillas
                                   if s.clave == t.clave_respuesta["origen"]))
    assert all(-18.5 <= lat <= 0 and -82 <= lng <= -68.6 for lat, lng in puntos + puntos_cop)
    for i, (a, b) in enumerate(puntos_cop):
        for c, d in puntos_cop[i + 1:]:
            assert ((a - c) ** 2 + (b - d) ** 2) ** 0.5 * 111 > 1, (codigo, a, b, c, d)


@pytest.mark.parametrize("codigo", VIGENTES)
def test_evaluar_riesgo_no_altera_otras_respuestas(codigo):
    """Evaluar el riesgo cambia severidad y puntaje: ese incidente no puede pedir otra severidad."""
    tareas = _spec(_load(codigo)).tareas
    evaluados = {t.clave_respuesta["incidente"] for t in tareas if t.accion == "evaluar_riesgo"}
    assert not evaluados & {t.clave_respuesta["incidente"] for t in tareas if t.accion == "cambiar_severidad"}
    if evaluados:
        assert not any(t.accion == "consulta" and "riesgo" in t.instruccion for t in tareas)
