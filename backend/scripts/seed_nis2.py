import json
from database import SessionLocal, init_db
from models import AuditLog, Control, Regulation

NIS2_SOURCE_URL = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32022L2555"
NIS2_CONTROLS = [
  {
    "title": "MFA enforcement",
    "description": "Ensure multi-factor authentication is enforced for privileged and remote access.",
    "automation_level": "semi_automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Access management",
    "description": "Maintain joiner, mover, leaver access processes and periodic access reviews.",
    "automation_level": "semi_automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Vulnerability scanning",
    "description": "Perform regular vulnerability scanning and track remediation.",
    "automation_level": "automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Backup and recovery",
    "description": "Maintain tested backup and recovery procedures for critical systems.",
    "automation_level": "semi_automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Logging and monitoring",
    "description": "Collect and monitor security logs for critical systems.",
    "automation_level": "automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Incident response procedures",
    "description": "Define and test cybersecurity incident response procedures.",
    "automation_level": "manual",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Employee cybersecurity awareness",
    "description": "Provide recurring cybersecurity awareness training to employees.",
    "automation_level": "semi_automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Asset inventory management",
    "description": "Maintain an accurate inventory of systems, applications, and critical assets.",
    "automation_level": "automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Privileged access control",
    "description": "Restrict, monitor, and regularly review privileged accounts.",
    "automation_level": "semi_automated",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  },
  {
    "title": "Business continuity planning",
    "description": "Maintain business continuity and disaster recovery planning for critical services.",
    "automation_level": "manual",
    "evidence_types": [
      "policy",
      "report",
      "screenshot",
      "configuration_export"
    ],
    "scoring_rules": {
      "questionnaire": 30,
      "document": 40,
      "signal": 30
    },
    "weight": 1.0
  }
]


def seed():
    init_db()
    db = SessionLocal()
    regulation = db.query(Regulation).filter(Regulation.code == "NIS2").first()
    if not regulation:
        db.add(Regulation(code="NIS2", title="Directive (EU) 2022/2555", description="EU directive on measures for a high common level of cybersecurity across the Union.", source_url=NIS2_SOURCE_URL))
    for item in NIS2_CONTROLS:
        existing = db.query(Control).filter(Control.regulation == "NIS2").filter(Control.title == item["title"]).first()
        if existing:
            existing.description = item["description"]
            existing.evidence_types = json.dumps(item["evidence_types"])
            existing.scoring_rules = json.dumps(item["scoring_rules"])
            existing.automation_level = item["automation_level"]
            existing.weight = item["weight"]
        else:
            db.add(Control(regulation="NIS2", title=item["title"], description=item["description"], evidence_types=json.dumps(item["evidence_types"]), scoring_rules=json.dumps(item["scoring_rules"]), automation_level=item["automation_level"], weight=item["weight"]))
    db.add(AuditLog(actor="seed_script", action="seed_nis2_controls", details="Seeded NIS2 regulation and 10 MVP controls."))
    db.commit()
    db.close()
    print("Seeded NIS2 regulation and controls")


if __name__ == "__main__":
    seed()
