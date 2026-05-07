from fastapi import APIRouter, Depends, HTTPException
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

@router.put("/{control_id}", response_model=schemas.ControlOut)
def update_control(control_id: int, control: schemas.ControlCreate, db: Session = Depends(get_db)):
    db_control = db.query(models.Control).filter(models.Control.id == control_id).first()
    if not db_control:
        raise HTTPException(status_code=404, detail="Control not found")
    for key, value in control.dict().items():
        setattr(db_control, key, value)
    db.commit()
    db.refresh(db_control)
    return db_control
