from pydantic import BaseModel
from typing import List

class NLPResult(BaseModel):
    language: str
    event_type: str
    entities: List[str]
    keywords: List[str]
    summary: str
    risk_signals: List[str]