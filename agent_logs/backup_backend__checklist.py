from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from .models import get_db, Control, ControlStatus, ControlCreate, ControlUpdate

router = APIRouter()

@router.get("/controls", response_model=List[Control])
def list_controls(db: Session = Depends(get_db)):
    return db.query(Control).all()

@router.post("/controls", response_model=Control)
def add_control(control: ControlCreate, db: Session = Depends(get_db)):
    db_control = Control(**control.dict())
    db.add(db_control)
    db.commit()
    db.refresh(db_control)
    return db_control

@router.put("/controls/{control_id}", response_model=Control)
def update_control(control_id: int, control: ControlUpdate, db: Session = Depends(get_db)):
    db_control = db.query(Control).filter(Control.id == control_id).first()
    if not db_control:
        raise HTTPException(status_code=404, detail="Control not found")
    for key, value in control.dict(exclude_unset=True).items():
        setattr(db_control, key, value)
    db.commit()
    db.refresh(db_control)
    return db_control
