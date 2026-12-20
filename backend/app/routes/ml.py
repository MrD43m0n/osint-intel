from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.services.classifier_trainer import classify, train
from app.services.event_classifier import classify_event, zero_shot_classify
from app.core.auth import require_role, require_write_role

# PR-07: los viewer solo consultan; escribir exige analyst y entrenar exige admin (ver /train).
router = APIRouter(prefix="/ml", tags=["ML"], dependencies=[Depends(require_write_role("analyst"))])


class ClassifyRequest(BaseModel):
    text: str


class TrainExample(BaseModel):
    text: str
    category: str


class TrainRequest(BaseModel):
    examples: list[TrainExample]


@router.post(
    "/classify",
    summary="Clasificar texto con el clasificador ML entrenado y con keywords",
    description="""Clasifica un texto libre usando dos métodos en paralelo:

    - `ml`: el clasificador ML entrenable (`app.services.classifier_trainer.classify`), persistido en disco tras un entrenamiento previo vía `POST /ml/train`.
    - `keyword`: el clasificador por palabras clave (`app.services.event_classifier.classify_event`), siempre disponible, usado también como fallback de categorización en el pipeline de streaming.

    Requiere autenticación (`Depends(get_current_user)` a nivel de router). No levanta errores propios: si el modelo ML todavía no fue entrenado, `classify()` devuelve su propio resultado por defecto en vez de lanzar una excepción.
    """,
)
def classify_text(data: ClassifyRequest):
    ml_result = classify(data.text)
    kw_result = classify_event(data.text)
    return {
        "text": data.text,
        "ml": ml_result,
        "keyword": {"category": kw_result, "method": "keyword"},
    }


@router.post(
    "/zero-shot",
    summary="Clasificar texto con zero-shot classification",
    description="""Clasifica un texto libre sin necesidad de entrenamiento previo, usando `app.services.event_classifier.zero_shot_classify` (modelo zero-shot basado en transformers).

    Requiere autenticación (`Depends(get_current_user)` a nivel de router). No levanta errores propios.
    """,
)
def zero_shot(data: ClassifyRequest):
    category, confidence = zero_shot_classify(data.text)
    return {"text": data.text, "category": category, "confidence": confidence, "method": "zero_shot"}


@router.post(
    "/train",
    dependencies=[Depends(require_role("admin"))],
    summary="Entrenar el clasificador ML con ejemplos etiquetados",
    description="""Entrena (o reentrena) el clasificador ML persistente consumido por `POST /ml/classify`, a partir de una lista de ejemplos `{text, category}` provistos por el cliente (ej.: `{"examples": [{"text": "Incendio en Surco", "category": "incendio"}]}`).

    Requiere rol `admin`. El entrenamiento es síncrono: la request bloquea hasta terminar.
    """,
    responses={
        400: {"description": "Lista de ejemplos vacía, o `train()` devolvió un error interno (p. ej. datos insuficientes para entrenar)"},
    },
)
def train_classifier(data: TrainRequest):
    examples = [{"text": e.text, "category": e.category} for e in data.examples]
    if not examples:
        raise HTTPException(status_code=400, detail="No examples provided")
    result = train(examples)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
