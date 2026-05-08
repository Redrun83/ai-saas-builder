from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Vendor

router = APIRouter(prefix="/vendors", tags=["vendors"])

@router.get("/")
def list_vendors(db: Session = Depends(get_db)):
    return [
        {
            "id": v.id,
            "name": v.name,
            "category": v.category,
            "criticality": v.criticality,
            "status": v.status,
            "last_assessed": v.last_assessed,
            "risk_score": v.risk_score,
        }
        for v in db.query(Vendor).order_by(Vendor.created_at.desc()).all()
    ]

@router.post("/")
def create_vendor(item: dict, db: Session = Depends(get_db)):
    vendor = Vendor(
        name=item.get("name", "Unnamed Vendor"),
        category=item.get("category"),
        criticality=item.get("criticality", "medium"),
        status=item.get("status", "active"),
        last_assessed=item.get("last_assessed"),
        risk_score=float(item.get("risk_score", 0.0)),
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return {"ok": True, "id": vendor.id}
