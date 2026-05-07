import json
from database import SessionLocal, init_db
from models import Regulation, Control, AuditLog

NIS2_SOURCE_URL = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32022L2555"

NIS2_CONTROLS = [
    {
        "title": "MFA enforcement",
        "description": "Ensure multi-factor authentication is enforced for privileged and remote access.",
        "evidence_types": ["identity_provider_policy", "mfa_report", "screenshot"],
        "scoring_rules": {"questionnaire": 30, "document": 30, "signal": 40},
        "automation_level": "semi_automated",
        "weight": 1.0,
    },
    {
        "title": "Access management",
        "description": "Maintain joiner, mover, leaver access processes and periodic access reviews.",
        "evidence_types": ["access_review", "iam_policy", "user_export"],
        "scoring_rules": {"questionnaire": 35, "document": 35, "signal": 30},
        "automation_level": "semi_automated",
        "weight": 1.0,
    },
    {
        "title": "Vulnerability scanning",
        "description": "Perform regular vulnerability scanning and track remediation.",
        "evidence_types": ["scanner_report", "patch_report"],
        "scoring_rules": {"questionnaire": 20, "document": 30, "signal": 50},
        "automation_level": "automated",
        "weight": 1.0,
    },
    {
        "title": "Backup and recovery",
        "description": "Maintain tested backup and recovery procedures for critical systems.",
        "evidence_types": ["backup_policy", "restore_test_report"],
        "scoring_rules": {"questionnaire": 30, "document": 50, "signal": 20},
        "automation_level": "semi_automated",
        "weight": 1.0,
    },
    {
        "title": "Logging and monitoring",
        "description": "Collect and monitor security logs for critical systems.",
        "evidence_types": ["logging_policy", "siem_screenshot", "log_retention_config"],
        "scoring_rules": {"questionnaire": 25, "document": 25, "signal": 50},
        "automation_level": "automated",
        "weight": 1.0,
    },
    {
        "title": "Incident response procedures",
        "description": "Define and test cybersecurity incident response procedures.",
        "evidence_types": ["incident_response_plan", "tabletop_report"],
        "scoring_rules": {"questionnaire": 30, "document": 60, "signal": 10},
        "automation_level": "manual",
        "weight": 1.0,
    },
    {
        "title": "Employee cybersecurity awareness",
        "description": "Provide recurring cybersecurity awareness training to employees.",
        "evidence_types": ["training_policy", "training_completion_report"],
        "scoring_rules": {"questionnaire": 30, "document": 40, "signal": 30},
        "automation_level": "semi_automated",
        "weight": 1.0,
    },
    {
        "title": "Asset inventory management",
        "description": "Maintain an accurate inventory of systems, applications, and critical assets.",
        "evidence_types": ["asset_inventory_export", "cmdb_report"],
        "scoring_rules": {"questionnaire": 20, "document": 30, "signal": 50},
        "automation_level": "automated",
        "weight": 1.0,
    },
    {
        "title": "Privileged access control",
        "description": "Restrict, monitor, and regularly review privileged accounts.",
        "evidence_types": ["pam_policy", "admin_user_export", "access_review"],
        "scoring_rules": {"questionnaire": 25, "document": 35, "signal": 40},
        "automation_level": "semi_automated",
        "weight": 1.0,
    },
    {
        "title": "Business continuity planning",
        "description": "Maintain business continuity and disaster recovery planning for critical services.",
        "evidence_types": ["bcp_document", "dr_test_report"],
        "scoring_rules": {"questionnaire": 30, "document": 60, "signal": 10},
        "automation_level": "manual",
        "weight": 1.0,
    },
]


def seed():
    init_db()
    db = SessionLocal()

    regulation = db.query(Regulation).filter(Regulation.code == "NIS2").first()

    if not regulation:
        regulation = Regulation(
            code="NIS2",
            title="Directive (EU) 2022/2555",
            description="EU directive on measures for a high common level of cybersecurity across the Union.",
            source_url=NIS2_SOURCE_URL,
        )
        db.add(regulation)

    for item in NIS2_CONTROLS:
        existing = (
            db.query(Control)
            .filter(Control.regulation == "NIS2")
            .filter(Control.title == item["title"])
            .first()
        )

        if existing:
            existing.description = item["description"]
            existing.evidence_types = json.dumps(item["evidence_types"])
            existing.scoring_rules = json.dumps(item["scoring_rules"])
            existing.automation_level = item["automation_level"]
            existing.weight = item["weight"]
        else:
            db.add(
                Control(
                    regulation="NIS2",
                    title=item["title"],
                    description=item["description"],
                    evidence_types=json.dumps(item["evidence_types"]),
                    scoring_rules=json.dumps(item["scoring_rules"]),
                    automation_level=item["automation_level"],
                    weight=item["weight"],
                )
            )

    db.add(
        AuditLog(
            actor="seed_script",
            action="seed_nis2_controls",
            details="Seeded NIS2 regulation metadata and 10 MVP controls from official EUR-Lex reference.",
        )
    )

    db.commit()
    db.close()
    print("Seeded NIS2 regulation and controls")


if __name__ == "__main__":
    seed()
