from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database import SessionLocal
from backend import models, schemas

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=schemas.ScoreOut)
def get_score(db: Session = Depends(get_db)):
    total = db.query(models.Control).count()
    passed = db.query(models.Control).filter(models.Control.passed == True).count()
    score = float(passed) / total if total > 0 else 0.0
    return schemas.ScoreOut(total_controls=total, passed_controls=passed, score=score)
