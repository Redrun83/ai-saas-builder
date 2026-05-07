from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database import SessionLocal
from backend import models

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=dict)
def get_score(db: Session = Depends(get_db)):
    controls = db.query(models.Control).all()
    if not controls:
        return {"score": 0, "total": 0}
    completed = sum(1 for c in controls if c.status == "complete")
    total = len(controls)
    score = int((completed / total) * 100) if total > 0 else 0
    return {"score": score, "total": total}
