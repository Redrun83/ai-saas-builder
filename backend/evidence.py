import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from starlette.status import HTTP_201_CREATED
from typing import List
import shutil

EVIDENCE_UPLOAD_DIR = os.environ.get("EVIDENCE_UPLOAD_DIR", "/tmp/evidence")

router = APIRouter()

@router.post("/evidence/upload", status_code=HTTP_201_CREATED)
def upload_evidence(file: UploadFile = File(...)):
    os.makedirs(EVIDENCE_UPLOAD_DIR, exist_ok=True)
    file_location = os.path.join(EVIDENCE_UPLOAD_DIR, file.filename)
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename, "location": file_location}

@router.get("/evidence/list", response_model=List[str])
def list_evidence():
    os.makedirs(EVIDENCE_UPLOAD_DIR, exist_ok=True)
    return os.listdir(EVIDENCE_UPLOAD_DIR)
