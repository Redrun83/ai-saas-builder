from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Crosswalk

router = APIRouter(prefix="/crosswalk", tags=["crosswalk"])

@router.get("/")
def list_crosswalk(db: Session = Depends(get_db)):
    items = db.query(Crosswalk).all()
    return [
        {
            "id": x.id,
            "source_reg": x.source_reg,
            "source_title": x.source_title,
            "target_reg": x.target_reg,
            "target_title": x.target_title,
            "confidence": x.confidence,
        }
        for x in items
    ]
