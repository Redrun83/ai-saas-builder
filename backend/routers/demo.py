from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pathlib import Path
from datetime import datetime

from database import get_db
from models import Organization, Control, Evidence
from services.evidence_validator import validate_evidence_against_control

router = APIRouter(prefix="/demo", tags=["demo"])

NIS2_SAMPLES = [
    ("Access control and asset management", "grabit_access_rbac.txt", "Our RBAC policy enforces least privilege. Asset inventory maintained quarterly. JML process in place."),
    ("Strong authentication and secure communications", "grabit_auth_mfa_tls.txt", "MFA is enforced for admins and remote access. TLS 1.2+ configured. Encryption in transit."),
    ("Business continuity and disaster recovery", "grabit_bcp_backup.txt", "BCP reviewed annually. Backups tested monthly. RTO 4h, RPO 1h documented."),
    ("Secure development and maintenance", "grabit_sdlc_security.txt", "SDLC includes secure coding. Dependency vulnerability scanning for CVEs. Patch cadence within 14 days."),
    ("Incident handling", "grabit_incident_runbook.txt", "Incident response runbook maintained. Tabletop exercises conducted semi-annually. Escalation matrix defined."),
    ("Cryptography and encryption", "grabit_crypto_policy.txt", "Encryption at rest with AES-256. Keystore rotation every 90 days. TLS certificates managed."),
    # extra variations
    ("Access control and asset management", "grabit_access_review_qtrly.txt", "Quarterly access reviews documented. Asset CMDB reconciled monthly. Least privilege enforced."),
    ("Strong authentication and secure communications", "grabit_mfa_extern_users.txt", "MFA enforced for external users, SSO configured, TLS enforced."),
]

GDPR_SAMPLES = [
    ("Security of processing", "grabit_gdpr_security_processing.txt", "Encryption at rest and in transit, regular restoration tests, access control in place."),
    ("Records of processing activities (ROPA)", "grabit_gdpr_ropa_register.txt", "ROPA maintained in central register with processing purposes and categories."),
    ("Data protection impact assessment (DPIA)", "grabit_gdpr_dpia.txt", "DPIA conducted for high-risk projects with mitigations tracked."),
    ("Data breach notification", "grabit_gdpr_breach_procedure.txt", "Breach notification procedure ensures reporting within 72 hours and communication to data subjects when required."),
    ("Data protection by design and by default", "grabit_gdpr_privacy_by_design.txt", "Privacy by design reviews embedded in SDLC and default settings minimize data."),
]

DORA_SAMPLES = [
    ("ICT incident management", "grabit_dora_incident_mgmt.txt", "Major ICT incident process defined with notification playbooks and escalation."),
    ("Business continuity and backup", "grabit_dora_bcp.txt", "Backups tested quarterly, restore objectives verified; continuity exercises held with third-parties."),
    ("ICT third‑party risk management", "grabit_dora_tprm.txt", "Outsourcing register maintained, contract clauses enforce security and audit rights."),
    ("Digital operational resilience testing", "grabit_dora_testing.txt", "Risk-based testing program with TLPT scoping and remediation tracking."),
]


def _seed_for_samples(db: Session, org_name: str, samples):
    # Ensure organization exists
    org = db.query(Organization).filter(Organization.name == org_name).first()
    if not org:
        org = Organization(name=org_name, country="EU", sector="software", size="SME")
        db.add(org)
        db.commit()
        db.refresh(org)

    upload_dir = Path("uploaded_files")
    upload_dir.mkdir(exist_ok=True)

    created = []
    for title, filename, content in samples:
        ctrl = db.query(Control).filter(Control.title.ilike(f"%{title}%")).first()
        if not ctrl:
            continue
        file_path = upload_dir / filename
        file_path.write_text(content, encoding="utf-8")
        ev = Evidence(control_id=ctrl.id, organization_id=org.id, filename=filename, evidence_type="document")
        db.add(ev)
        db.commit()
        db.refresh(ev)
        # analyze
        result = validate_evidence_against_control(str(file_path), ctrl.title, ctrl.description or "")
        ev.validation_score = result["validation_score"]
        ev.confidence_score = result["confidence_score"]
        ev.missing_requirements = result["missing_requirements"]
        ev.remediation_recommendation = result["remediation_recommendation"]
        ev.analysis_status = result["analysis_status"]
        db.commit()
        created.append({
            "control_id": ctrl.id,
            "control": ctrl.title,
            "filename": filename,
            "score": ev.validation_score,
        })
    return {"ok": True, "organization": org.name, "items": created}


@router.post("/seed/grabit/nis2")
def seed_grabit_nis2(db: Session = Depends(get_db)):
    return _seed_for_samples(db, "GRABIT", NIS2_SAMPLES)


@router.post("/seed/grabit/gdpr")
def seed_grabit_gdpr(db: Session = Depends(get_db)):
    return _seed_for_samples(db, "GRABIT", GDPR_SAMPLES)


@router.post("/seed/grabit/dora")
def seed_grabit_dora(db: Session = Depends(get_db)):
    return _seed_for_samples(db, "GRABIT", DORA_SAMPLES)


@router.post("/seed/grabit/all")
def seed_grabit_all(db: Session = Depends(get_db)):
    res1 = _seed_for_samples(db, "GRABIT", NIS2_SAMPLES)
    res2 = _seed_for_samples(db, "GRABIT", GDPR_SAMPLES)
    res3 = _seed_for_samples(db, "GRABIT", DORA_SAMPLES)
    return {"ok": True, "nis2": len(res1["items"]), "gdpr": len(res2["items"]), "dora": len(res3["items"]) }
