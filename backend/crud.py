from sqlalchemy.orm import Session
from . import models, schemas

def get_controls(db: Session):
    return db.query(models.Control).all()

def create_control(db: Session, control: schemas.ControlCreate):
    db_control = models.Control(name=control.name, description=control.description)
    db.add(db_control)
    db.commit()
    db.refresh(db_control)
    return db_control

def get_evidences(db: Session):
    return db.query(models.Evidence).all()

def create_evidence(db: Session, control_id: int, filename: str, path: str):
    db_evidence = models.Evidence(control_id=control_id, filename=filename, path=path)
    db.add(db_evidence)
    db.commit()
    db.refresh(db_evidence)
    return db_evidence
