from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from backend.database import SessionLocal
from backend import models, schemas
import shutil
import os

router = APIRouter()

UPLOAD_DIR = os.getenv("EVIDENCE_UPLOAD_DIR", "/tmp/evidence")
os.makedirs(UPLOAD_DIR, exist_ok=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/upload", response_model=schemas.EvidenceOut)
def upload_evidence(control_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = file.filename
    file_location = os.path.join(UPLOAD_DIR, filename)
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    evidence = models.Evidence(control_id=control_id, filename=filename, s3_key=filename)
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence
