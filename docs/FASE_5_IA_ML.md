# Informe Técnico de Cambios — FASE 5: IA/ML

## 1. Resumen ejecutivo

Se agregó un sistema de clasificación de eventos basado en ML al proyecto, que coexiste con el clasificador por keywords existente. Se implementó un clasificador zero-shot basado en embeddings (SentenceTransformer + cosine similarity) que no requiere datos de entrenamiento, y un pipeline de entrenamiento supervisado con sklearn LogisticRegression que mejora la precisión cuando se dispone de ejemplos etiquetados.

**Problema resuelto:** El clasificador de eventos (`event_classifier.py`) era 100% heurístico (conteo de palabras clave). No aprendía de datos, no generalizaba bien a textos que no contuvieran keywords exactas, y no proveía puntuación de confianza. scikit-learn estaba instalado como dependencia pero sin uso.

## 2. Estado inicial

### Problemas detectados

1. **Clasificador puramente heurístico**: `classify_event()` contaba keywords en un diccionario fijo. Si el texto decía "delincuentes armados asaltaron banco" pero no contenía las keywords exactas "robo" o "asalto", fallaba en clasificar como security.

2. **Sin confianza**: El clasificador devolvía solo la categoría (string), sin métrica de confianza ni probabilidad.

3. **Sin aprendizaje**: No existía mecanismo para mejorar el clasificador con datos etiquetados (correcciones de usuarios, feedback).

4. **scikit-learn sin uso**: Instalado en requirements.txt pero nunca importado en ningún servicio.

5. **Sin API de ML**: No había endpoints para clasificación ML ni entrenamiento.

## 3. Cambios realizados

### 3.1 Zero-shot classifier (`event_classifier.py`)

Se agregó la función `zero_shot_classify(text)` que:

1. Codifica el texto de entrada con `get_embedding()` (SentenceTransformer `all-MiniLM-L6-v2`)
2. Compara contra prototipos de cada categoría mediante cosine similarity
3. Devuelve la categoría con mayor similitud + puntuación de confianza (0-1)

**Prototipos de categoría:**
```python
CATEGORY_PROTOTYPES = {
    "security": "crimen robo homicidio violencia terrorismo ataque amenaza seguridad",
    "natural_disaster": "terremoto sismo inundacion incendio desastre natural emergencia",
    "social_event": "protesta huelga marcha manifestacion paro movilizacion social",
    "organizational_event": "empresa corporacion inversion economia negocio finanzas",
    "general": "noticia informacion reporte comunicado actualidad diario",
}
```

**Ventaja:** No requiere datos de entrenamiento. Funciona con cualquier texto, incluso sin keywords exactas.

### 3.2 Classifier trainer (`classifier_trainer.py`)

Nuevo módulo con dos funciones principales:

**`train(examples: list[dict]) -> dict`**
- Recibe ejemplos etiquetados: `[{"text": "...", "category": "security"}, ...]`
- Codifica cada texto como embedding de 384 dimensiones
- Entrena un `LogisticRegression` de sklearn (multinomial, max_iter=1000)
- Evalúa accuracy en training set
- Persiste el modelo serializado en `backend/data/classifier_model.pkl`

**`classify(text: str) -> dict`**
- Si existe modelo entrenado → usa LogisticRegression (método: "trained")
- Si no existe modelo → fallback a zero-shot (método: "zero_shot")
- Retorna `{"category": str, "confidence": float, "method": str}`

### 3.3 API endpoints (`routes/ml.py`)

| Endpoint | Método | Descripción |
|---|---|---|
| `/ml/classify` | POST | Clasifica texto con ML (trained o zero-shot) y también con keywords. Devuelve ambos resultados. |
| `/ml/zero-shot` | POST | Clasifica solo con zero-shot embeddings. |
| `/ml/train` | POST | Entrena el modelo con ejemplos etiquetados. Requiere >= 2 categorías distintas. |

**Ejemplo de uso:**
```bash
# Clasificar
curl -X POST http://localhost:8001/ml/classify \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"text": "robo a mano armada en lima"}'

# Respuesta:
{
  "text": "robo a mano armada en lima",
  "ml": {"category": "security", "confidence": 0.89, "method": "zero_shot"},
  "keyword": {"category": "security", "method": "keyword"}
}

# Entrenar
curl -X POST http://localhost:8001/ml/train \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"examples": [
    {"text": "robo asalto homicidio", "category": "security"},
    {"text": "terremoto sismo", "category": "natural_disaster"}
  ]}'

# Respuesta:
{"accuracy": 1.0, "samples": 2, "labels": ["natural_disaster", "security"]}
```

### 3.4 Tests agregados

| Archivo | Tests |
|---|---|
| `test_event_classifier.py` | 4 tests de zero_shot_classify (security, natural_disaster, social, short text) |
| `test_classifier_trainer.py` | 4 tests (fallback zero-shot, empty text, train + classify, insufficient labels) |

## 4. Arquitectura resultante

```
POST /ml/classify(text)
  ├── classifier_trainer.classify(text)
  │   ├── ¿Modelo entrenado? → LogisticRegression.predict(embedding)
  │   └── No → event_classifier.zero_shot_classify(text)
  │               └── get_embedding(text) → cosine_similarity(prototypes)
  └── event_classifier.classify_event(text) (keywords, legacy)

POST /ml/train({examples})
  └── classifier_trainer.train(examples)
      ├── get_embedding() para cada ejemplo
      ├── LogisticRegression.fit()
      ├── pickle.dump() → backend/data/classifier_model.pkl
      └── return {accuracy, samples, labels}
```

## 5. Dependencias afectadas

| Archivo | Cambio |
|---|---|
| `app/services/event_classifier.py` | Agregar `CATEGORY_PROTOTYPES`, `zero_shot_classify()` |
| `app/services/classifier_trainer.py` | **Crear**: `train()` + `classify()` con sklearn |
| `app/routes/ml.py` | **Crear**: 3 endpoints |
| `app/main.py` | Agregar `ml` router |
| `tests/test_event_classifier.py` | Agregar 4 tests zero-shot |
| `tests/test_classifier_trainer.py` | **Crear**: 4 tests |

## 6. Checklist de validación

- [x] `zero_shot_classify("robo asalto")` → `("security", >= 0.5)`
- [x] `zero_shot_classify("terremoto destructivo")` → `("natural_disaster", >= 0.5)`
- [x] `zero_shot_classify("")` → `("general", 0.0)`
- [x] `classify("robo")` → `{"method": "zero_shot", "category": "security"}`
- [x] `train([...4 ejemplos...])` → `{"accuracy": >= 0.5, "samples": 4}`
- [x] `classify("robo")` después de train → `{"method": "trained", "category": "security"}`
- [x] `train([solo 1 categoría])` → `{"error": "Need at least 2..."}`
- [x] 97 tests unitarios pasan (0 failures)
- [x] `/ml/classify` endpoint responde con ML + keyword results

## 7. Pruebas realizadas

```bash
python -m pytest tests/ -v --ignore=tests/test_e2e.py
# 97 passed, 0 failed
```

## 8. Riesgos remanentes

- **Zero-shot no entrena**: La precisión del zero-shot depende de qué tan bien los prototipos describan cada categoría. Si un evento no se parece a ningún prototipo, se clasifica como la categoría más cercana aunque no sea correcta.
- **Modelo persistido en disco**: `classifier_model.pkl` se guarda en `backend/data/`. En entornos efímeros (contenedores sin volumen persistente), el modelo se pierde al reiniciar.
- **Solo LogisticRegression**: El trainer actual solo soporta LogisticRegression. Para datos más complejos (no linealmente separables en embedding space), se necesitaría RandomForest o SVM.
- **Sin validación cruzada**: La accuracy reportada es en training set, no en test set. Sobreestima la capacidad real de generalización.

## 9. Recomendaciones post-fase

1. Agregar un endpoint `/ml/feedback` para que los usuarios corrijan clasificaciones → acumular datos de entrenamiento.
2. Implementar re-entrenamiento periódico automático con los datos de feedback acumulados.
3. Agregar validación cruzada (train/test split) al entrenar.
4. Soporte para más modelos: RandomForest, SVM lineal.
5. Agregar versión del modelo (Model Registry) para poder revertir a versiones anteriores.
6. Integrar el clasificador ML en el pipeline de streaming (`nlp_consumer.py` o `event_consumer.py`).

## 10. Archivos creados/modificados

### Creados
- `app/services/classifier_trainer.py` — entrenamiento e inferencia ML
- `app/routes/ml.py` — endpoints de ML
- `tests/test_classifier_trainer.py` — tests del trainer
- `backend/data/` — directorio para modelos persistidos (creado al entrenar)

### Modificados
- `app/services/event_classifier.py` — agregado zero-shot classifier
- `app/main.py` — registrado router ml
- `tests/test_event_classifier.py` — agregados tests zero-shot
