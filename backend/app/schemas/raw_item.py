from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class RawItemCreate(BaseModel):
    title: str
    content: str
    url: str
    source: str
    published_at: Optional[datetime] = None

class RawItemOut(BaseModel):
    id: int
    title: str
    source: str
    published_at: Optional[datetime]

    class Config:
        from_attributes = True