from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Regulation, RegulationVersion, LegalArticle, Obligation, Control, ControlMapping, EvidenceRequirement
from typing import List

router = APIRouter(prefix="/regulations", tags=["regulations"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[dict])
def list_regulations(db: Session = Depends(get_db)):
    regs = db.query(Regulation).all()
    return [
        {
            "id": r.id,
            "celex_id": r.celex_id,
            "title": r.title,
            "description": r.description,
            "source_url": r.source_url,
            "effective_date": r.effective_date,
            "last_checked": r.last_checked
        } for r in regs
    ]

@router.get("/{regulation_id}/articles", response_model=List[dict])
def list_articles(regulation_id: int, db: Session = Depends(get_db)):
    arts = db.query(LegalArticle).filter_by(regulation_id=regulation_id).all()
    return [
        {
            "id": a.id,
            "article_number": a.article_number,
            "title": a.title,
            "text": a.text
        } for a in arts
    ]

@router.get("/{regulation_id}/obligations", response_model=List[dict])
def list_obligations(regulation_id: int, db: Session = Depends(get_db)):
    arts = db.query(LegalArticle).filter_by(regulation_id=regulation_id).all()
    obligations = []
    for a in arts:
        for o in a.obligations:
            obligations.append({
                "id": o.id,
                "article_id": o.article_id,
                "text": o.text,
                "normalized_text": o.normalized_text
            })
    return obligations

@router.get("/controls", response_model=List[dict])
def list_controls(db: Session = Depends(get_db)):
    controls = db.query(Control).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "status": c.status
        } for c in controls
    ]

@router.get("/control-mappings", response_model=List[dict])
def list_control_mappings(db: Session = Depends(get_db)):
    mappings = db.query(ControlMapping).all()
    result = []
    for m in mappings:
        result.append({
            "id": m.id,
            "obligation_id": m.obligation_id,
            "control_id": m.control_id,
            "mapping_confidence": m.mapping_confidence,
            "mapping_method": m.mapping_method
        })
    return result

@router.get("/evidence-requirements", response_model=List[dict])
def list_evidence_requirements(db: Session = Depends(get_db)):
    ers = db.query(EvidenceRequirement).all()
    return [
        {
            "id": er.id,
            "control_mapping_id": er.control_mapping_id,
            "requirement_type": er.requirement_type,
            "description": er.description,
            "weight": er.weight
        } for er in ers
    ]
