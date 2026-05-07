from pathlib import Path

KEYWORDS_BY_CONTROL = {
    "mfa enforcement": ["mfa", "multi-factor", "2fa", "authenticator", "conditional access"],
    "access management": ["access review", "joiner", "mover", "leaver", "least privilege"],
    "vulnerability scanning": ["vulnerability", "scan", "patch", "cve", "remediation"],
    "backup and recovery": ["backup", "restore", "recovery", "rpo", "rto"],
    "logging and monitoring": ["logs", "monitoring", "siem", "alert", "retention"],
    "incident response procedures": ["incident", "response", "escalation", "tabletop"],
    "employee cybersecurity awareness": ["training", "awareness", "phishing", "employees"],
    "asset inventory management": ["asset", "inventory", "cmdb", "device", "system"],
    "privileged access control": ["privileged", "admin", "pam", "administrator"],
    "business continuity planning": ["business continuity", "bcp", "disaster recovery", "continuity"],
}


def validate_evidence_against_control(file_path: str, control_title: str, control_description: str) -> dict:
    path = Path(file_path)
    if not path.exists():
        return {"validation_score": 0.0, "confidence_score": 0.0, "missing_requirements": "Evidence file was not found.", "remediation_recommendation": "Upload a valid evidence document.", "analysis_status": "failed"}
    text = path.read_text(errors="ignore").lower()
    keywords = KEYWORDS_BY_CONTROL.get(control_title.lower(), [])
    matches = [kw for kw in keywords if kw in text]
    score = round((len(matches) / len(keywords)) * 100, 2) if keywords else 30.0
    missing = [kw for kw in keywords if kw not in text]
    if score >= 80:
        recommendation = "Evidence appears strong. Keep it current and reviewed periodically."
    elif score >= 50:
        recommendation = "Evidence is partially aligned. Add missing details and responsibilities."
    else:
        recommendation = "Evidence is weak. Upload stronger policy, report, screenshot, or export."
    return {"validation_score": score, "confidence_score": 0.65 if score > 0 else 0.3, "missing_requirements": ", ".join(missing) if missing else "None detected in keyword validation.", "remediation_recommendation": recommendation, "analysis_status": "completed"}
