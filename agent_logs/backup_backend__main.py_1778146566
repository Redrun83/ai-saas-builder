import os
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session
from typing import List, Optional
from pydantic import BaseModel
from models import Base, Control

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")
EVIDENCE_UPLOAD_DIR = os.getenv("EVIDENCE_UPLOAD_DIR", "./evidence")

if not os.path.exists(EVIDENCE_UPLOAD_DIR):
    os.makedirs(EVIDENCE_UPLOAD_DIR, exist_ok=True)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables if not exist
Base.metadata.create_all(bind=engine)

app = FastAPI()

# Allow CORS for local frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Evidence upload API
@app.post("/evidence/upload")
async def upload_evidence(file: UploadFile = File(...)):
    filename = file.filename
    file_location = os.path.join(EVIDENCE_UPLOAD_DIR, filename)
    with open(file_location, "wb") as f:
        content = await file.read()
        f.write(content)
    return {
        "filename": filename,
        "content_type": file.content_type,
        "size": len(content),
        "path": file_location
    }

# Pydantic models for Control
class ControlCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[str] = "pending"

class ControlRead(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    status: str
    class Config:
        orm_mode = True

# Control Checklist APIs
@app.post("/controls/", response_model=ControlRead)
def create_control(control: ControlCreate, db: Session = Depends(get_db)):
    db_control = Control(
        name=control.name,
        description=control.description,
        status=control.status or "pending"
    )
    db.add(db_control)
    db.commit()
    db.refresh(db_control)
    return db_control

@app.get("/controls/", response_model=List[ControlRead])
def list_controls(db: Session = Depends(get_db)):
    controls = db.query(Control).all()
    return controls

@app.get("/controls/{control_id}", response_model=ControlRead)
def get_control(control_id: int, db: Session = Depends(get_db)):
    control = db.query(Control).filter(Control.id == control_id).first()
    if not control:
        raise HTTPException(status_code=404, detail="Control not found")
    return control

# Scoring engine endpoint
@app.get("/score")
def get_score(db: Session = Depends(get_db)):
    controls = db.query(Control).all()
    total = len(controls)
    if total == 0:
        return {"score": 0, "total": 0, "completed": 0}
    completed = len([c for c in controls if c.status == "completed"])
    score = int((completed / total) * 100)
    return {"score": score, "total": total, "completed": completed}
