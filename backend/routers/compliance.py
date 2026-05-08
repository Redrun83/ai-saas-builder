from fastapi import APIRouter, Depends, File, Form, UploadFile, Query
from sqlalchemy.orm import Session
from pathlib import Path

from database import get_db
from models import Control, Evidence, Regulation, ComplianceScore, LoaderRun, ControlMeta, IntegrationCheck, Crosswalk
from services.evidence_validator import validate_evidence_against_control
from services.scoring_engine import calculate_score
from services.reporting_engine import generate_report
from fastapi import HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from io import BytesIO
from typing import List, Dict, Any

router = APIRouter(prefix="/data", tags=["compliance"])

@router.get("/regulations")
def get_regulations(db: Session = Depends(get_db)):
    return [{"id": r.id, "code": r.code, "title": r.title, "description": r.description, "source_url": r.source_url} for r in db.query(Regulation).all()]

@router.get("/refresh/status")
def get_refresh_status(db: Session = Depends(get_db), regulation: str | None = Query(default=None)):
    kind = f"regulations:{regulation}" if regulation else "regulations"
    last = db.query(LoaderRun).filter(LoaderRun.kind == kind).order_by(LoaderRun.finished_at.desc()).first()
    return {"kind": kind, "last_refreshed_at": last.finished_at.isoformat() + "Z" if last else None}

@router.get("/controls")
def get_controls(db: Session = Depends(get_db), regulation: str | None = Query(default=None)):
    q = db.query(Control)
    if regulation:
        q = q.filter(Control.regulation == regulation)
    controls = q.all()
    meta_by_control = {m.control_id: m for m in db.query(ControlMeta).filter(ControlMeta.control_id.in_([c.id for c in controls])).all()} if controls else {}
    result = []
    for c in controls:
        m = meta_by_control.get(c.id)
        result.append({
            "id": c.id,
            "regulation": c.regulation,
            "title": c.title,
            "description": c.description,
            "evidence_types": c.evidence_types,
            "scoring_rules": c.scoring_rules,
            "automation_level": c.automation_level,
            "weight": c.weight,
            "article": getattr(m, 'article', None),
            "reference_url": getattr(m, 'reference_url', None),
        })
    return result


@router.get("/controls/search")
def search_controls(q: str = Query(...), regulation: str | None = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Control)
    if regulation:
        query = query.filter(Control.regulation == regulation)
    like = f"%{q}%"
    res = query.filter((Control.title.ilike(like)) | (Control.description.ilike(like))).limit(200).all()
    return [{"id": c.id, "title": c.title, "description": c.description, "regulation": c.regulation} for c in res]

@router.post("/evidence/upload")
async def upload_evidence(control_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    control = db.query(Control).filter(Control.id == control_id).first()
    if not control:
        return {"ok": False, "error": "Control not found"}
    upload_dir = Path("uploaded_files")
    upload_dir.mkdir(exist_ok=True)
    file_path = upload_dir / file.filename
    file_path.write_bytes(await file.read())
    evidence = Evidence(control_id=control_id, organization_id=1, filename=file.filename, evidence_type="document")
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return {"ok": True, "evidence_id": evidence.id}

@router.post("/evidence/{evidence_id}/analyze")
def analyze_evidence(evidence_id: int, db: Session = Depends(get_db)):
    evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not evidence:
        return {"ok": False, "error": "Evidence not found"}
    control = db.query(Control).filter(Control.id == evidence.control_id).first()
    file_path = Path("uploaded_files") / evidence.filename
    result = validate_evidence_against_control(str(file_path), control.title, control.description)
    evidence.validation_score = result["validation_score"]
    evidence.confidence_score = result["confidence_score"]
    evidence.missing_requirements = result["missing_requirements"]
    evidence.remediation_recommendation = result["remediation_recommendation"]
    evidence.analysis_status = result["analysis_status"]
    db.commit()
    return {"ok": True, **result}

@router.get("/compliance/score")
def get_score(regulation: str = Query(...), db: Session = Depends(get_db)):
    controls = db.query(Control).filter(Control.regulation == regulation).all()
    evidence = db.query(Evidence).all()
    evidence_by_control = {e.control_id: [e] for e in evidence}
    result = calculate_score(controls, evidence_by_control, regulation)
    return result

@router.get("/reports")
def get_report(regulation: str = Query(...), db: Session = Depends(get_db)):
    controls = db.query(Control).filter(Control.regulation == regulation).all()
    evidence = db.query(Evidence).all()
    evidence_by_control = {e.control_id: [e] for e in evidence}
    score_result = calculate_score(controls, evidence_by_control, regulation)
    report = generate_report(controls, evidence_by_control, score_result)
    return {"report_markdown": report}

@router.get("/evidence")
def list_evidence(db: Session = Depends(get_db), control_id: int | None = Query(default=None)):
    q = db.query(Evidence)
    if control_id:
        q = q.filter(Evidence.control_id == control_id)
    ev = q.order_by(Evidence.created_at.desc()).limit(200).all()
    return [{
        "id": e.id,
        "control_id": e.control_id,
        "filename": e.filename,
        "type": e.evidence_type,
        "owner": e.owner,
        "status": e.status,
        "tags": e.tags,
        "validation_score": e.validation_score,
        "analysis_status": e.analysis_status,
        "created_at": e.created_at.isoformat() + "Z",
    } for e in ev]

@router.patch("/evidence/{evidence_id}")
def update_evidence(evidence_id: int, patch: dict, db: Session = Depends(get_db)):
    e = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not e:
        return {"ok": False, "error": "not found"}
    for f in ["owner", "status", "tags"]:
        if f in patch:
            setattr(e, f, patch[f])
    db.commit()
    return {"ok": True}

@router.get("/reports/pdf")
def get_report_pdf(regulation: str = Query(...), db: Session = Depends(get_db)):
    controls = db.query(Control).filter(Control.regulation == regulation).all()
    evidence = db.query(Evidence).all()
    evidence_by_control = {e.control_id: [e] for e in evidence}
    score_result = calculate_score(controls, evidence_by_control, regulation)
    # gather integration checks and crosswalks
    checks = db.query(IntegrationCheck).all()
    checks_by_control: Dict[int, List[IntegrationCheck]] = {}
    for c in checks:
        checks_by_control.setdefault(c.related_control_id or -1, []).append(c)
    crosswalks = db.query(Crosswalk).filter(Crosswalk.source_reg == regulation).all()
    # minimal context for rendering
    text_report = generate_report(controls, evidence_by_control, score_result)
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        
        def header(title: str, subtitle: str = ""):
            c.setFont("Helvetica-Bold", 22)
            c.drawString(40, height - 80, title)
            if subtitle:
                c.setFont("Helvetica", 12)
                c.drawString(40, height - 100, subtitle)

        def badge(text: str, color):
            c.setFillColor(color)
            c.rect(40, height - 130, 140, 18, fill=True, stroke=False)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 10)
            c.drawString(46, height - 126, text)
            c.setFillColor(colors.black)

        def wrap(text: str, line_len=100) -> List[str]:
            lines = []
            for raw in text.split("\n"):
                i = 0
                while i < len(raw):
                    lines.append(raw[i:i+line_len])
                    i += line_len
            return lines or [""]

        # Cover page
        c.setTitle(f"{regulation} Readiness Report")
        header(f"{regulation} Readiness Report", f"Generated: {score_result['regulation']} • {score_result['overall_score']}% • Status: {score_result['status']}")
        status_color = colors.green if score_result['status'] == 'OK' else (colors.yellow if score_result['status'] == 'WARNING' else colors.red)
        badge(f"STATUS: {score_result['status']}", status_color)
        c.setFont("Helvetica", 12)
        c.drawString(40, height - 170, "Summary:")
        c.setFont("Helvetica", 10)
        y = height - 190
        for line in wrap("This report summarizes control scores, evidence, automated integration checks, and cross-framework mappings."):
            c.drawString(40, y, line)
            y -= 14
        c.showPage()

        # Control sections
        for item in score_result["controls"]:
            ctrl = next((ct for ct in controls if ct.id == item["control_id"]), None)
            c.setFont("Helvetica-Bold", 14)
            c.drawString(40, height - 60, f"Control: {item['title']}")
            c.setFont("Helvetica", 10)
            c.drawString(40, height - 80, f"Score: {item['score']} / Status: {item['status']} / Confidence: {item['confidence']}")
            # Description
            desc = (ctrl.description if ctrl else "") or ""
            y = height - 100
            for line in wrap(desc, 110):
                if y < 60: c.showPage(); y = height - 60
                c.drawString(40, y, line)
                y -= 12
            # Evidence list
            evid = evidence_by_control.get(item["control_id"], [])
            if y < 90: c.showPage(); y = height - 60
            c.setFont("Helvetica-Bold", 11)
            c.drawString(40, y, f"Evidence ({len(evid)}):")
            y -= 16
            c.setFont("Helvetica", 10)
            if not evid:
                c.drawString(40, y, "- None uploaded")
                y -= 14
            else:
                for e in evid:
                    line = f"- {e.filename} | score={e.validation_score} | status={e.analysis_status} | {e.created_at.strftime('%Y-%m-%d')}"
                    for chunk in wrap(line, 110):
                        if y < 60: c.showPage(); y = height - 60
                        c.drawString(40, y, chunk)
                        y -= 12
            # Integration checks
            ck = checks_by_control.get(item["control_id"], [])
            if y < 90: c.showPage(); y = height - 60
            c.setFont("Helvetica-Bold", 11)
            c.drawString(40, y, f"Integration Checks ({len(ck)}):")
            y -= 16
            c.setFont("Helvetica", 10)
            if not ck:
                c.drawString(40, y, "- None")
                y -= 12
            else:
                for ch in ck:
                    line = f"- {ch.integration_name}:{ch.check_key} • {ch.status} • {ch.last_run_at.strftime('%Y-%m-%d') if ch.last_run_at else ''}"
                    for chunk in wrap(line, 110):
                        if y < 60: c.showPage(); y = height - 60
                        c.drawString(40, y, chunk)
                        y -= 12
            c.showPage()

        # Evidence index (appendix)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, height - 60, "Appendix A — Evidence Index")
        y = height - 80
        c.setFont("Helvetica", 10)
        all_evid = sorted(evidence, key=lambda e: (e.control_id, e.created_at))
        for e in all_evid:
            ctrl = next((ct for ct in controls if ct.id == e.control_id), None)
            line = f"[{e.id}] {e.filename} • control={ctrl.title if ctrl else e.control_id} • score={e.validation_score} • {e.created_at.strftime('%Y-%m-%d')}"
            for chunk in wrap(line, 110):
                if y < 60: c.showPage(); y = height - 60
                c.drawString(40, y, chunk)
                y -= 12
        c.showPage()

        # Crosswalk summary
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, height - 60, f"Appendix B — Crosswalk from {regulation}")
        y = height - 80
        c.setFont("Helvetica", 10)
        if not crosswalks:
            c.drawString(40, y, "No crosswalk mappings available.")
        else:
            for x in crosswalks:
                line = f"{x.source_title} → {x.target_reg}: {x.target_title} ({int(x.confidence*100)}%)"
                for chunk in wrap(line, 110):
                    if y < 60: c.showPage(); y = height - 60
                    c.drawString(40, y, chunk)
                    y -= 12
        c.showPage()
        c.save()
        buffer.seek(0)
        filename = f"{regulation.lower()}_readiness_report.pdf"
        return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
    except Exception as e:
        return JSONResponse(status_code=501, content={"ok": False, "error": "PDF engine not available. Install 'reportlab' to enable.", "details": str(e)})