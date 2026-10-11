from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.services.classifier_trainer import classify, train
from app.services.event_classifier import classify_event, zero_shot_classify
from app.core.auth import get_current_user, require_role
from app.models.user import User

router = APIRouter(prefix="/ml", tags=["ML"], dependencies=[Depends(get_current_user)])


class ClassifyRequest(BaseModel):
    text: str


class TrainExample(BaseModel):
    text: str
    category: str


class TrainRequest(BaseModel):
    examples: list[TrainExample]


@router.post("/classify")
def classify_text(data: ClassifyRequest):
    ml_result = classify(data.text)
    kw_result = classify_event(data.text)
    return {
        "text": data.text,
        "ml": ml_result,
        "keyword": {"category": kw_result, "method": "keyword"},
    }


@router.post("/zero-shot")
def zero_shot(data: ClassifyRequest):
    category, confidence = zero_shot_classify(data.text)
    return {"text": data.text, "category": category, "confidence": confidence, "method": "zero_shot"}


@router.post("/train")
def train_classifier(data: TrainRequest, current_user: User = Depends(require_role("admin"))):
    examples = [{"text": e.text, "category": e.category} for e in data.examples]
    if not examples:
        raise HTTPException(status_code=400, detail="No examples provided")
    result = train(examples)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
