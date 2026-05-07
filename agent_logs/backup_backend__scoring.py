from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .models import get_db, Control, ControlStatus

router = APIRouter()

@router.get("/score")
def get_score(db: Session = Depends(get_db)):
    controls = db.query(Control).all()
    if not controls:
        return {"score": 0, "total": 0, "completed": 0}
    total = len(controls)
    completed = sum(1 for c in controls if c.status == ControlStatus.complete)
    score = int((completed / total) * 100)
    return {"score": score, "total": total, "completed": completed}
