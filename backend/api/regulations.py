from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Regulation, RegulationVersion, LegalArticle, Obligation, Control, ControlMapping, EvidenceRequirement
from typing import List, Optional
from pydantic import BaseModel
import datetime

router = APIRouter(prefix="/regulations", tags=["regulations"])

# Pydantic schemas for regulatory API
class RegulationOut(BaseModel):
    id: int
    celex_id: Optional[str]
    title: str
    description: Optional[str]
    source_url: Optional[str]
    effective_date: Optional[datetime.datetime]
    last_checked: Optional[datetime.datetime]
    class Config:
        from_attributes = True

class RegulationVersionOut(BaseModel):
    id: int
    regulation_id: int
    version: str
    published_at: Optional[datetime.datetime]
    class Config:
        from_attributes = True

class LegalArticleOut(BaseModel):
    id: int
    regulation_id: int
    article_number: str
    title: Optional[str]
    text: str
    class Config:
        from_attributes = True

class ObligationOut(BaseModel):
    id: int
    article_id: int
    text: str
    normalized_text: Optional[str]
    class Config:
        from_attributes = True

class ControlMappingOut(BaseModel):
    id: int
    obligation_id: int
    control_id: int
    mapping_confidence: Optional[int]
    mapping_method: Optional[str]
    class Config:
        from_attributes = True

class EvidenceRequirementOut(BaseModel):
    id: int
    control_mapping_id: int
    requirement_type: str
    description: Optional[str]
    weight: Optional[int]
    class Config:
        from_attributes = True

# API endpoints
@router.get("/", response_model=List[RegulationOut])
def list_regulations(db: Session = Depends(get_db)):
    return db.query(Regulation).all()

@router.get("/{regulation_id}", response_model=RegulationOut)
def get_regulation(regulation_id: int, db: Session = Depends(get_db)):
    reg = db.query(Regulation).filter_by(id=regulation_id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Regulation not found")
    return reg

@router.get("/{regulation_id}/versions", response_model=List[RegulationVersionOut])
def list_versions(regulation_id: int, db: Session = Depends(get_db)):
    return db.query(RegulationVersion).filter_by(regulation_id=regulation_id).all()

@router.get("/{regulation_id}/articles", response_model=List[LegalArticleOut])
def list_articles(regulation_id: int, db: Session = Depends(get_db)):
    return db.query(LegalArticle).filter_by(regulation_id=regulation_id).all()

@router.get("/articles/{article_id}/obligations", response_model=List[ObligationOut])
def list_obligations(article_id: int, db: Session = Depends(get_db)):
    return db.query(Obligation).filter_by(article_id=article_id).all()

@router.get("/controls", response_model=List[ControlMappingOut])
def list_control_mappings(db: Session = Depends(get_db)):
    return db.query(ControlMapping).all()

@router.get("/controls/{control_id}/mappings", response_model=List[ControlMappingOut])
def get_control_mappings(control_id: int, db: Session = Depends(get_db)):
    return db.query(ControlMapping).filter_by(control_id=control_id).all()

@router.get("/mappings/{mapping_id}/evidence_requirements", response_model=List[EvidenceRequirementOut])
def get_evidence_requirements(mapping_id: int, db: Session = Depends(get_db)):
    return db.query(EvidenceRequirement).filter_by(control_mapping_id=mapping_id).all()
