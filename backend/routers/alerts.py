from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from services.rules_engine import evaluate_and_alert

router = APIRouter()

@router.post("/alerts/run")
def run_alerts(regulation: str = None, db: Session = Depends(get_db)):
    created = evaluate_and_alert(db, regulation)
    return {"created": created}
