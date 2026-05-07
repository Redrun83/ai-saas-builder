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

@router.post("/", response_model=schemas.ControlOut)
def create_control(control: schemas.ControlCreate, db: Session = Depends(get_db)):
    db_control = models.Control(**control.dict())
    db.add(db_control)
    db.commit()
    db.refresh(db_control)
    return db_control

@router.get("/", response_model=list[schemas.ControlOut])
def list_controls(db: Session = Depends(get_db)):
    return db.query(models.Control).all()
