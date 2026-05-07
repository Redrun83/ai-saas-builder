from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from backend.database import SessionLocal
from backend import models, schemas
import shutil

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/upload", response_model=schemas.EvidenceOut)
def upload_evidence(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = file.file.read().decode(errors="ignore")
    evidence = models.Evidence(
        filename=file.filename,
        content_type=file.content_type,
        data=data
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence

@router.get("/", response_model=list[schemas.EvidenceOut])
def list_evidence(db: Session = Depends(get_db)):
    return db.query(models.Evidence).all()
