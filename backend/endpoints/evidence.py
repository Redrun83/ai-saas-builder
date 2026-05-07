from fastapi import APIRouter, Depends, UploadFile, File, Form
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
def upload_evidence(control_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    file_location = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    url = f"/static/evidence/{file.filename}"
    evidence = models.Evidence(filename=file.filename, url=url, control_id=control_id)
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence

@router.get("/", response_model=list[schemas.EvidenceOut])
def list_evidence(db: Session = Depends(get_db)):
    return db.query(models.Evidence).all()
