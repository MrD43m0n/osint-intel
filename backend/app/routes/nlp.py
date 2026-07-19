from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.services.nlp_service import analyze
from app.core.auth import get_current_user

router = APIRouter(prefix="/nlp", tags=["NLP"], dependencies=[Depends(get_current_user)])

class TextIn(BaseModel):
    text: str

@router.post("/analyze")
def analyze_text(data: TextIn):
    return analyze(data.text)
