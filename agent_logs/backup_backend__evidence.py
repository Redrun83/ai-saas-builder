import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from starlette.status import HTTP_201_CREATED
from typing import List
import shutil
import boto3

import uuid

router = APIRouter()

EVIDENCE_UPLOAD_DIR = os.environ.get("EVIDENCE_UPLOAD_DIR", "/tmp/evidence")
USE_S3 = os.environ.get("USE_S3", "0") == "1"
S3_BUCKET = os.environ.get("EVIDENCE_S3_BUCKET", "")

if USE_S3 and S3_BUCKET:
    s3_client = boto3.client("s3")
else:
    s3_client = None

@router.post("/evidence/upload", status_code=HTTP_201_CREATED)
async def upload_evidence(file: UploadFile = File(...)):
    filename = f"{uuid.uuid4()}_{file.filename}"
    if USE_S3 and s3_client:
        try:
            s3_client.upload_fileobj(file.file, S3_BUCKET, filename)
            url = f"s3://{S3_BUCKET}/{filename}"
            return {"filename": filename, "location": url}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"S3 upload failed: {str(e)}")
    else:
        os.makedirs(EVIDENCE_UPLOAD_DIR, exist_ok=True)
        file_path = os.path.join(EVIDENCE_UPLOAD_DIR, filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return {"filename": filename, "location": file_path}
