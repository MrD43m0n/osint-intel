from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.services.nlp_service import analyze
from app.core.auth import require_write_role

router = APIRouter(prefix="/nlp", tags=["NLP"], dependencies=[Depends(require_write_role("analyst"))])

class TextIn(BaseModel):
    text: str

@router.post(
    "/analyze",
    summary="Analizar un texto libre con el pipeline de NLP en español",
    description="""Ejecuta sobre el texto recibido el mismo análisis de NLP en español usado en
el pipeline de ingesta (`app.services.nlp_service.analyze`): detección de entidades, tipo de
evento, sentimiento y demás metadata que produce ese servicio. No persiste nada en base de
datos ni publica eventos; es un análisis puntual bajo demanda.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def analyze_text(data: TextIn):
    return analyze(data.text)
