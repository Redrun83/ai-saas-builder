import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path.cwd()
LOG_DIR = ROOT / "agent_logs"
LOG_DIR.mkdir(exist_ok=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1")
MODE = os.getenv("AGENT_MODE", "safe")  # safe | autonomous
COMMAND_TIMEOUT = int(os.getenv("AGENT_COMMAND_TIMEOUT", "300"))
MAX_RETRIES = int(os.getenv("AGENT_MAX_RETRIES", "2"))
AUTO_FIX = os.getenv("AGENT_AUTO_FIX", "true").lower() == "true"
RUN_LLM = os.getenv("AGENT_RUN_LLM", "false").lower() == "true"
APPLY_TERRAFORM = os.getenv("AGENT_APPLY_TERRAFORM", "false").lower() == "true"
PUSH_IMAGES = os.getenv("AGENT_PUSH_IMAGES", "false").lower() == "true"
COMMIT_CHANGES = os.getenv("AGENT_COMMIT_CHANGES", "false").lower() == "true"

AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
AWS_ACCOUNT_ID = os.getenv("AWS_ACCOUNT_ID", "474504477795")
ECR_REGISTRY = os.getenv("ECR_REGISTRY", f"{AWS_ACCOUNT_ID}.dkr.ecr.{AWS_REGION}.amazonaws.com")
BACKEND_ECR_REPO = os.getenv("BACKEND_ECR_REPO", f"{ECR_REGISTRY}/compliance-backend")
ECS_CLUSTER = os.getenv("ECS_CLUSTER", "compliance-mvp-cluster")
ECS_BACKEND_SERVICE = os.getenv("ECS_BACKEND_SERVICE", "compliance-backend")

PROJECT_PROFILE = os.getenv("AGENT_PROJECT_PROFILE", "compliance-copilot")
BACKEND_DIR = Path(os.getenv("BACKEND_DIR", "backend"))
FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", "frontend"))
TERRAFORM_DIR_NAME = os.getenv("TERRAFORM_DIR", "infra")

USER_PROMPT = os.getenv(
    "AGENT_USER_PROMPT",
    """
Build and update Compliance Copilot for SMEs, an AI-powered Micro-RegTech SaaS focused first on NIS2 compliance for EU SMEs.
Preserve existing AWS baseline. Do not recreate ECR, ECS, S3, IAM, VPC, or security groups.
Use SQLite locally and in ECS until managed PostgreSQL is explicitly configured.
Use official EU sources as source of truth; LLM is only parser, mapper, verifier, and summarizer.
Produce executable code, not pseudocode.
""".strip(),
)

client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

NIS2_SOURCE_URL = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32022L2555"
NIS2_CONTROLS = [
    ("MFA enforcement", "Ensure multi-factor authentication is enforced for privileged and remote access.", "semi_automated"),
    ("Access management", "Maintain joiner, mover, leaver access processes and periodic access reviews.", "semi_automated"),
    ("Vulnerability scanning", "Perform regular vulnerability scanning and track remediation.", "automated"),
    ("Backup and recovery", "Maintain tested backup and recovery procedures for critical systems.", "semi_automated"),
    ("Logging and monitoring", "Collect and monitor security logs for critical systems.", "automated"),
    ("Incident response procedures", "Define and test cybersecurity incident response procedures.", "manual"),
    ("Employee cybersecurity awareness", "Provide recurring cybersecurity awareness training to employees.", "semi_automated"),
    ("Asset inventory management", "Maintain an accurate inventory of systems, applications, and critical assets.", "automated"),
    ("Privileged access control", "Restrict, monitor, and regularly review privileged accounts.", "semi_automated"),
    ("Business continuity planning", "Maintain business continuity and disaster recovery planning for critical services.", "manual"),
]

ALLOWED_COMMAND_PREFIXES = [
    "git status",
    "git add",
    "git commit",
    "git push",
    "terraform fmt",
    "terraform init",
    "terraform validate",
    "terraform plan",
    "terraform apply",
    "terraform output",
    "terraform show",
    "docker build",
    "docker buildx",
    "docker tag",
    "docker push",
    "docker run",
    "docker compose",
    "aws configure get region",
    "aws configure set region",
    "aws sts get-caller-identity",
    "aws ecr get-login-password",
    "aws ecr describe-repositories",
    "aws ecs update-service",
    "aws ecs describe-services",
    "aws ecs list-tasks",
    "aws ecs describe-tasks",
    "aws ec2 describe-network-interfaces",
    "aws logs describe-log-streams",
    "aws logs get-log-events",
    "python",
    "python3",
    "pip",
    "npm",
    "ls",
    "cat",
    "mkdir",
    "find",
]

BLOCKED_PATTERNS = [
    "rm -rf /",
    "rm -rf ~",
    "terraform destroy",
    "aws iam delete",
    "aws organizations",
    "aws account",
    "aws billing",
    "aws budgets delete",
    "aws s3 rm",
    "aws rds delete",
    "aws ec2 terminate",
    "chmod 777",
    "sudo",
]

FILES_TO_PROTECT = {
    "agent.py",
    ".env",
    "terraform.tfvars",
    "infra/terraform.tfvars",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(message: Any) -> None:
    line = f"[{now_iso()}] {message}"
    print(line)
    with open(LOG_DIR / "agent.log", "a", encoding="utf-8") as file:
        file.write(line + "\n")


def read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def save_json(name: str, data: Any) -> None:
    with open(LOG_DIR / name, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def backup_file(path: Path) -> None:
    if not path.exists():
        return
    rel = str(path.relative_to(ROOT)).replace("/", "__")
    backup = LOG_DIR / f"backup_{rel}_{int(time.time())}"
    write_text(backup, read_text(path))
    log(f"Backed up {path.relative_to(ROOT)}")


def normalize_command_for_allowlist(command: str) -> str:
    parts = command.strip().split()
    while parts and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*$", parts[0]):
        parts.pop(0)
    return " ".join(parts)


def command_is_allowed(command: str) -> tuple[bool, str]:
    for blocked in BLOCKED_PATTERNS:
        if blocked in command:
            return False, f"Blocked dangerous pattern: {blocked}"

    normalized_command = normalize_command_for_allowlist(command)

    for prefix in ALLOWED_COMMAND_PREFIXES:
        if normalized_command.startswith(prefix):
            return True, ""

    return False, "Command is not allowlisted"


def run_command(
    command: str,
    cwd: Path = ROOT,
    allow_apply: bool = False,
    allow_push: bool = False,
    allow_failure: bool = True,
) -> dict[str, Any]:
    command = command.strip()
    allowed, reason = command_is_allowed(command)
    if not allowed:
        raise RuntimeError(f"{reason}: {command}")
    if command.startswith("terraform apply") and not allow_apply:
        raise RuntimeError("terraform apply is blocked unless allow_apply=True")
    if command.startswith("docker push") and not allow_push:
        raise RuntimeError("docker push is blocked unless allow_push=True")
    if command.startswith("terraform plan") and "-input=false" not in command:
        command += " -input=false"
    if command.startswith("terraform apply") and "-input=false" not in command:
        command += " -input=false"

    env = os.environ.copy()
    env["AWS_PAGER"] = ""

    log(f"Running command: {command}")
    try:
        result = subprocess.run(
            command,
            cwd=str(cwd),
            shell=True,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
            env=env,
        )
        output = {
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except subprocess.TimeoutExpired:
        output = {
            "command": command,
            "returncode": 124,
            "stdout": "",
            "stderr": f"Command timed out after {COMMAND_TIMEOUT} seconds",
        }

    log(f"Exit code: {output['returncode']}")
    if output["stdout"]:
        log(output["stdout"][:3000])
    if output["stderr"]:
        log(output["stderr"][:3000])
    if output["returncode"] != 0 and not allow_failure:
        raise RuntimeError(f"Command failed: {command}\n{output['stderr']}")
    return output


def ensure_gitignore() -> None:
    content = """# Python
.venv/
__pycache__/
*.pyc
*.pyo
*.pyd

# Agent
agent_logs/

# Terraform in infra/
infra/.terraform/
infra/*.tfstate
infra/*.tfstate.*
infra/*.tfplan
infra/tfplan*
infra/.terraform.lock.hcl

# Env
.env
*.env

# Node
node_modules/
.next/
dist/
build/

# Runtime-generated local data
backend/uploaded_files/
backend/reports/

# macOS
.DS_Store
"""
    write_text(ROOT / ".gitignore", content)


def find_terraform_dir() -> Path | None:
    preferred = ROOT / TERRAFORM_DIR_NAME
    if preferred.exists():
        return preferred
    for candidate in [ROOT / "infra", ROOT / "terraform"]:
        if candidate.exists():
            return candidate
    return None


def ensure_aws_region() -> None:
    if not shutil.which("aws"):
        log("AWS CLI not found; skipping AWS checks.")
        return
    region = run_command("aws configure get region")["stdout"].strip()
    if not region:
        run_command(f"aws configure set region {AWS_REGION}")
    run_command("aws sts get-caller-identity")


def ensure_backend_requirements() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    path = backend / "requirements.txt"
    required = ["fastapi", "uvicorn[standard]", "sqlalchemy", "pydantic", "python-multipart", "email-validator"]
    lines = [line.strip() for line in read_text(path).splitlines() if line.strip()]
    normalized = {line.lower().split("==")[0].split("[")[0] for line in lines}
    changed = False
    for item in required:
        key = item.lower().split("[")[0]
        if key not in normalized:
            lines.append(item)
            changed = True
    if changed or not path.exists():
        if path.exists():
            backup_file(path)
        write_text(path, "\n".join(lines) + "\n")


def ensure_backend_dockerfile() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    content = """FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
    path = backend / "Dockerfile"
    if read_text(path) != content:
        if path.exists():
            backup_file(path)
        write_text(path, content)


def ensure_database_py() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    content = """import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SQLITE_PATH = BASE_DIR / "compliance_copilot.db"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH}")

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def init_db():
    import models  # noqa: F401
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
"""
    path = backend / "database.py"
    if read_text(path) != content:
        if path.exists():
            backup_file(path)
        write_text(path, content)


def ensure_models_py() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    content = """from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from database import Base


class Regulation(Base):
    __tablename__ = "regulations"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True)
    title = Column(String)
    description = Column(Text)
    source_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class RegulationVersion(Base):
    __tablename__ = "regulation_versions"
    id = Column(Integer, primary_key=True, index=True)
    regulation_id = Column(Integer, index=True)
    version = Column(String, default="initial")
    celex_id = Column(String, nullable=True)
    source_url = Column(String, nullable=True)
    effective_date = Column(String, nullable=True)
    last_checked_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class LegalArticle(Base):
    __tablename__ = "legal_articles"
    id = Column(Integer, primary_key=True, index=True)
    regulation_id = Column(Integer, index=True)
    article_number = Column(String)
    title = Column(String)
    text = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Obligation(Base):
    __tablename__ = "obligations"
    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, index=True)
    obligation_text = Column(Text)
    obligation_type = Column(String, default="organizational")
    target_entity = Column(String, default="essential_or_important_entity")
    severity = Column(String, default="medium")
    created_at = Column(DateTime, default=datetime.utcnow)


class Control(Base):
    __tablename__ = "controls"
    id = Column(Integer, primary_key=True, index=True)
    regulation = Column(String, index=True)
    title = Column(String)
    description = Column(Text)
    evidence_types = Column(Text)
    scoring_rules = Column(Text)
    automation_level = Column(String, default="manual")
    weight = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class ControlMapping(Base):
    __tablename__ = "control_mappings"
    id = Column(Integer, primary_key=True, index=True)
    control_id = Column(Integer, index=True)
    obligation_id = Column(Integer, index=True)
    mapping_confidence = Column(Float, default=0.75)
    rationale = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class EvidenceRequirement(Base):
    __tablename__ = "evidence_requirements"
    id = Column(Integer, primary_key=True, index=True)
    control_id = Column(Integer, index=True)
    evidence_type = Column(String)
    description = Column(Text)
    required = Column(String, default="true")
    created_at = Column(DateTime, default=datetime.utcnow)


class Evidence(Base):
    __tablename__ = "evidence"
    id = Column(Integer, primary_key=True, index=True)
    control_id = Column(Integer, index=True)
    organization_id = Column(Integer, index=True, nullable=True)
    filename = Column(String)
    evidence_type = Column(String)
    content_summary = Column(Text, nullable=True)
    validation_score = Column(Float, default=0.0)
    missing_requirements = Column(Text, nullable=True)
    confidence_score = Column(Float, default=0.0)
    remediation_recommendation = Column(Text, nullable=True)
    analysis_status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class ComplianceScore(Base):
    __tablename__ = "compliance_scores"
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, index=True, nullable=True)
    regulation = Column(String, index=True)
    score = Column(Float, default=0.0)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String, default="system")
    action = Column(String)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
"""
    path = backend / "models.py"
    if read_text(path) != content:
        if path.exists():
            backup_file(path)
        write_text(path, content)


def fix_backend_imports_and_cache() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    for cache in backend.rglob("__pycache__"):
        if cache.is_dir():
            shutil.rmtree(cache)
    replacements = {
        "from .models": "from models",
        "from .database": "from database",
        "from .schemas": "from schemas",
        "from .crud": "from crud",
        "from ..models": "from models",
        "from ..database": "from database",
        "from backend.database import SessionLocal": "from database import SessionLocal",
        "from backend import models, schemas": "import models, schemas",
        "from backend import models": "import models",
        "from backend.api import regulations": "from api import regulations",
        "from backend.api": "from api",
        "import backend.api": "import api",
        "orm_mode = True": "from_attributes = True",
    }
    for py_file in backend.rglob("*.py"):
        text = read_text(py_file)
        new_text = text
        for old, new in replacements.items():
            new_text = new_text.replace(old, new)
        new_text = re.sub(r"from backend\.", "from ", new_text)
        new_text = re.sub(r"import backend\.", "import ", new_text)
        if new_text != text:
            backup_file(py_file)
            write_text(py_file, new_text)


def ensure_services() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    services = backend / "services"
    services.mkdir(exist_ok=True)
    write_text(
        services / "evidence_validator.py",
        '''from pathlib import Path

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
''',
    )
    write_text(
        services / "scoring_engine.py",
        '''def calculate_control_status(score: float) -> str:
    if score >= 80:
        return "OK"
    if score >= 50:
        return "WARNING"
    return "FAIL"


def calculate_nis2_score(controls, evidence_by_control):
    results = []
    total_weight = 0.0
    weighted_score = 0.0
    for control in controls:
        evidence_items = evidence_by_control.get(control.id, [])
        if evidence_items:
            best_score = max(float(e.validation_score or 0.0) for e in evidence_items)
            confidence = max(float(e.confidence_score or 0.0) for e in evidence_items)
        else:
            best_score = 0.0
            confidence = 0.0
        weight = float(control.weight or 1.0)
        total_weight += weight
        weighted_score += best_score * weight
        results.append({"control_id": control.id, "title": control.title, "score": round(best_score, 2), "confidence": round(confidence, 2), "status": calculate_control_status(best_score), "evidence_count": len(evidence_items)})
    overall = round(weighted_score / total_weight, 2) if total_weight else 0.0
    return {"regulation": "NIS2", "overall_score": overall, "status": calculate_control_status(overall), "controls": results}
''',
    )
    write_text(
        services / "reporting_engine.py",
        '''from datetime import datetime


def generate_nis2_report(controls, evidence_by_control, score_result):
    lines = ["# NIS2 Readiness Report", "", f"Generated at: {datetime.utcnow().isoformat()} UTC", "", f"Overall score: {score_result['overall_score']}/100", f"Overall status: {score_result['status']}", "", "## Control Results", ""]
    for item in score_result["controls"]:
        evidence_items = evidence_by_control.get(item["control_id"], [])
        lines += [f"### {item['title']}", "", f"- Score: {item['score']}/100", f"- Status: {item['status']}", f"- Confidence: {item['confidence']}", f"- Evidence count: {item['evidence_count']}"]
        if evidence_items:
            lines.append("- Evidence:")
            for e in evidence_items:
                lines.append(f"  - {e.filename} | score={e.validation_score} | status={e.analysis_status}")
                if e.missing_requirements:
                    lines.append(f"    - Missing: {e.missing_requirements}")
                if e.remediation_recommendation:
                    lines.append(f"    - Recommendation: {e.remediation_recommendation}")
        else:
            lines.append("- Evidence: none uploaded")
            lines.append("- Recommendation: Upload policy, configuration export, screenshot, or report for this control.")
        lines.append("")
    return "\n".join(lines)
''',
    )


def ensure_seed_script() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    scripts = backend / "scripts"
    scripts.mkdir(exist_ok=True)
    controls = [
        {
            "title": title,
            "description": description,
            "automation_level": level,
            "evidence_types": ["policy", "report", "screenshot", "configuration_export"],
            "scoring_rules": {"questionnaire": 30, "document": 40, "signal": 30},
            "weight": 1.0,
        }
        for title, description, level in NIS2_CONTROLS
    ]
    content = f'''import json
from database import SessionLocal, init_db
from models import AuditLog, Control, Regulation

NIS2_SOURCE_URL = "{NIS2_SOURCE_URL}"
NIS2_CONTROLS = {json.dumps(controls, indent=2)}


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
'''
    write_text(scripts / "seed_nis2.py", content)


def ensure_main_endpoints() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    path = backend / "main.py"
    if not path.exists():
        write_text(path, "from fastapi import FastAPI\n\napp = FastAPI()\n")
    text = read_text(path)
    if "from fastapi.middleware.cors import CORSMiddleware" not in text:
        text = "from fastapi.middleware.cors import CORSMiddleware\n" + text
    if "app = FastAPI" not in text:
        text = "from fastapi import FastAPI\napp = FastAPI()\n" + text
    if "app.add_middleware(" not in text:
        text = text.replace(
            "app = FastAPI()",
            'app = FastAPI()\n\napp.add_middleware(\n    CORSMiddleware,\n    allow_origins=["*"],\n    allow_credentials=True,\n    allow_methods=["*"],\n    allow_headers=["*"],\n)',
        )
    marker = "# AGENT_MANAGED_COMPLIANCE_ENDPOINTS"
    block = '''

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
'''
    if marker in text:
        text = text.split(marker)[0].rstrip() + block
    else:
        text = text.rstrip() + block
    write_text(path, text + "\n")


def ensure_frontend() -> None:
    frontend = ROOT / FRONTEND_DIR
    if not frontend.exists():
        return
    src = frontend / "src"
    src.mkdir(parents=True, exist_ok=True)
    if not (frontend / "package.json").exists():
        write_text(
            frontend / "package.json",
            json.dumps(
                {
                    "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
                    "dependencies": {"@vitejs/plugin-react": "latest", "vite": "latest", "react": "latest", "react-dom": "latest"},
                    "devDependencies": {},
                },
                indent=2,
            ),
        )
    if not (frontend / "index.html").exists():
        write_text(frontend / "index.html", '<!doctype html><html><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>Compliance Copilot</title></head><body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>')
    write_text(src / "main.jsx", 'import React from "react";\nimport ReactDOM from "react-dom/client";\nimport App from "./App.jsx";\nimport "./App.css";\n\nReactDOM.createRoot(document.getElementById("root")).render(<React.StrictMode><App /></React.StrictMode>);\n')
    write_text(src / "App.jsx", FRONTEND_APP_JSX)
    write_text(src / "App.css", FRONTEND_CSS)


FRONTEND_APP_JSX = r'''import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function Badge({ status }) {
  return <span className={`badge ${String(status || "").toLowerCase()}`}>{status || "UNKNOWN"}</span>;
}

export default function App() {
  const [controls, setControls] = useState([]);
  const [score, setScore] = useState(null);
  const [report, setReport] = useState("");
  const [selectedControlId, setSelectedControlId] = useState("");
  const [file, setFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);

  async function loadData() {
    setControls(await (await fetch(`${API_BASE}/data/controls`)).json());
    setScore(await (await fetch(`${API_BASE}/data/compliance/nis2-score`)).json());
    const reportData = await (await fetch(`${API_BASE}/data/reports/nis2`)).json();
    setReport(reportData.report_markdown || "");
  }

  async function uploadEvidence(event) {
    event.preventDefault();
    if (!selectedControlId || !file) {
      alert("Select a control and choose a file first.");
      return;
    }
    const formData = new FormData();
    formData.append("control_id", selectedControlId);
    formData.append("file", file);
    const uploadData = await (await fetch(`${API_BASE}/data/evidence/upload`, { method: "POST", body: formData })).json();
    if (uploadData.ok && uploadData.evidence_id) {
      const analyzeData = await (await fetch(`${API_BASE}/data/evidence/${uploadData.evidence_id}/analyze`, { method: "POST" })).json();
      setAnalysisResult(analyzeData);
      await loadData();
    } else {
      setAnalysisResult(uploadData);
    }
  }

  useEffect(() => { loadData(); }, []);

  return <main className="app">
    <header className="hero"><div><p className="eyebrow">Micro-RegTech SaaS</p><h1>Compliance Copilot for SMEs</h1><p className="subtitle">Continuous NIS2 readiness scoring, evidence validation, and audit-ready reporting.</p></div><div className="score-card"><span>NIS2 Readiness</span><strong>{score ? score.overall_score : "-"}%</strong><Badge status={score?.status} /></div></header>
    <section className="grid"><div className="card"><h2>Upload Evidence</h2><form onSubmit={uploadEvidence} className="upload-form"><select value={selectedControlId} onChange={(e) => setSelectedControlId(e.target.value)}><option value="">Select control</option>{controls.map((c) => <option key={c.id} value={c.id}>{c.id} - {c.title}</option>)}</select><input type="file" onChange={(e) => setFile(e.target.files[0])} /><button type="submit">Upload and Analyze</button></form>{analysisResult && <pre className="debug">{JSON.stringify(analysisResult, null, 2)}</pre>}</div><div className="card"><h2>Control Status</h2><div className="control-list">{score?.controls?.map((c) => <div className="control-row" key={c.control_id}><div><strong>{c.title}</strong><span>{c.evidence_count} evidence item(s)</span></div><div><strong>{c.score}/100</strong><Badge status={c.status} /></div></div>)}</div></div></section>
    <section className="card"><h2>NIS2 Controls</h2><table><thead><tr><th>ID</th><th>Control</th><th>Regulation</th><th>Automation</th></tr></thead><tbody>{controls.map((c) => <tr key={c.id}><td>{c.id}</td><td>{c.title}</td><td>{c.regulation}</td><td>{c.automation_level}</td></tr>)}</tbody></table></section>
    <section className="card"><h2>Audit Report</h2><pre className="report">{report}</pre></section>
  </main>;
}
'''

FRONTEND_CSS = r''':root{font-family:Inter,Arial,sans-serif;color:#111827;background:#f3f4f6}body{margin:0;background:#f3f4f6}.app{max-width:1180px;margin:0 auto;padding:32px}.hero{display:flex;justify-content:space-between;gap:24px;align-items:stretch;margin-bottom:24px}.eyebrow{text-transform:uppercase;letter-spacing:.12em;color:#4f46e5;font-weight:700;font-size:12px}h1{font-size:44px;margin:0}.subtitle{max-width:680px;color:#4b5563;font-size:18px}.score-card,.card{background:white;border-radius:18px;padding:24px;box-shadow:0 8px 24px rgba(15,23,42,.08)}.score-card{min-width:230px;display:flex;flex-direction:column;justify-content:center}.score-card span{color:#6b7280}.score-card strong{font-size:56px;margin:8px 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}.card{margin-bottom:24px}.upload-form{display:grid;gap:12px}select,input,button{padding:12px;border-radius:10px;border:1px solid #d1d5db}button{background:#4f46e5;color:white;font-weight:700;cursor:pointer}.badge{display:inline-block;padding:5px 10px;border-radius:999px;font-size:12px;font-weight:800;background:#e5e7eb}.badge.ok{background:#dcfce7;color:#166534}.badge.warning{background:#fef3c7;color:#92400e}.badge.fail{background:#fee2e2;color:#991b1b}.control-list{display:grid;gap:12px}.control-row{display:flex;justify-content:space-between;gap:16px;padding:14px;border:1px solid #e5e7eb;border-radius:12px}.control-row span{display:block;color:#6b7280;font-size:13px;margin-top:4px}table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #e5e7eb;padding:12px;text-align:left}.debug,.report{background:#111827;color:#e5e7eb;border-radius:12px;padding:16px;overflow:auto;white-space:pre-wrap}@media(max-width:850px){.hero,.grid{grid-template-columns:1fr;display:grid}h1{font-size:34px}}
'''


def find_matching_brace(text: str, open_brace_index: int) -> int:
    depth = 0
    in_string = False
    escaped = False
    for index in range(open_brace_index, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
    return -1


def terraform_block_signature(header: str) -> tuple[str, str, str] | None:
    compact = " ".join(header.strip().split())
    if re.match(r"terraform\s*\{", compact):
        return ("terraform", "root", "root")
    for pattern, kind in [
        (r'provider\s+"([^"]+)"\s*\{', "provider"),
        (r'variable\s+"([^"]+)"\s*\{', "variable"),
        (r'output\s+"([^"]+)"\s*\{', "output"),
    ]:
        match = re.match(pattern, compact)
        if match:
            return (kind, match.group(1), "default")
    match = re.match(r'(data|resource)\s+"([^"]+)"\s+"([^"]+)"\s*\{', compact)
    if match:
        return (match.group(1), match.group(2), match.group(3))
    return None


def extract_terraform_blocks(text: str) -> list[dict[str, Any]]:
    pattern = re.compile(r'(?m)^(terraform\s*\{|provider\s+"[^"]+"\s*\{|data\s+"[^"]+"\s+"[^"]+"\s*\{|resource\s+"[^"]+"\s+"[^"]+"\s*\{|variable\s+"[^"]+"\s*\{|output\s+"[^"]+"\s*\{)')
    blocks = []
    for match in pattern.finditer(text):
        start = match.start()
        open_brace = text.find("{", start)
        end = find_matching_brace(text, open_brace)
        if end == -1:
            continue
        signature = terraform_block_signature(match.group(1))
        if signature:
            blocks.append({"start": start, "end": end + 1, "signature": signature})
    return blocks


def dedupe_terraform(terraform_dir: Path | None) -> None:
    if not terraform_dir or not terraform_dir.exists():
        return
    preferred = ["main.tf", "network.tf", "ecr.tf", "ecs.tf", "iam.tf", "s3.tf", "outputs.tf", "variables.tf"]
    files = [terraform_dir / name for name in preferred if (terraform_dir / name).exists()]
    files += [path for path in sorted(terraform_dir.glob("*.tf")) if path not in files]
    seen = set()
    for path in files:
        text = read_text(path)
        blocks = extract_terraform_blocks(text)
        remove = []
        for block in blocks:
            if block["signature"] in seen:
                remove.append(block)
            else:
                seen.add(block["signature"])
        if remove:
            backup_file(path)
            for block in sorted(remove, key=lambda item: item["start"], reverse=True):
                text = text[: block["start"]] + "\n" + text[block["end"] :]
            write_text(path, re.sub(r"\n{3,}", "\n\n", text).strip() + "\n")


def ensure_ecs_tf_runtime(terraform_dir: Path | None) -> None:
    if not terraform_dir:
        return
    ecs_tf = terraform_dir / "ecs.tf"
    if not ecs_tf.exists():
        return
    text = read_text(ecs_tf)
    changed = False
    if "postgresql://postgres:postgres@db:5432/postgres" in text:
        text = text.replace("postgresql://postgres:postgres@db:5432/postgres", "sqlite:///./compliance_copilot.db")
        changed = True
    if "aws_cloudwatch_log_group" not in text:
        text = 'resource "aws_cloudwatch_log_group" "backend" {\n  name              = "/ecs/compliance-backend"\n  retention_in_days = 7\n}\n\n' + text
        changed = True
    if "portMappings = [{ containerPort = 8000 }]" in text:
        text = text.replace('portMappings = [{ containerPort = 8000 }]', 'portMappings = [{ containerPort = 8000, hostPort = 8000, protocol = "tcp" }]')
        changed = True
    if "awslogs-group" not in text and "sqlite:///./compliance_copilot.db" in text:
        text = text.replace(
            'environment = [\n        { name = "DATABASE_URL", value = "sqlite:///./compliance_copilot.db" }\n      ]',
            'environment = [\n        { name = "DATABASE_URL", value = "sqlite:///./compliance_copilot.db" }\n      ]\n\n      logConfiguration = {\n        logDriver = "awslogs"\n        options = {\n          awslogs-group         = aws_cloudwatch_log_group.backend.name\n          awslogs-region        = "eu-central-1"\n          awslogs-stream-prefix = "backend"\n        }\n      }',
        )
        changed = True
    if changed:
        backup_file(ecs_tf)
        write_text(ecs_tf, text)


def deterministic_self_heal() -> None:
    ensure_gitignore()
    ensure_aws_region()
    ensure_backend_requirements()
    ensure_backend_dockerfile()
    ensure_database_py()
    ensure_models_py()
    fix_backend_imports_and_cache()
    ensure_services()
    ensure_seed_script()
    ensure_main_endpoints()
    ensure_frontend()
    terraform_dir = find_terraform_dir()
    dedupe_terraform(terraform_dir)
    ensure_ecs_tf_runtime(terraform_dir)


def seed_database() -> None:
    backend = ROOT / BACKEND_DIR
    if not backend.exists():
        return
    run_command("python -m py_compile database.py models.py main.py", cwd=backend)
    run_command('PYTHONPATH=. python -c "from database import init_db; init_db(); print(\'db ok\')"', cwd=backend)
    run_command("PYTHONPATH=. python scripts/seed_nis2.py", cwd=backend)


def validate_project() -> list[dict[str, Any]]:
    results = []
    if AUTO_FIX:
        deterministic_self_heal()
    seed_database()
    terraform_dir = find_terraform_dir()
    if terraform_dir:
        results.append(run_command("terraform fmt -recursive", cwd=terraform_dir))
        results.append(run_command("terraform init -input=false", cwd=terraform_dir))
        results.append(run_command("terraform validate", cwd=terraform_dir))
        results.append(run_command("terraform plan -input=false", cwd=terraform_dir))
    if (ROOT / BACKEND_DIR / "Dockerfile").exists():
        results.append(run_command(f"docker build -t compliance-backend -f {BACKEND_DIR}/Dockerfile {BACKEND_DIR}"))
    if (ROOT / FRONTEND_DIR / "package.json").exists():
        results.append(run_command(f"npm install --prefix {FRONTEND_DIR}"))
        results.append(run_command(f"npm run build --prefix {FRONTEND_DIR}"))
    save_json("validation.json", results)
    return results


def maybe_apply_terraform() -> None:
    if MODE != "autonomous" or not APPLY_TERRAFORM:
        log("Skipping terraform apply. Enable AGENT_MODE=autonomous and AGENT_APPLY_TERRAFORM=true.")
        return
    terraform_dir = find_terraform_dir()
    if terraform_dir:
        run_command("terraform apply -auto-approve -input=false", cwd=terraform_dir, allow_apply=True)


def maybe_push_backend_image() -> None:
    if MODE != "autonomous" or not PUSH_IMAGES:
        log("Skipping image push. Enable AGENT_MODE=autonomous and AGENT_PUSH_IMAGES=true.")
        return
    run_command(f"aws ecr get-login-password --region {AWS_REGION} | docker login --username AWS --password-stdin {ECR_REGISTRY}")
    run_command("docker buildx create --use")
    run_command(f"docker buildx build --platform linux/amd64 -t {BACKEND_ECR_REPO}:latest -f {BACKEND_DIR}/Dockerfile {BACKEND_DIR} --push", allow_push=True)
    run_command(f"aws ecs update-service --cluster {ECS_CLUSTER} --service {ECS_BACKEND_SERVICE} --force-new-deployment --region {AWS_REGION} --output table")


def maybe_commit() -> None:
    if not COMMIT_CHANGES:
        log("Skipping git commit. Enable AGENT_COMMIT_CHANGES=true.")
        return
    run_command("git add .")
    timestamp = now_iso()
    run_command(f'git commit -m "AI agent stabilized project {timestamp}"')


def llm_file_generation() -> None:
    if not RUN_LLM:
        log("LLM generation disabled. Enable AGENT_RUN_LLM=true to let model amend files.")
        return
    if not client:
        log("OPENAI_API_KEY missing; cannot run LLM generation.")
        return
    system = """
You are a senior software engineer. Return only valid JSON in this shape:
{"files":[{"path":"relative/path","content":"full file content"}],"notes":["text"]}
Rules:
- Do not modify agent.py.
- Do not write .env or terraform.tfvars.
- Do not create duplicate Terraform resources.
- Prefer application changes over infrastructure changes.
- Use ASCII only.
"""
    context_files = []
    for rel in ["backend/main.py", "backend/models.py", "backend/database.py", "frontend/src/App.jsx", "infra/ecs.tf"]:
        path = ROOT / rel
        if path.exists():
            context_files.append({"path": rel, "content": read_text(path)[:12000]})
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.1,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": json.dumps({"prompt": USER_PROMPT, "context": context_files}, indent=2)}],
    )
    raw = response.choices[0].message.content or ""
    if raw.strip().startswith("```"):
        raw = "\n".join(line for line in raw.splitlines() if not line.strip().startswith("```"))
    data = json.loads(raw)
    for item in data.get("files", []):
        rel = item.get("path", "").strip()
        if not rel or rel in FILES_TO_PROTECT or rel.startswith("/") or ".." in Path(rel).parts:
            continue
        target = ROOT / rel
        if target.exists():
            backup_file(target)
        write_text(target, item.get("content", ""))
    save_json("llm_generation.json", data)


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    failures = [item for item in results if item.get("returncode") != 0]
    return {"success": not failures, "failure_count": len(failures), "failures": failures}


def run_agent() -> None:
    if not shutil.which("git"):
        raise RuntimeError("Missing git")
    if not shutil.which("docker"):
        raise RuntimeError("Missing docker")
    run_command("git status")
    log(f"Agent started. mode={MODE}, profile={PROJECT_PROFILE}, auto_fix={AUTO_FIX}, run_llm={RUN_LLM}")
    for attempt in range(1, MAX_RETRIES + 1):
        log(f"Attempt {attempt} of {MAX_RETRIES}")
        if RUN_LLM:
            llm_file_generation()
        results = validate_project()
        summary = summarize(results)
        save_json(f"summary_attempt_{attempt}.json", summary)
        log(f"Validation success: {summary['success']}")
        if summary["success"]:
            if MODE == "autonomous":
                maybe_apply_terraform()
                maybe_push_backend_image()
                maybe_commit()
            else:
                log("Safe mode: no terraform apply, no image push, no commit unless explicitly enabled.")
            return
    log("Agent stopped after max retries. See agent_logs for details.")


if __name__ == "__main__":
    run_agent()
