from pydantic import BaseModel
from typing import Optional, List
import datetime

class EvidenceBase(BaseModel):
    filename: str
    path: str
    control_id: int

class EvidenceCreate(BaseModel):
    filename: str
    path: str
    control_id: int

class EvidenceOut(EvidenceBase):
    id: int
    uploaded_at: datetime.datetime
    class Config:
        orm_mode = True

class ControlBase(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[str] = "pending"

class ControlCreate(ControlBase):
    pass

class ControlRead(ControlBase):
    id: int
    evidences: List[EvidenceOut] = []
    class Config:
        orm_mode = True

class ScoreOut(BaseModel):
    total_controls: int
    passed_controls: int
    score: float
