from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import SessionLocal
from backend import models, schemas
from typing import List

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[schemas.ControlOut])
def list_controls(db: Session = Depends(get_db)):
    return db.query(models.Control).all()

@router.post("/", response_model=schemas.ControlOut)
def create_control(control: schemas.ControlCreate, db: Session = Depends(get_db)):
    db_control = models.Control(name=control.name, description=control.description)
    db.add(db_control)
    db.commit()
    db.refresh(db_control)
    return db_control
