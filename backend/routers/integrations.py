from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
from models import Integration, IntegrationCheck

router = APIRouter(prefix="/integrations", tags=["integrations"])

@router.get("/")
def list_integrations(db: Session = Depends(get_db)):
    return [
        {
            "id": i.id,
            "name": i.name,
            "category": i.category,
            "status": i.status,
            "last_sync": i.last_sync,
        }
        for i in db.query(Integration).order_by(Integration.name.asc()).all()
    ]

@router.post("/")
def upsert_integration(item: dict, db: Session = Depends(get_db)):
    name: str = item.get("name")
    if not name:
        return {"ok": False, "error": "name is required"}
    integ = db.query(Integration).filter(Integration.name == name).first()
    if not integ:
        integ = Integration(name=name)
        db.add(integ)
    integ.category = item.get("category", integ.category)
    integ.status = item.get("status", integ.status)
    integ.config = item.get("config", integ.config)
    db.commit()
    db.refresh(integ)
    return {"ok": True, "id": integ.id}

@router.post("/connect")
def connect_integration(name: str, db: Session = Depends(get_db)):
    integ = db.query(Integration).filter(Integration.name == name).first()
    if not integ:
        return {"ok": False, "error": "integration not found"}
    integ.status = "connected"
    db.commit()
    return {"ok": True}

@router.post("/disconnect")
def disconnect_integration(name: str, db: Session = Depends(get_db)):
    integ = db.query(Integration).filter(Integration.name == name).first()
    if not integ:
        return {"ok": False, "error": "integration not found"}
    integ.status = "disconnected"
    db.commit()
    return {"ok": True}

@router.get("/checks")
def list_checks(db: Session = Depends(get_db)):
    rows = db.query(IntegrationCheck).order_by(IntegrationCheck.last_run_at.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "integration": r.integration_name,
            "check_key": r.check_key,
            "status": r.status,
            "related_control_id": r.related_control_id,
            "last_run_at": r.last_run_at.isoformat() + "Z",
        }
        for r in rows
    ]

@router.post("/run_once")
def run_once_checks():
    from services.integrations_scheduler import run_once
    run_once()
    return {"ok": True}
