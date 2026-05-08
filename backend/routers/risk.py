from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Risk

router = APIRouter(prefix="/risk", tags=["risk"])

@router.get("/")
def list_risks(db: Session = Depends(get_db)):
    return [
        {
            "id": r.id,
            "title": r.title,
            "description": r.description,
            "severity": r.severity,
            "status": r.status,
            "owner": r.owner,
            "due_date": r.due_date,
        }
        for r in db.query(Risk).order_by(Risk.created_at.desc()).all()
    ]

@router.post("/")
def create_risk(item: dict, db: Session = Depends(get_db)):
    risk = Risk(
        title=item.get("title", "Untitled Risk"),
        description=item.get("description"),
        severity=item.get("severity", "medium"),
        status=item.get("status", "open"),
        owner=item.get("owner"),
        due_date=item.get("due_date"),
    )
    db.add(risk)
    db.commit()
    db.refresh(risk)
    return {"ok": True, "id": risk.id}
