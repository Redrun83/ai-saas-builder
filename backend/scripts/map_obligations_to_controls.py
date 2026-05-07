from database import SessionLocal, init_db
from models import Obligation, Control, ControlMapping, EvidenceRequirement, AuditLog

MAPPINGS = {
    "mfa": "MFA enforcement",
    "multi-factor": "MFA enforcement",
    "access control": "Access management",
    "asset management": "Asset inventory management",
    "business continuity": "Business continuity planning",
    "backup": "Backup and recovery",
    "disaster recovery": "Backup and recovery",
    "incident": "Incident response procedures",
    "vulnerability": "Vulnerability scanning",
    "training": "Employee cybersecurity awareness",
    "cyber hygiene": "Employee cybersecurity awareness",
    "monitor": "Logging and monitoring",
    "logging": "Logging and monitoring",
    "privileged": "Privileged access control",
}

EVIDENCE_REQUIREMENTS = {
    "MFA enforcement": ["MFA policy", "identity provider MFA report", "conditional access screenshot"],
    "Access management": ["access review evidence", "joiner mover leaver process", "IAM user export"],
    "Vulnerability scanning": ["vulnerability scan report", "patch remediation report"],
    "Backup and recovery": ["backup policy", "restore test evidence"],
    "Logging and monitoring": ["logging policy", "SIEM screenshot", "log retention configuration"],
    "Incident response procedures": ["incident response plan", "incident tabletop exercise report"],
    "Employee cybersecurity awareness": ["training policy", "training completion report"],
    "Asset inventory management": ["asset inventory export", "CMDB report"],
    "Privileged access control": ["privileged access policy", "admin account review"],
    "Business continuity planning": ["business continuity plan", "disaster recovery test report"],
}


def find_control_for_obligation(obligation_text, controls):
    text = obligation_text.lower()

    for keyword, title in MAPPINGS.items():
        if keyword in text:
            for control in controls:
                if control.title == title:
                    return control

    return None


def seed_evidence_requirements(db, control):
    requirements = EVIDENCE_REQUIREMENTS.get(control.title, [])

    for requirement in requirements:
        existing = (
            db.query(EvidenceRequirement)
            .filter(EvidenceRequirement.control_id == control.id)
            .filter(EvidenceRequirement.evidence_type == requirement)
            .first()
        )

        if not existing:
            db.add(
                EvidenceRequirement(
                    control_id=control.id,
                    evidence_type=requirement,
                    description=f"Required evidence for {control.title}: {requirement}",
                    required="true",
                )
            )


def map_obligations():
    init_db()
    db = SessionLocal()

    controls = db.query(Control).filter(Control.regulation == "NIS2").all()
    obligations = db.query(Obligation).all()

    mapped_count = 0

    for control in controls:
        seed_evidence_requirements(db, control)

    for obligation in obligations:
        control = find_control_for_obligation(obligation.obligation_text, controls)

        if not control:
            continue

        existing = (
            db.query(ControlMapping)
            .filter(ControlMapping.control_id == control.id)
            .filter(ControlMapping.obligation_id == obligation.id)
            .first()
        )

        if existing:
            continue

        db.add(
            ControlMapping(
                control_id=control.id,
                obligation_id=obligation.id,
                mapping_confidence=0.70,
                rationale=f"Keyword-based MVP mapping from obligation to control: {control.title}",
            )
        )

        mapped_count += 1

    db.add(
        AuditLog(
            actor="map_obligations_to_controls",
            action="map_obligations_to_controls",
            details=f"Mapped {mapped_count} obligations to controls and seeded evidence requirements.",
        )
    )

    db.commit()
    db.close()

    print(f"Mapped {mapped_count} obligations to controls")


if __name__ == "__main__":
    map_obligations()
