from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database import SessionLocal
from backend import models, schemas
from typing import List
import datetime

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[schemas.ScoreOut])
def get_scores(db: Session = Depends(get_db)):
    return db.query(models.Score).all()

@router.post("/calculate", response_model=List[schemas.ScoreOut])
def calculate_scores(db: Session = Depends(get_db)):
    controls = db.query(models.Control).all()
    scores = []
    for control in controls:
        evidence_count = db.query(models.Evidence).filter(models.Evidence.control_id == control.id).count()
        score_val = min(evidence_count * 10, 100)
        score = models.Score(control_id=control.id, score=score_val, calculated_at=datetime.datetime.utcnow())
        db.add(score)
        db.commit()
        db.refresh(score)
        scores.append(score)
    return scores
