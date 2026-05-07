import os
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import List, Optional
from models import Base, Control, Evidence
from schemas import ControlCreate, ControlRead, EvidenceOut, EvidenceCreate
from database import init_db
init_db()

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
@app.post("/evidence/upload", response_model=EvidenceOut)
async def upload_evidence(
    file: UploadFile = File(...),
    control_id: int = Form(...),
    db: Session = Depends(get_db)
):
    filename = file.filename
    file_location = os.path.join(EVIDENCE_UPLOAD_DIR, filename)
    with open(file_location, "wb") as f:
        content = await file.read()
        f.write(content)
    # Check control exists
    control = db.query(Control).filter(Control.id == control_id).first()
    if not control:
        raise HTTPException(status_code=404, detail="Control not found")
    evidence = Evidence(
        filename=filename,
        path=file_location,
        control_id=control_id
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence

@app.get("/evidence/", response_model=List[EvidenceOut])
def list_evidence(db: Session = Depends(get_db)):
    return db.query(Evidence).all()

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

@app.get("/")
def root():
    return {"status": "ok", "service": "compliance-backend"}

@app.get("/health")
def health():
    return {"status": "healthy"}

# Register regulatory API
from api import regulations
app.include_router(regulations.router)


@app.get("/data/regulations")
def data_regulations():
    from database import SessionLocal
    from models import Regulation

    db = SessionLocal()
    try:
        rows = db.query(Regulation).all()
        return [
            {
                "id": r.id,
                "code": r.code,
                "title": r.title,
                "description": r.description,
                "source_url": r.source_url,
            }
            for r in rows
        ]
    finally:
        db.close()


@app.get("/data/controls")
def data_controls():
    from database import SessionLocal
    from models import Control

    db = SessionLocal()
    try:
        rows = db.query(Control).all()
        return [
            {
                "id": c.id,
                "regulation": c.regulation,
                "title": c.title,
                "description": c.description,
                "evidence_types": c.evidence_types,
                "scoring_rules": c.scoring_rules,
                "automation_level": c.automation_level,
                "weight": c.weight,
            }
            for c in rows
        ]
    finally:
        db.close()


@app.post("/data/evidence/upload")
async def data_upload_evidence(control_id: int = Form(...), file: UploadFile = File(...)):
    from pathlib import Path
    from database import SessionLocal
    from models import Control, Evidence

    db = SessionLocal()

    try:
        control = db.query(Control).filter(Control.id == control_id).first()

        if not control:
            return {
                "ok": False,
                "error": "Control not found",
                "control_id": control_id,
                "available_controls": [
                    {"id": c.id, "title": c.title}
                    for c in db.query(Control).limit(20).all()
                ],
            }

        upload_dir = Path(__file__).resolve().parent / "uploaded_files"
        upload_dir.mkdir(exist_ok=True)

        file_path = upload_dir / file.filename
        content = await file.read()
        file_path.write_bytes(content)

        evidence = Evidence(
            control_id=control_id,
            organization_id=1,
            filename=file.filename,
            evidence_type="document",
            content_summary=f"Uploaded evidence file for control: {control.title}",
            validation_score=0.0,
        )

        db.add(evidence)
        db.commit()
        db.refresh(evidence)

        return {
            "ok": True,
            "evidence_id": evidence.id,
            "control_id": control_id,
            "control_title": control.title,
            "filename": file.filename,
            "stored_path": str(file_path),
        }

    finally:
        db.close()


@app.post("/data/evidence/{evidence_id}/analyze")
def analyze_evidence(evidence_id: int):
    from pathlib import Path
    from database import SessionLocal
    from models import Evidence, Control
    from services.evidence_validator import validate_evidence_against_control

    db = SessionLocal()

    try:
        evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()

        if not evidence:
            return {"ok": False, "error": "Evidence not found", "evidence_id": evidence_id}

        control = db.query(Control).filter(Control.id == evidence.control_id).first()

        if not control:
            return {"ok": False, "error": "Linked control not found", "control_id": evidence.control_id}

        file_path = Path(__file__).resolve().parent / "uploaded_files" / evidence.filename

        result = validate_evidence_against_control(
            str(file_path),
            control.title,
            control.description,
        )

        evidence.validation_score = result["validation_score"]
        evidence.confidence_score = result["confidence_score"]
        evidence.missing_requirements = result["missing_requirements"]
        evidence.remediation_recommendation = result["remediation_recommendation"]
        evidence.analysis_status = result["analysis_status"]

        db.commit()
        db.refresh(evidence)

        return {
            "ok": True,
            "evidence_id": evidence.id,
            "control_id": control.id,
            "control_title": control.title,
            "validation_score": evidence.validation_score,
            "confidence_score": evidence.confidence_score,
            "missing_requirements": evidence.missing_requirements,
            "remediation_recommendation": evidence.remediation_recommendation,
            "analysis_status": evidence.analysis_status,
        }

    finally:
        db.close()


@app.get("/data/compliance/nis2-score")
def data_nis2_score():
    from database import SessionLocal
    from models import Control, Evidence, ComplianceScore
    from services.scoring_engine import calculate_nis2_score

    db = SessionLocal()

    try:
        controls = db.query(Control).filter(Control.regulation == "NIS2").all()
        evidence = db.query(Evidence).all()

        evidence_by_control = {}

        for item in evidence:
            evidence_by_control.setdefault(item.control_id, []).append(item)

        result = calculate_nis2_score(controls, evidence_by_control)

        score_record = ComplianceScore(
            organization_id=1,
            regulation="NIS2",
            score=result["overall_score"],
            confidence=0.65,
        )

        db.add(score_record)
        db.commit()

        return result

    finally:
        db.close()


@app.get("/data/reports/nis2")
def data_nis2_report():
    from pathlib import Path
    from database import SessionLocal
    from models import Control, Evidence
    from services.scoring_engine import calculate_nis2_score
    from services.reporting_engine import generate_nis2_report

    db = SessionLocal()

    try:
        controls = db.query(Control).filter(Control.regulation == "NIS2").all()
        evidence = db.query(Evidence).all()

        evidence_by_control = {}

        for item in evidence:
            evidence_by_control.setdefault(item.control_id, []).append(item)

        score_result = calculate_nis2_score(controls, evidence_by_control)
        report = generate_nis2_report(controls, evidence_by_control, score_result)

        reports_dir = Path(__file__).resolve().parent / "reports"
        reports_dir.mkdir(exist_ok=True)

        report_path = reports_dir / "nis2_readiness_report.md"
        report_path.write_text(report)

        return {
            "ok": True,
            "report_path": str(report_path),
            "report_markdown": report,
        }

    finally:
        db.close()

# AGENT_MANAGED_COMPLIANCE_ENDPOINTS
from fastapi import File, Form, UploadFile


@app.get("/")
def root():
    return {"status": "ok", "service": "compliance-backend"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/data/regulations")
def data_regulations():
    from database import SessionLocal
    from models import Regulation
    db = SessionLocal()
    try:
        return [{"id": r.id, "code": r.code, "title": r.title, "description": r.description, "source_url": r.source_url} for r in db.query(Regulation).all()]
    finally:
        db.close()


@app.get("/data/controls")
def data_controls():
    from database import SessionLocal
    from models import Control
    db = SessionLocal()
    try:
        return [{"id": c.id, "regulation": c.regulation, "title": c.title, "description": c.description, "evidence_types": c.evidence_types, "scoring_rules": c.scoring_rules, "automation_level": c.automation_level, "weight": c.weight} for c in db.query(Control).all()]
    finally:
        db.close()


@app.post("/data/evidence/upload")
async def data_upload_evidence(control_id: int = Form(...), file: UploadFile = File(...)):
    from pathlib import Path
    from database import SessionLocal
    from models import Control, Evidence
    db = SessionLocal()
    try:
        control = db.query(Control).filter(Control.id == control_id).first()
        if not control:
            return {"ok": False, "error": "Control not found", "control_id": control_id, "available_controls": [{"id": c.id, "title": c.title} for c in db.query(Control).limit(20).all()]}
        upload_dir = Path(__file__).resolve().parent / "uploaded_files"
        upload_dir.mkdir(exist_ok=True)
        file_path = upload_dir / file.filename
        file_path.write_bytes(await file.read())
        evidence = Evidence(control_id=control_id, organization_id=1, filename=file.filename, evidence_type="document", content_summary=f"Uploaded evidence file for control: {control.title}", validation_score=0.0)
        db.add(evidence)
        db.commit()
        db.refresh(evidence)
        return {"ok": True, "evidence_id": evidence.id, "control_id": control_id, "control_title": control.title, "filename": file.filename, "stored_path": str(file_path)}
    finally:
        db.close()


@app.post("/data/evidence/{evidence_id}/analyze")
def analyze_evidence(evidence_id: int):
    from pathlib import Path
    from database import SessionLocal
    from models import Control, Evidence
    from services.evidence_validator import validate_evidence_against_control
    db = SessionLocal()
    try:
        evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
        if not evidence:
            return {"ok": False, "error": "Evidence not found", "evidence_id": evidence_id}
        control = db.query(Control).filter(Control.id == evidence.control_id).first()
        if not control:
            return {"ok": False, "error": "Linked control not found", "control_id": evidence.control_id}
        file_path = Path(__file__).resolve().parent / "uploaded_files" / evidence.filename
        result = validate_evidence_against_control(str(file_path), control.title, control.description)
        evidence.validation_score = result["validation_score"]
        evidence.confidence_score = result["confidence_score"]
        evidence.missing_requirements = result["missing_requirements"]
        evidence.remediation_recommendation = result["remediation_recommendation"]
        evidence.analysis_status = result["analysis_status"]
        db.commit()
        db.refresh(evidence)
        return {"ok": True, "evidence_id": evidence.id, "control_id": control.id, "control_title": control.title, "validation_score": evidence.validation_score, "confidence_score": evidence.confidence_score, "missing_requirements": evidence.missing_requirements, "remediation_recommendation": evidence.remediation_recommendation, "analysis_status": evidence.analysis_status}
    finally:
        db.close()


@app.get("/data/compliance/nis2-score")
def data_nis2_score():
    from database import SessionLocal
    from models import ComplianceScore, Control, Evidence
    from services.scoring_engine import calculate_nis2_score
    db = SessionLocal()
    try:
        controls = db.query(Control).filter(Control.regulation == "NIS2").all()
        evidence = db.query(Evidence).all()
        evidence_by_control = {}
        for item in evidence:
            evidence_by_control.setdefault(item.control_id, []).append(item)
        result = calculate_nis2_score(controls, evidence_by_control)
        db.add(ComplianceScore(organization_id=1, regulation="NIS2", score=result["overall_score"], confidence=0.65))
        db.commit()
        return result
    finally:
        db.close()


@app.get("/data/reports/nis2")
def data_nis2_report():
    from pathlib import Path
    from database import SessionLocal
    from models import Control, Evidence
    from services.reporting_engine import generate_nis2_report
    from services.scoring_engine import calculate_nis2_score
    db = SessionLocal()
    try:
        controls = db.query(Control).filter(Control.regulation == "NIS2").all()
        evidence = db.query(Evidence).all()
        evidence_by_control = {}
        for item in evidence:
            evidence_by_control.setdefault(item.control_id, []).append(item)
        score_result = calculate_nis2_score(controls, evidence_by_control)
        report = generate_nis2_report(controls, evidence_by_control, score_result)
        reports_dir = Path(__file__).resolve().parent / "reports"
        reports_dir.mkdir(exist_ok=True)
        report_path = reports_dir / "nis2_readiness_report.md"
        report_path.write_text(report)
        return {"ok": True, "report_path": str(report_path), "report_markdown": report}
    finally:
        db.close()



@app.get("/data/legal-articles")
def data_legal_articles():
    from database import SessionLocal
    from models import LegalArticle, Regulation

    db = SessionLocal()

    try:
        rows = (
            db.query(LegalArticle, Regulation)
            .join(Regulation, Regulation.id == LegalArticle.regulation_id)
            .all()
        )

        return [
            {
                "id": article.id,
                "regulation": regulation.code,
                "article_number": article.article_number,
                "title": article.title,
                "text": article.text,
            }
            for article, regulation in rows
        ]

    finally:
        db.close()


@app.get("/data/obligations")
def data_obligations():
    from database import SessionLocal
    from models import LegalArticle, Obligation, Regulation

    db = SessionLocal()

    try:
        rows = (
            db.query(Obligation, LegalArticle, Regulation)
            .join(LegalArticle, LegalArticle.id == Obligation.article_id)
            .join(Regulation, Regulation.id == LegalArticle.regulation_id)
            .all()
        )

        return [
            {
                "id": obligation.id,
                "regulation": regulation.code,
                "article_number": article.article_number,
                "article_title": article.title,
                "obligation_text": obligation.obligation_text,
                "obligation_type": obligation.obligation_type,
                "severity": obligation.severity,
            }
            for obligation, article, regulation in rows
        ]

    finally:
        db.close()


@app.get("/data/control-mappings")
def data_control_mappings():
    from database import SessionLocal
    from models import Control, ControlMapping, Obligation

    db = SessionLocal()

    try:
        rows = (
            db.query(ControlMapping, Control, Obligation)
            .join(Control, Control.id == ControlMapping.control_id)
            .join(Obligation, Obligation.id == ControlMapping.obligation_id)
            .all()
        )

        return [
            {
                "id": mapping.id,
                "control_id": control.id,
                "control_title": control.title,
                "obligation_id": obligation.id,
                "obligation_text": obligation.obligation_text,
                "mapping_confidence": mapping.mapping_confidence,
                "rationale": mapping.rationale,
            }
            for mapping, control, obligation in rows
        ]

    finally:
        db.close()


@app.get("/data/evidence-requirements")
def data_evidence_requirements():
    from database import SessionLocal
    from models import Control, EvidenceRequirement

    db = SessionLocal()

    try:
        rows = (
            db.query(EvidenceRequirement, Control)
            .join(Control, Control.id == EvidenceRequirement.control_id)
            .all()
        )

        return [
            {
                "id": requirement.id,
                "control_id": control.id,
                "control_title": control.title,
                "evidence_type": requirement.evidence_type,
                "description": requirement.description,
                "required": requirement.required,
            }
            for requirement, control in rows
        ]

    finally:
        db.close()


@app.post("/data/organizations")
def create_organization(payload: dict):
    from database import SessionLocal
    from models import Organization

    db = SessionLocal()

    try:
        name = payload.get("name")
        country = payload.get("country", "EU")
        sector = payload.get("sector")
        size = payload.get("size", "SME")

        if not name:
            return {"ok": False, "error": "Organization name is required"}

        existing = db.query(Organization).filter(Organization.name == name).first()

        if existing:
            return {
                "ok": True,
                "organization_id": existing.id,
                "name": existing.name,
                "message": "Organization already exists",
            }

        organization = Organization(
            name=name,
            country=country,
            sector=sector,
            size=size,
        )

        db.add(organization)
        db.commit()
        db.refresh(organization)

        return {
            "ok": True,
            "organization_id": organization.id,
            "name": organization.name,
            "country": organization.country,
            "sector": organization.sector,
            "size": organization.size,
        }

    finally:
        db.close()


@app.get("/data/organizations")
def list_organizations():
    from database import SessionLocal
    from models import Organization

    db = SessionLocal()

    try:
        rows = db.query(Organization).all()

        return [
            {
                "id": row.id,
                "name": row.name,
                "country": row.country,
                "sector": row.sector,
                "size": row.size,
            }
            for row in rows
        ]

    finally:
        db.close()
