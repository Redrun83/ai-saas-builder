import asyncio
from datetime import datetime
from loguru import logger
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Integration, Control, Evidence, IntegrationCheck
from services.checks.aws_checks import run as run_aws
from services.checks.github_checks import run as run_github

CHECK_INTERVAL_SECONDS = 600  # 10 minutes

# Simple mapping: if integration connected, boost these controls
INTEGRATION_CONTROL_KEYWORDS = {
    "AWS": ["Network Security", "Business continuity"],
    "GitHub": ["Secure development", "Vulnerability and patch management"],
    "Okta": ["Access control", "Strong authentication"],
}


def run_once():
    db: Session = SessionLocal()
    try:
        integrations = db.query(Integration).all()
        for integ in integrations:
            if integ.status != "connected":
                continue
            # Run specific providers
            results = []
            if integ.name == "AWS":
                results = run_aws()
            elif integ.name == "GitHub":
                results = run_github(integration_config=integ.config)
            elif integ.name == "Okta":
                # keep simple simulation for Okta (MFA enforcement)
                results = [{
                    "integration_name": "Okta",
                    "check_key": "mfa_policy",
                    "status": "pass",
                    "details": f"Okta simulated MFA policy OK at {datetime.utcnow().isoformat()}Z",
                    "score": 85.0,
                    "related_control_title": "Strong authentication and secure communications",
                }]

            for r in results:
                # map to control by title contains
                title = r.get("related_control_title") or ""
                ctrl = db.query(Control).filter(Control.title.ilike(f"%{title}%")).first() if title else None
                if not ctrl:
                    continue
                # upsert IntegrationCheck
                chk = db.query(IntegrationCheck).filter(
                    IntegrationCheck.integration_name == r["integration_name"],
                    IntegrationCheck.check_key == r["check_key"],
                    IntegrationCheck.related_control_id == ctrl.id,
                ).first()
                if not chk:
                    chk = IntegrationCheck(
                        integration_name=r["integration_name"],
                        check_key=r["check_key"],
                        related_control_id=ctrl.id,
                        status=r["status"],
                        details=r.get("details", ""),
                    )
                    db.add(chk)
                else:
                    chk.status = r["status"]
                    chk.details = r.get("details", "")
                    chk.last_run_at = datetime.utcnow()
                # upsert Evidence signal
                ev = db.query(Evidence).filter(
                    Evidence.control_id == ctrl.id,
                    Evidence.evidence_type == "signal",
                    Evidence.filename == f"{r['integration_name']}-{r['check_key']}",
                ).first()
                if not ev:
                    ev = Evidence(
                        control_id=ctrl.id,
                        organization_id=1,
                        filename=f"{r['integration_name']}-{r['check_key']}",
                        evidence_type="signal",
                        content_summary=r.get("details", "") + f" | {datetime.utcnow().isoformat()}Z",
                        validation_score=float(r.get("score", 0.0)),
                        confidence_score=0.8,
                        analysis_status="automated-check",
                    )
                    db.add(ev)
                else:
                    ev.validation_score = float(r.get("score", 0.0))
                    ev.confidence_score = 0.8
                    ev.analysis_status = "automated-check"
                    ev.content_summary = r.get("details", "") + f" | {datetime.utcnow().isoformat()}Z"
        db.commit()
    except Exception as e:
        logger.error(f"Integration checks failed: {e}")
    finally:
        db.close()


async def loop_checks():
    # run immediately then every interval
    while True:
        run_once()
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
