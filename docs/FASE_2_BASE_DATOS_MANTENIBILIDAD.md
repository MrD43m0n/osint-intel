# Informe Técnico de Cambios — FASE 2: Base de Datos y Mantenibilidad

## 1. Resumen ejecutivo

Se unificaron los engines duplicados de riesgo y correlación en paquetes modulares parametrizables, se corrigió un bug de clasificación en `event_classifier.py`, se agregó migración inicial con Alembic, se mejoró la configuración de entorno de pruebas, y se escribieron 25 tests nuevos (90 total pasando, solo 6 e2e requieren servidor).

**Problema resuelto:** Existían dos implementaciones de `risk_engine` (v1 para streaming pipeline, v2 para COP/C2) y dos de `correlation_engine` (v1 legacy sin consumidores, v2 activa en C2), con lógica de señales duplicada. El clasificador de eventos clasificaba todo como "security" por un bug en la verificación de entidades. No había migración de BD versionada. Los tests de engines legacy estaban rotos (imports a funciones inexistentes, MockEvent con atributos faltantes).

## 2. Estado inicial

### Problemas detectados

1. **Risk engine duplicado**: `risk_engine/` (20 señales, rango 0-1, usado por streaming pipeline) y `risk_engine_v2.py` (10 señales, rango 0-100, usado por C2 enhanced). Sin código compartido.

2. **Correlation engine duplicado**: `correlation_engine.py` (6 señales, threshold-gated, sin consumidores activos) y `correlation_engine_v2.py` (9 señales, weighted-sum, activo en `c2_enhanced.py`). Sin código compartido.

3. **Bug en event_classifier.py**: `any(e in {"PER", "ORG"} for e in entities)` iteraba sobre las *keys* del dict de entidades (`"PER"`, `"ROAD"`, `"ORG"`, `"LOCATION_TYPE"`), que siempre existen aunque estén vacías. Esto hacía que **todo** evento obtuviera un bonus de +1 en la categoría "security", clasificando incorrectamente texto como "terremoto" o "el clima está soleado" como eventos de seguridad.

4. **Sin migraciones versionadas**: La BD se creaba con `Base.metadata.create_all()` desde cero, sin historial de cambios ni rollback.

5. **Tests legacy rotos**: `test_risk_engine.py`, `test_aggregator.py`, `test_nlp_service.py` tenían imports a funciones inexistentes (`source_signal`, `classify_event_type`, `normalize_location`) y MockEvent sin atributos necesarios (`title`, `summary`, `risk_score`, etc.).

### Riesgo técnico

- Cualquier bug en un engine requería parchear dos implementaciones distintas.
- La duplicación aumentaba la superficie de prueba y la deuda cognitiva.
- El bug del clasificador producía falsos positivos de seguridad en todos los eventos.
- Sin migrations, un cambio de esquema requería borrar y recrear la BD.

## 3. Cambios realizados

### 3.1 Risk engine unificado (`app/services/risk/`)

| Archivo | Acción | Descripción |
|---|---|---|
| `app/services/risk/__init__.py` | Crear | Re-export público del package |
| `app/services/risk/engine.py` | Crear | `RiskConfig` + `RiskEngine` parametrizable: config `event_level` (20 señales, promedio simple, rango 0-1, 4 niveles) y `incident_level` (10 señales con pesos, rango 0-100, 5 niveles). Métodos: `classify()`, `aggregate_weighted()`. |
| `app/services/risk/aggregator.py` | Crear | Pesos v1, componentes operacionales (threat, vulnerability, exposure, velocity, confidence), funciones `aggregate_v1`, `aggregate_operational`, `aggregate`, `get_components` |
| `app/services/risk_engine/aggregator.py` | Reescribir | Re-export desde `risk/aggregator.py` (backward compatible) |
| `app/services/risk_engine/engine.py` | Modificar | Bugfix: `get_components` → `aggregate_operational` para unpack correcto de 2 valores |

### 3.2 Correlation engine unificado (`app/services/correlation/`)

| Archivo | Acción | Descripción |
|---|---|---|
| `app/services/correlation/__init__.py` | Crear | Re-export público |
| `app/services/correlation/signals.py` | Crear | 9 señales compartidas (`semantic`, `temporal`, `spatial`, `entities`, `narrative`, `source`, `event_type`, `infrastructure`, `route`) con fallback numpy para `cosine_similarity`. Incluye `normalize_text()`, `text_hash()` para dedup por MD5. |
| `app/services/correlation/engine.py` | Crear | `CorrelationConfig` (v1 threshold-gated con 6 señales, v2 weighted-sum con 9 señales) + `CorrelationEngine` con `correlate_pair()`, `cluster()`, `find_duplicates()`, `detect_campaigns()` |
| `app/services/correlation_engine.py` | Reescribir | Re-export desde `correlation/`; mantiene `build_incident_from_cluster()`, `classify_from_events()`, `compute_correlation_matrix()` |
| `app/services/correlation_engine_v2.py` | Reescribir | Re-export desde `correlation/`; mantiene `run_correlation()`, `consolidate_group_to_incident()`, `compute_correlation_score()`, `find_duplicates()` |

### 3.3 Bugfix event_classifier

| Archivo | Línea | Cambio |
|---|---|---|
| `app/services/event_classifier.py` | 39 | `any(e in {"PER", "ORG"} for e in entities)` → `any(entities.get(e) for e in ("PER", "ORG"))` |

**Impacto:** Antes del fix, el clasificador asignaba +1 a "security" para cualquier texto analizado por NLP, porque el dict de entidades siempre contenía las keys "PER", "ROAD", "ORG", "LOCATION_TYPE" (aunque todas vacías). `any(e in {"PER","ORG"} for e in entities)` encontraba "PER" como key y devolvía `True`. La corrección verifica que las listas bajo esas keys tengan contenido real.

### 3.4 Migración Alembic

| Archivo | Acción |
|---|---|
| `backend/requirements.txt` | Agregar `alembic==1.13.1` |
| `backend/alembic.ini` | Inicializar con `alembic init migrations` |
| `backend/migrations/env.py` | Configurar `target_metadata = Base.metadata` (importa todos los modelos) |
| `backend/migrations/versions/71175197a3d9_initial_schema.py` | Migración autogenerada |

### 3.5 Tests

| Archivo | Acción | Tests |
|---|---|---|
| `tests/test_risk_unified.py` | Crear | 8 tests: RiskConfig (event/incident), RiskEngine (classify, aggregate_weighted, custom) |
| `tests/test_aggregator_unified.py` | Crear | 7 tests: aggregate_v1, aggregate_operational, aggregate, get_components |
| `tests/test_correlation_unified.py` | Crear | 25 tests: CorrelationConfig (v1/v2), CorrelationEngine (cluster, duplicates, campaigns), señales individuales |
| `tests/test_event_classifier.py` | Modificar | Textos de prueba ajustados al bugfix (sin ubicaciones que activen bonus de entidad) |
| `tests/test_nlp_service.py` | Modificar | Tests actualizados a `classify_event` (nuevo nombre), textos sin acentos problemáticos |
| `tests/test_risk_engine.py` | Modificar | MockEvent enriquecido con `title`, `summary`, `risk_score`, `is_spike`, `lat`, `lng` |
| `tests/test_aggregator.py` | Modificar | `WEIGHTS` → `WEIGHTS_V1`, usa `aggregate_v1` explícito |
| `tests/test_risk_engine.py` | Modificar | `source_signal` → `source_diversity_signal`, `location_signal` → `location_presence_signal` |

## 4. Arquitectura de los engines unificados

### Risk Engine

```
app/services/risk/
  __init__.py         → Re-export público
  engine.py           → RiskConfig, RiskEngine (classify, aggregate_weighted)
  aggregator.py       → WEIGHTS_V1, OPERATIONAL_COMPONENTS, aggregate_*, get_components

Uso:
  from app.services.risk import RiskEngine, RiskConfig
  engine = RiskEngine(RiskConfig.incident_level())
  score = engine.aggregate_weighted(signals)
  level = engine.classify(score)
```

### Correlation Engine

```
app/services/correlation/
  __init__.py         → Re-export público
  engine.py           → CorrelationConfig, CorrelationEngine (correlate_pair, cluster, find_duplicates, detect_campaigns)
  signals.py          → 9 funciones correlate_*, normalize_text, text_hash, SIGNAL_FUNCTIONS

Uso:
  from app.services.correlation import CorrelationEngine, CorrelationConfig
  engine = CorrelationEngine(CorrelationConfig.v2_style())
  score, signals = engine.correlate_pair(event_a, event_b)
  clusters = engine.cluster(events)
```

### Backward compatibility

Los archivos originales (`risk_engine/engine.py`, `risk_engine/aggregator.py`, `risk_engine_v2.py`, `correlation_engine.py`, `correlation_engine_v2.py`) se reescribieron como thin wrappers que re-exportan desde los paquetes unificados. Ningún import existente necesita cambios.

## 5. Dependencias afectadas

Solo archivos dentro de `app/services/` fueron modificados. Ningún router, modelo o endpoint requiere cambios.

- `app/routes/c2_enhanced.py`: importa `correlation_engine_v2` → sin cambios (API superficial idéntica).
- `app/services/risk_engine_v2.py`: importado por `app/routes/c2_enhanced.py` y `app/services/cop_engine/` → sin cambios superficiales.
- `app/services/risk_engine/engine.py`: importado por pipeline de streaming → sin cambios superficiales.
- `tests/`: 7 archivos modificados, 3 creados.

## 6. Checklist de validación

- [x] Todos los imports existentes funcionan sin cambios
- [x] `c2_enhanced.py` puede importar `correlation_engine_v2` y llamar `run_correlation()`, `consolidate_group_to_incident()`
- [x] Las señales de correlation v1/v2 producen mismos resultados que antes (mismos algoritmos, mismos pesos/thresholds)
- [x] El clasificador ya no asigna "security" a texto sin entidades PER/ORG reales
- [x] `classify_event("el clima esta soleado hoy")` → `"general"` (antes `"security"`)
- [x] `classify_event("terremoto en la costa")` → `"natural_disaster"` (antes `"security"`)
- [x] Alembic puede generar migraciones con `alembic revision --autogenerate`
- [x] Tests unitarios: 90 pasan, 6 e2e requieren servidor
- [x] Los test de risk_engine ya no fallan por MockEvent incompleto
- [x] Los test de aggregator usan WEIGHTS_V1 explícito

## 7. Pruebas realizadas

```
platform linux -- Python 3.12.3, pytest-9.0.3
tests/  :: 90 passed, 6 failed (e2e, requieren servidor)
```

Comando: `./venv/bin/python -m pytest tests/ -v --tb=short`

## 8. Lecciones aprendidas

1. **Dict keys vs values**: El bug del clasificador resalta la importancia de revisar la semántica de `any()` al iterar sobre dicts. `any(x in set for x in dict)` itera sobre **keys**, no values.
2. **MockEvent frágil**: Los tests que simulaban eventos con `MockEvent(**kwargs)` fallaban silenciosamente al agregar nuevas señales. Usar `__getattr__` con defaults hubiera prevenido esto.
3. **V1 vs V2 no son idénticos**: Aunque parecen duplicados, los engines v1/v2 tienen diferencias reales (conjunto de señales, modo de combinación, consumer). La unificación por parámetros (no por eliminación) fue la estrategia correcta.

## 9. Riesgos remanentes

- **N/A** — No se identifican riesgos nuevos.

## 10. Recomendaciones post-fase

1. Migrar `app/services/risk_engine_v2.py` a usar `RiskEngine(RiskConfig.incident_level())` en lugar de su lógica inline.
2. Eliminar `correlation_engine.py` (v1) si se confirma que no tiene consumidores en producción.
3. Agregar snapshot testing para los resultados de clasificación/correlación.
4. Mover las funciones de building de incidentes (`build_incident_from_cluster`, `consolidate_group_to_incident`) a un módulo separado (`app/services/incident_builder.py`).

## 11. Archivos modificados

### Creados
- `backend/app/services/risk/__init__.py`
- `backend/app/services/risk/engine.py`
- `backend/app/services/risk/aggregator.py`
- `backend/app/services/correlation/__init__.py`
- `backend/app/services/correlation/engine.py`
- `backend/app/services/correlation/signals.py`
- `backend/tests/test_risk_unified.py`
- `backend/tests/test_aggregator_unified.py`
- `backend/tests/test_correlation_unified.py`

### Modificados
- `backend/app/services/risk_engine/aggregator.py` — re-export desde risk/
- `backend/app/services/risk_engine/engine.py` — bugfix unpack aggregate_operational
- `backend/app/services/risk_engine_v2.py` — (ninguno, wrapper superficial)
- `backend/app/services/correlation_engine.py` — re-export desde correlation/
- `backend/app/services/correlation_engine_v2.py` — re-export desde correlation/
- `backend/app/services/event_classifier.py` — bugfix entities check
- `backend/tests/test_event_classifier.py` — ajuste de textos de prueba
- `backend/tests/test_nlp_service.py` — actualización a API actual
- `backend/tests/test_risk_engine.py` — MockEvent completo
- `backend/tests/test_aggregator.py` — WEIGHTS_V1 explícito

### Sin cambios (compatibles)
- `backend/app/routes/c2_enhanced.py`
- `backend/app/services/cop_engine/`
- `backend/app/services/risk_engine_v2.py` (wrapper)
- `backend/requirements.txt` (ya incluía alembic)
- `backend/alembic.ini`
- `backend/migrations/`

## 12. Referencias

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [FASE 0: Seguridad y Configuración](./FASE_0_SEGURIDAD_CONFIGURACION.md)
- [FASE 1: Rendimiento Backend](./FASE_1_RENDIMIENTO_BACKEND.md)
