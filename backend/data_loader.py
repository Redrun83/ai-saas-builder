import json
from pathlib import Path
from loguru import logger
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Regulation, Control, Risk, Vendor, Integration, Task, LoaderRun, ControlMeta, Crosswalk

DATA_DIR = Path(__file__).parent / "data" / "regulations"


def upsert_regulation_and_controls(db: Session, data: dict):
    code = data["code"].strip()
    title = data.get("title", code)
    source_url = data.get("source_url")

    reg = db.query(Regulation).filter(Regulation.code == code).first()
    if not reg:
        reg = Regulation(code=code, title=title, description=title, source_url=source_url)
        db.add(reg)
        db.commit()
    else:
        # update existing metadata
        reg.title = title
        reg.source_url = source_url
        db.commit()

    # Load controls: We use title as idempotent key within a regulation
    existing_controls = { (c.title.strip().lower()): c for c in db.query(Control).filter(Control.regulation == code).all() }

    created = 0
    updated = 0
    for c in data.get("controls", []):
        key = c["title"].strip().lower()
        if key in existing_controls:
            ctrl = existing_controls[key]
            ctrl.description = c.get("description", ctrl.description)
            ctrl.evidence_types = c.get("evidence_types", ctrl.evidence_types)
            ctrl.automation_level = c.get("automation_level", ctrl.automation_level)
            ctrl.scoring_rules = c.get("scoring_rules", ctrl.scoring_rules or "100")
            ctrl.weight = float(c.get("weight", ctrl.weight or 1.0))
            updated += 1
        else:
            ctrl = Control(
                regulation=code,
                title=c["title"],
                description=c.get("description", ""),
                evidence_types=c.get("evidence_types", "documentation"),
                automation_level=c.get("automation_level", "Low"),
                scoring_rules=c.get("scoring_rules", "100"),
                weight=float(c.get("weight", 1.0)),
            )
            db.add(ctrl)
            created += 1
        # Upsert meta (article/reference_url) if provided
        article = c.get("article")
        ref = c.get("reference_url")
        if article or ref:
            db.flush()  # ensure ctrl.id
            meta = db.query(ControlMeta).filter(ControlMeta.control_id == ctrl.id).first()
            if not meta:
                meta = ControlMeta(control_id=ctrl.id, article=article, reference_url=ref)
                db.add(meta)
            else:
                meta.article = article or meta.article
                meta.reference_url = ref or meta.reference_url
    db.commit()
    logger.info(f"Regulation {code}: created {created}, updated {updated} controls")


def load_all():
    db = SessionLocal()
    try:
        for path in DATA_DIR.glob("*.json"):
            try:
                data = json.loads(path.read_text())
                upsert_regulation_and_controls(db, data)
                # record per-regulation refresh
                code = data.get("code")
                if code:
                    db.add(LoaderRun(kind=f"regulations:{code}"))
                    db.commit()
            except Exception as e:
                logger.error(f"Failed to load {path.name}: {e}")
        # Seed basic risk and vendor samples if empty
        if db.query(Risk).count() == 0:
            db.add_all([
                Risk(title="Ransomware attack risk", severity="high", status="open", owner="CISO"),
                Risk(title="Third-party data breach", severity="medium", status="in_progress", owner="Security"),
            ])
            db.commit()
            logger.info("Seeded sample risks")
        if db.query(Vendor).count() == 0:
            db.add_all([
                Vendor(name="AWS", category="cloud", criticality="high", status="active", risk_score=10.0),
                Vendor(name="GitHub", category="devtools", criticality="high", status="active", risk_score=15.0),
            ])
            db.commit()
            logger.info("Seeded sample vendors")
        if db.query(Integration).count() == 0:
            db.add_all([
                Integration(name="AWS", category="cloud", status="disconnected"),
                Integration(name="GitHub", category="devops", status="disconnected"),
                Integration(name="Google Workspace", category="productivity", status="disconnected"),
                Integration(name="Okta", category="idp", status="disconnected"),
            ])
            db.commit()
            logger.info("Seeded integrations catalog")
        if db.query(Task).count() == 0:
            db.add_all([
                Task(title="Appoint DPO (if required)", description="Assess if DPO is required per GDPR and appoint.", regulation="GDPR", status="open"),
                Task(title="Implement MFA for admins", description="Enforce MFA on privileged accounts.", regulation="NIS2", status="in_progress"),
            ])
            db.commit()
            logger.info("Seeded starter tasks")
        # Seed basic crosswalks if empty
        if db.query(Crosswalk).count() == 0:
            samples = [
                ("NIS2", "Incident handling", "DORA", "ICT incident management", 0.85),
                ("NIS2", "Business continuity and disaster recovery", "DORA", "Business continuity and backup", 0.85),
                ("NIS2", "Access control and asset management", "GDPR", "Security of processing", 0.7),
                ("NIS2", "Supply chain security", "DORA", "ICT third‑party risk management", 0.8),
            ]
            for s_reg, s_title, t_reg, t_title, conf in samples:
                db.add(Crosswalk(source_reg=s_reg, source_title=s_title, target_reg=t_reg, target_title=t_title, confidence=conf))
            db.commit()
            logger.info("Seeded crosswalk mappings")
        # mark successful refresh (global)
        db.add(LoaderRun(kind="regulations"))
        db.commit()
    finally:
        db.close()
