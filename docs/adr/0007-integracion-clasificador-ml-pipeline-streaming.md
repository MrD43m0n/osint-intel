# ADR-0007: Integrar el clasificador ML en el pipeline de streaming como campo informativo aditivo

**Estado:** Aceptado
**Fecha:** 2026-12-14 (ronda 10)
**Relacionado:** `RSK-007` de `docs/audit/17_RISK_REGISTER.md`; recomendación post-fase #6 de `docs/FASE_5_IA_ML.md`; sección 35 de `docs/audit/19_CHANGES_APPLIED.md`

## Contexto

`docs/FASE_5_IA_ML.md`, sección 9 ("Recomendaciones post-fase"), dejó documentada como ítem #6 la recomendación de "Integrar el clasificador ML en el pipeline de streaming (`nlp_consumer.py` o `event_consumer.py`)". Hasta la ronda 10, `classifier_trainer.classify()` solo tenía cobertura real a través de los endpoints manuales `POST /ml/classify`/`POST /ml/zero-shot` — el pipeline de streaming en vivo nunca lo invocaba.

Esta misma brecha estaba referenciada explícitamente en la "Mitigación propuesta"/"Mitigación actual" de `RSK-007` ("Degradación del Modelo NLP"): la métrica `nlp_classifier_confidence` (confianza `predict_proba`/similitud coseno del clasificador, etiquetada por método `trained`/`zero_shot`) ya existía como instrumentación base para un futuro drift detection, pero sin cobertura real desde la ingesta en vivo, porque nada en el flujo de streaming llamaba a `classify()`.

## Decisión

Se integró `classify(text)` dentro de `backend/app/services/streaming/nlp_consumer.py`, en el mismo `with start_span(...)` ya existente, envuelto en su propio `try/except Exception` (mismo patrón defensivo que el resto del consumer). Se agregaron tres campos puramente aditivos al payload `enriched`: `ml_category`, `ml_confidence`, `ml_method` — en `None` si la clasificación falla, para mantener un schema predecible — más un `span.set_attribute("nlp.ml_category", ...)` para tracing.

El alcance se acotó explícitamente a **información aditiva, no a decisión de negocio**: `event_type` (el campo que sí usa la lógica de negocio real del pipeline) no se tocó. En `backend/app/services/streaming/event_consumer.py` solo se agregaron atributos de tracing informativos (`nlp.ml_category`/`nlp.ml_confidence`) al span existente, leyendo campos ya presentes en `nlp_data`, sin tocar `risk_level` ni la categoría final de ningún evento.

Se agregaron 3 tests nuevos (`backend/tests/streaming/test_nlp_consumer.py`) que verifican: que `classify()` se llama con el texto correcto, que sus 3 campos se propagan al payload producido a `nlp_results`, y que una excepción de `classify()` no rompe el consumer y deja los 3 campos en `None`. Los mocks evitan depender de Kafka/spaCy/sentence-transformers reales.

## Alternativas consideradas

- **Usar `ml_category`/`ml_confidence` para una decisión real del motor de riesgo** (p. ej. influir en `risk_level` o en la categoría final del evento): evaluada implícitamente y descartada de forma explícita para esta ronda — documentada en la sección 35 como "fuera de este alcance" por ser un cambio de negocio real, no una instrumentación aditiva. Queda señalada como trabajo futuro explícito, no como decisión tomada.
- **Integrar la llamada solo en `event_consumer.py`** en vez de en `nlp_consumer.py`: no documentada como alternativa evaluada; se infiere razonablemente (marcado como inferencia) que se descartó porque `nlp_consumer.py` es el punto donde se genera el enriquecimiento NLP del item (junto a `nlp_embedding_norm`), y `event_consumer.py` consume ese resultado ya enriquecido — agregar la clasificación ahí habría duplicado la responsabilidad de invocar al modelo fuera del consumer que ya hace ese trabajo.
- **No envolver la llamada en `try/except` propio** (dejar que una falla de `classify()` propague y rompa el procesamiento del item): descartada por el mismo patrón defensivo ya usado en los otros 5 bloques preexistentes de ambos archivos — consistencia con el estilo de manejo de errores ya establecido en el consumer, confirmado sin ser un estándar nuevo (`ruff` solo reportó el `BLE001` esperado para ese patrón, igual al resto).

## Consecuencias

**Positivas:**
- `nlp_classifier_confidence` ya tiene cobertura real end-to-end desde la ingesta real del pipeline de streaming en vivo, no solo desde los endpoints manuales `/ml/*` — cierra la recomendación #6 de `docs/FASE_5_IA_ML.md` y el cabo suelto correspondiente de `RSK-007`.
- El cambio es aditivo y de bajo riesgo: `event_type` y el resto de la lógica de negocio del motor de riesgo no se tocaron; verificado con `pytest tests/streaming/test_nlp_consumer.py -v` (3 passed) y `pytest -m "service or core"` (14 passed, 2 failed preexistentes por `sentence_transformers` ausente en el entorno).
- El import de los módulos modificados sigue siendo limpio sin requerir `sentence_transformers` en tiempo de import (solo al invocar `classify()`, ya protegido por `try/except`), evitando romper entornos donde ese paquete no está instalado.

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- **Performance no medida**: `classify()` agrega un embedding adicional por item procesado en el consumer. Corre en un thread dedicado (no en una ruta async de FastAPI, así que no reabre el hallazgo S-02 de bloqueo del event loop), pero la latencia adicional que introduce no fue perfilada en esta ronda.
- **Uso puramente informativo, explícitamente fuera de alcance usarlo para negocio**: `ml_category`/`ml_confidence` no influyen hoy en ninguna decisión real del motor de riesgo. Integrarlos a esa lógica queda documentado como trabajo futuro, no como algo decidido o descartado por motivos técnicos — es una decisión de producto/riesgo pendiente.
- Los 9 tests preexistentes de `test_classifier_trainer.py`/`test_event_classifier.py` que requieren `sentence_transformers` real siguen sin poder correr en el entorno local de desarrollo (gap de entorno ya conocido, no introducido ni resuelto por esta integración).
