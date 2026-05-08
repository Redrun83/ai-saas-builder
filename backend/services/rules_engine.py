from datetime import datetime
import json
from typing import Optional
import httpx
from loguru import logger
from sqlalchemy.orm import Session

from config import settings
from models import Control, Evidence, Task

ALERT_THRESHOLD = 60.0  # below = create task and alert


def post_slack(text: str) -> None:
    url = settings.slack_webhook_url
    if not url:
        return
    try:
        httpx.post(url, json={"text": text}, timeout=5.0)
    except Exception as e:
        logger.error(f"Slack post failed: {e}")


def evaluate_and_alert(db: Session, regulation: Optional[str] = None) -> int:
    """Create tasks and alerts for controls with weak evidence (best score < threshold). Returns number of alerts."""
    created = 0
    q = db.query(Control)
    if regulation:
        q = q.filter(Control.regulation == regulation)
    for ctrl in q.all():
        evs = db.query(Evidence).filter(Evidence.control_id == ctrl.id).all()
        best = max([float(e.validation_score or 0.0) for e in evs] or [0.0])
        if best < ALERT_THRESHOLD:
            # upsert task
            existing = db.query(Task).filter(Task.control_id == ctrl.id, Task.status != 'done').first()
            if not existing:
                t = Task(title=f"Improve control: {ctrl.title}", description=f"Best evidence score={best}. Add/strengthen evidence.", owner=None, status="open", regulation=ctrl.regulation, control_id=ctrl.id)
                db.add(t)
                db.commit()
                created += 1
                post_slack(f"⚠️ Control '{ctrl.title}' ({ctrl.regulation}) weak evidence: score={best}. Task created.")
    return created
