import os
import re
import json
import time
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1")
MODE = os.getenv("AGENT_MODE", "safe")  # safe | autonomous
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
MAX_RETRIES = int(os.getenv("AGENT_MAX_RETRIES", "3"))
COMMAND_TIMEOUT = int(os.getenv("AGENT_COMMAND_TIMEOUT", "300"))
AUTO_FIX = os.getenv("AGENT_AUTO_FIX", "true").lower() == "true"
PUSH_IMAGES = os.getenv("AGENT_PUSH_IMAGES", "false").lower() == "true"
ECR_REGISTRY = os.getenv("ECR_REGISTRY", "474504477795.dkr.ecr.eu-central-1.amazonaws.com")
BACKEND_ECR_REPO = os.getenv("BACKEND_ECR_REPO", ECR_REGISTRY + "/compliance-backend")

ROOT = Path.cwd()
LOG_DIR = ROOT / "agent_logs"
LOG_DIR.mkdir(exist_ok=True)

client = OpenAI(api_key=OPENAI_API_KEY)

USER_PROMPT = """
Build a production-ready AI-powered Micro-RegTech SaaS called Compliance Copilot for SMEs focused initially on NIS2 Directive compliance for small and medium EU companies.

Product objective:
- Continuously translate NIS2 requirements into structured technical and organizational controls.
- Collect evidence through questionnaires, document uploads, and infrastructure integrations.
- Verify compliance using LLM-based analysis plus automated system signals.
- Calculate real-time compliance scores.
- Provide actionable remediation guidance.

Core platform requirements:
- Multi-tenant architecture.
- Authentication.
- Organization management.
- PostgreSQL or Supabase database support.
- S3-compatible document storage.
- FastAPI backend.
- Next.js or React frontend dashboard.
- Control engine.
- Evidence engine.
- Scoring engine.
- Audit trail logging.
- Role-based access.
- API-first architecture.
- Low-cost cloud-native design.

Integrations to design and stub for MVP:
- Google Workspace.
- Microsoft 365.
- GitHub.
- AWS.
- Azure.

AI and automation requirements:
- AI document parsing.
- Policy validation.
- Automated security checks.
- Compliance monitoring workflows.
- Missing requirement detection.
- Confidence scoring.
- AI-generated remediation recommendations.

EU regulation source integration requirements:
- Treat official EU sources as the regulatory source of truth.
- The LLM must not be the legal source of truth.
- The LLM should only parse, summarize, map, and verify official regulatory text.
- Design a regulatory ingestion pipeline for future integration with official EU sources such as EUR-Lex, EU Publications Office CELLAR, and data.europa.eu.
- For MVP, start with a curated NIS2 control seed file instead of full automatic legal ingestion.
- Later, support fetching regulation metadata, regulation text, articles, recitals, and amendments from official EU sources.
- Normalize regulation content into structured obligations and controls.
- Store raw legal source references and normalized control mappings in the database.
- Track regulation version, CELEX identifier if available, source URL, article number, effective date, and last checked timestamp.

Regulatory ingestion architecture to implement or stub:
- backend/services/regulation_sources.py for official source connectors.
- backend/services/regulation_parser.py for article and obligation extraction.
- backend/services/control_mapper.py for mapping obligations to technical and organizational controls.
- backend/data/nis2_controls_seed.json for curated MVP controls.
- backend/api/regulations.py for regulation and control access endpoints.

Regulatory data model to support:
- regulations.
- regulation_versions.
- legal_articles.
- obligations.
- controls.
- control_mappings.
- evidence_requirements.

Regulatory ingestion flow:
- Fetch or load official regulation source.
- Store raw source metadata.
- Split regulation into articles and recitals.
- Extract obligations.
- Map obligations to controls.
- Define evidence requirements.
- Apply scoring rules.
- Use LLM only for extraction, mapping, and verification.
- Preserve traceability from every control back to source regulation and article.

Minimum NIS2 controls for MVP:
- MFA enforcement.
- Access management.
- Vulnerability scanning.
- Backup and recovery.
- Logging and monitoring.
- Incident response procedures.
- Employee cybersecurity awareness.
- Asset inventory management.
- Privileged access control.
- Business continuity planning.

For each control support:
- Structured questionnaires.
- Uploaded evidence validation.
- Automated signals from integrations.
- Weighted scoring logic.
- Missing requirement detection.
- Confidence scoring.
- AI-generated remediation recommendations.

User journey:
- A company can onboard.
- A company can create an organization.
- A user can connect mock systems.
- A user can upload policies and evidence.
- The system analyzes evidence.
- The system detects compliance gaps.
- The system generates a NIS2 readiness score from 0 to 100.
- The system tracks remediation progress.
- The system produces audit-ready reports.

Future expansion:
- Design the system so it can later support GDPR, AI Act, DORA, and CSRD.

Important execution constraints:
- Use the existing repository and existing AWS infrastructure.
- Do not recreate ECR, ECS, S3, IAM, VPC, or security groups.
- Do not rename existing Terraform resources.
- Do not create duplicate Terraform resources, data sources, variables, outputs, or provider blocks.
- Do not create RDS, Aurora, NAT Gateway, EKS, OpenSearch, or expensive managed services for MVP.
- Prefer application changes over infrastructure changes.
- Backend stays in backend/.
- Frontend stays in frontend/.
- Infrastructure stays in infra/.
- Use local PostgreSQL, SQLite, or mock storage for MVP if a managed database is not already configured.
- Do not require manual Terraform variables.
- Do not hardcode secrets.
- Produce real executable code, not pseudocode.
- Safe mode must validate everything before any autonomous changes are allowed.
"""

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
    "terraform show",
    "docker build",
    "docker run",
    "docker tag",
    "docker push",
    "docker compose",
    "aws sts get-caller-identity",
    "aws configure get region",
    "aws configure set region",
    "aws ecr get-login-password",
    "aws ecr describe-repositories",
    "aws ecs list-clusters",
    "aws ecs describe-clusters",
    "python3",
    "python",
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

INTERACTIVE_TERRAFORM_VARIABLES = {
    "security_group_id",
    "subnet_id",
    "subnet_ids",
    "vpc_id",
    "db_password",
}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def log(message):
    line = "[" + now_iso() + "] " + str(message)
    print(line)
    with open(LOG_DIR / "agent.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def save_json(name, data):
    with open(LOG_DIR / name, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def read_text(path):
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def backup_file(path):
    if not path.exists():
        return
    rel = str(path.relative_to(ROOT)).replace("/", "__")
    backup = LOG_DIR / ("backup_" + rel + "_" + str(int(time.time())))
    write_text(backup, read_text(path))
    log("Backed up file: " + str(path.relative_to(ROOT)))


def is_allowed_command(command):
    command = command.strip()
    for blocked in BLOCKED_PATTERNS:
        if blocked in command:
            return False, "Blocked dangerous pattern: " + blocked
    for prefix in ALLOWED_COMMAND_PREFIXES:
        if command.startswith(prefix):
            return True, ""
    return False, "Command is not allowlisted"


def run_command(command, cwd=ROOT, allow_apply=False, allow_push=False, allow_failure=False):
    command = command.strip()
    allowed, reason = is_allowed_command(command)
    if not allowed:
        raise RuntimeError(reason + ": " + command)

    if command.startswith("terraform apply") and not allow_apply:
        raise RuntimeError("terraform apply is blocked unless allow_apply=True")

    if command.startswith("docker push") and not allow_push:
        raise RuntimeError("docker push is blocked unless allow_push=True")

    if command.startswith("terraform plan") and "-input=false" not in command:
        command = command + " -input=false"

    if command.startswith("terraform apply") and "-input=false" not in command:
        command = command + " -input=false"

    log("Running command: " + command)

    try:
        result = subprocess.run(
            command,
            cwd=str(cwd),
            shell=True,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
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
            "stderr": "Command timed out after " + str(COMMAND_TIMEOUT) + " seconds",
        }

    log("Exit code: " + str(output["returncode"]))
    if output["stdout"]:
        log(output["stdout"][:3000])
    if output["stderr"]:
        log(output["stderr"][:3000])
    if output["returncode"] != 0 and not allow_failure:
        return output
    return output


def extract_json(content):
    content = content.strip()
    if content.startswith("```"):
        lines = content.splitlines()
        lines = [line for line in lines if not line.strip().startswith("```")]
        content = "\n".join(lines).strip()
    return json.loads(content)


def llm_json(system_prompt, user_prompt):
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.1,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    content = response.choices[0].message.content
    try:
        return extract_json(content)
    except Exception:
        log("Model did not return valid JSON. Raw output saved.")
        write_text(LOG_DIR / "invalid_json.txt", content)
        raise


def find_terraform_dir():
    if (ROOT / "infra").exists():
        return ROOT / "infra"
    if (ROOT / "terraform").exists():
        return ROOT / "terraform"
    return None


def find_matching_brace(text, open_brace_index):
    depth = 0
    in_string = False
    escaped = False
    for i in range(open_brace_index, len(text)):
        char = text[i]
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
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def terraform_block_signature(header):
    header = " ".join(header.strip().split())
    if re.match(r'terraform\s*\{', header):
        return ("terraform", "root", "root")
    m = re.match(r'provider\s+"([^"]+)"\s*\{', header)
    if m:
        return ("provider", m.group(1), "default")
    m = re.match(r'data\s+"([^"]+)"\s+"([^"]+)"\s*\{', header)
    if m:
        return ("data", m.group(1), m.group(2))
    m = re.match(r'resource\s+"([^"]+)"\s+"([^"]+)"\s*\{', header)
    if m:
        return ("resource", m.group(1), m.group(2))
    m = re.match(r'variable\s+"([^"]+)"\s*\{', header)
    if m:
        return ("variable", m.group(1), "default")
    m = re.match(r'output\s+"([^"]+)"\s*\{', header)
    if m:
        return ("output", m.group(1), "default")
    return None


def extract_terraform_blocks(text):
    pattern = re.compile(
        r'(?m)^(terraform\s*\{|provider\s+"[^"]+"\s*\{|data\s+"[^"]+"\s+"[^"]+"\s*\{|resource\s+"[^"]+"\s+"[^"]+"\s*\{|variable\s+"[^"]+"\s*\{|output\s+"[^"]+"\s*\{)'
    )
    blocks = []
    for match in pattern.finditer(text):
        start = match.start()
        open_brace = text.find("{", match.start())
        end_brace = find_matching_brace(text, open_brace)
        if end_brace == -1:
            continue
        header = match.group(1)
        signature = terraform_block_signature(header)
        if signature:
            blocks.append({
                "start": start,
                "end": end_brace + 1,
                "header": header,
                "signature": signature,
                "text": text[start:end_brace + 1],
            })
    return blocks


def remove_duplicate_blocks_from_file(path, signatures_seen):
    original = read_text(path)
    blocks = extract_terraform_blocks(original)
    if not blocks:
        return False, signatures_seen

    remove_ranges = []
    for block in blocks:
        sig = block["signature"]
        if sig in signatures_seen:
            remove_ranges.append((block["start"], block["end"], sig))
        else:
            signatures_seen.add(sig)

    if not remove_ranges:
        return False, signatures_seen

    backup_file(path)
    new_text = original
    for start, end, sig in sorted(remove_ranges, reverse=True):
        log("Removing duplicate Terraform block " + str(sig) + " from " + str(path.relative_to(ROOT)))
        new_text = new_text[:start] + "\n" + new_text[end:]

    new_text = re.sub(r"\n{3,}", "\n\n", new_text).strip() + "\n"
    write_text(path, new_text)
    return True, signatures_seen


def remove_invalid_interactive_variables(terraform_dir):
    variables_file = terraform_dir / "variables.tf"
    if not variables_file.exists():
        return False

    text = read_text(variables_file)
    blocks = extract_terraform_blocks(text)
    changed = False
    new_text = text

    for block in sorted(blocks, key=lambda b: b["start"], reverse=True):
        sig = block["signature"]
        if sig[0] == "variable" and sig[1] in INTERACTIVE_TERRAFORM_VARIABLES:
            backup_file(variables_file)
            log("Removing interactive variable: " + sig[1])
            new_text = new_text[:block["start"]] + "\n" + new_text[block["end"]:]
            changed = True
            continue
        if sig[0] == "variable" and "${" in block["text"]:
            backup_file(variables_file)
            log("Removing invalid variable with expression default: " + sig[1])
            new_text = new_text[:block["start"]] + "\n" + new_text[block["end"]:]
            changed = True

    if changed:
        new_text = re.sub(r"\n{3,}", "\n\n", new_text).strip()
        if not new_text:
            new_text = "# No required input variables for MVP."
        write_text(variables_file, new_text + "\n")
    return changed


def enforce_single_terraform_folder():
    infra = ROOT / "infra"
    terraform = ROOT / "terraform"
    if infra.exists() and terraform.exists():
        disabled = ROOT / ("terraform_disabled_" + str(int(time.time())))
        shutil.move(str(terraform), str(disabled))
        log("Moved duplicate terraform folder to " + disabled.name)


def deduplicate_terraform_files(terraform_dir):
    if not terraform_dir or not terraform_dir.exists():
        return

    log("Checking Terraform files for duplicate blocks")
    preferred_order = [
        "main.tf",
        "network.tf",
        "ecr.tf",
        "ecs.tf",
        "iam.tf",
        "s3.tf",
        "outputs.tf",
        "variables.tf",
    ]

    tf_files = []
    for name in preferred_order:
        path = terraform_dir / name
        if path.exists():
            tf_files.append(path)
    for path in sorted(terraform_dir.glob("*.tf")):
        if path not in tf_files:
            tf_files.append(path)

    signatures_seen = set()
    for path in tf_files:
        _, signatures_seen = remove_duplicate_blocks_from_file(path, signatures_seen)

    remove_invalid_interactive_variables(terraform_dir)
    ensure_ecs_runtime_config(terraform_dir)


def ensure_ecs_runtime_config(terraform_dir):
    ecs_tf = terraform_dir / "ecs.tf"
    if not ecs_tf.exists():
        return

    text = read_text(ecs_tf)
    changed = False

    if "aws_cloudwatch_log_group" not in text:
        text = """resource "aws_cloudwatch_log_group" "backend" {
  name              = "/ecs/compliance-backend"
  retention_in_days = 7
}

""" + text
        changed = True

    if "postgresql://postgres:postgres@db:5432/postgres" in text:
        text = text.replace(
            "postgresql://postgres:postgres@db:5432/postgres",
            "sqlite:///./compliance_copilot.db",
        )
        changed = True

    if "awslogs-group" not in text and "container_definitions = jsonencode" in text:
        text = text.replace(
    """environment = [
        { name = "DATABASE_URL", value = "sqlite:///./compliance_copilot.db" }
      ]""",
    """environment = [
        { name = "DATABASE_URL", value = "sqlite:///./compliance_copilot.db" }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.backend.name
          awslogs-region        = "eu-central-1"
          awslogs-stream-prefix = "backend"
        }
      }""",
)
        changed = True

    if "portMappings = [{ containerPort = 8000 }]" in text:
        text = text.replace(
            "portMappings = [{ containerPort = 8000 }]",
            "portMappings = [{ containerPort = 8000, hostPort = 8000, protocol = \"tcp\" }]",
        )
        changed = True

    if changed:
        backup_file(ecs_tf)
        write_text(ecs_tf, text)
        log("Updated infra/ecs.tf runtime settings")


def ensure_aws_region():
    result = run_command("aws configure get region")
    configured_region = result["stdout"].strip()
    if not configured_region:
        run_command("aws configure set region " + AWS_REGION)
        log("AWS region was empty. Set region to " + AWS_REGION)
    identity = run_command("aws sts get-caller-identity")
    if identity["returncode"] != 0:
        raise RuntimeError("AWS identity check failed")


def ensure_backend_structure():
    backend = ROOT / "backend"
    if not backend.exists():
        return

    dockerfile = backend / "Dockerfile"
    requirements = backend / "requirements.txt"
    main_py = backend / "main.py"
    database_py = backend / "database.py"

    ensure_backend_requirements(requirements)

    if dockerfile.exists():
        text = read_text(dockerfile)
        if "COPY app ./app" in text or "app.main:app" in text:
            backup_file(dockerfile)
            write_text(dockerfile, backend_dockerfile_content())
            log("Rewrote backend/Dockerfile for flat backend layout")
    else:
        write_text(dockerfile, backend_dockerfile_content())
        log("Created backend/Dockerfile")

    if database_py.exists():
        ensure_backend_sqlite_database(database_py)

    if main_py.exists():
        fix_backend_imports(backend)
        ensure_backend_health_routes(main_py)

    remove_pycache(backend)


def ensure_backend_requirements(requirements):
    required = [
        "fastapi",
        "uvicorn[standard]",
        "pydantic",
        "sqlalchemy",
        "python-multipart",
        "email-validator",
    ]

    existing = read_text(requirements) if requirements.exists() else ""
    lines = [line.strip() for line in existing.splitlines() if line.strip()]
    changed = False

    for item in required:
        package_name = item.split("[")[0].split("==")[0].lower()
        if not any(line.lower().startswith(package_name) for line in lines):
            lines.append(item)
            changed = True

    if changed or not requirements.exists():
        if requirements.exists():
            backup_file(requirements)
        write_text(requirements, "\\n".join(lines) + "\\n")
        log("Updated backend/requirements.txt")


def ensure_backend_sqlite_database(database_py):
    text = read_text(database_py)
    needs_fix = (
        "localhost" in text
        or "postgresql://" in text
        or "psycopg2" in text
        or "init_db()" in text
    )

    if not needs_fix:
        return

    backup_file(database_py)
    write_text(database_py, """import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./compliance_copilot.db")

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def init_db():
    import models
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""")
    log("Rewrote backend/database.py to use SQLite fallback by default")


def backend_dockerfile_content():
    return """FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
"""


def fix_backend_imports(backend):
    patterns = {
        "from .models": "from models",
        "from .database": "from database",
        "from .schemas": "from schemas",
        "from .crud": "from crud",
        "from .scoring": "from scoring",
        "from .checklist": "from checklist",
        "from .evidence": "from evidence",
        "from ..models": "from models",
        "from ..database": "from database",
        "from ..schemas": "from schemas",
        "from ..crud": "from crud",
        "from ..scoring": "from scoring",
        "from ..checklist": "from checklist",
        "from ..evidence": "from evidence",
        "from backend.database import SessionLocal": "from database import SessionLocal",
        "from backend import models, schemas": "import models, schemas",
        "from backend import models": "import models",
        "from backend.api import regulations": "from api import regulations",
        "from backend.api": "from api",
        "import backend.api": "import api",
    }

    for py_file in backend.rglob("*.py"):
        if "__pycache__" in py_file.parts:
            continue
        text = read_text(py_file)
        new_text = text
        for old, new in patterns.items():
            new_text = new_text.replace(old, new)
        new_text = re.sub(r"from backend\.", "from ", new_text)
        new_text = re.sub(r"import backend\.", "import ", new_text)
        new_text = new_text.replace("orm_mode = True", "from_attributes = True")
        if new_text != text:
            backup_file(py_file)
            write_text(py_file, new_text)
            log("Fixed imports/Pydantic config in " + str(py_file.relative_to(ROOT)))


def ensure_backend_health_routes(main_py):
    text = read_text(main_py)
    changed = False

    if "@app.get(\"/\")" not in text and "@app.get('/')" not in text:
        text += """

@app.get("/")
def root():
    return {"status": "ok", "service": "compliance-backend"}
"""
        changed = True

    if "@app.get(\"/health\")" not in text and "@app.get('/health')" not in text:
        text += """

@app.get("/health")
def health():
    return {"status": "healthy"}
"""
        changed = True

    if changed:
        backup_file(main_py)
        write_text(main_py, text)
        log("Added backend health routes")


def remove_pycache(path):
    for item in path.rglob("__pycache__"):
        if item.is_dir():
            shutil.rmtree(item)
            log("Removed " + str(item.relative_to(ROOT)))


def ensure_frontend_structure():
    frontend = ROOT / "frontend"
    if not frontend.exists():
        return

    package_json = frontend / "package.json"
    if not package_json.exists():
        return

    src = frontend / "src"
    src.mkdir(exist_ok=True)

    index_html = frontend / "index.html"
    if not index_html.exists():
        write_text(index_html, """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Compliance Copilot</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
""")
        log("Created frontend/index.html")

    main_jsx = src / "main.jsx"
    if not main_jsx.exists():
        write_text(main_jsx, """import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
""")
        log("Created frontend/src/main.jsx")

    app_jsx = src / "App.jsx"
    app_tsx = src / "App.tsx"
    if not app_jsx.exists() and not app_tsx.exists():
        write_text(app_jsx, """export default function App() {
  return (
    <main style={{ padding: "2rem", fontFamily: "Arial, sans-serif" }}>
      <h1>Compliance Copilot</h1>
      <p>Compliance dashboard, evidence upload, and scoring will appear here.</p>
    </main>
  );
}
""")
        log("Created frontend/src/App.jsx")


def ensure_project_self_healing():
    if not AUTO_FIX:
        return
    enforce_single_terraform_folder()
    ensure_aws_region()
    ensure_backend_structure()
    ensure_frontend_structure()
    terraform_dir = find_terraform_dir()
    if terraform_dir:
        deduplicate_terraform_files(terraform_dir)


def collect_existing_project_context():
    interesting_paths = [
        "README.md",
        "docker-compose.yml",
        "Dockerfile",
        "requirements.txt",
        "package.json",
        "backend/requirements.txt",
        "backend/Dockerfile",
        "backend/main.py",
        "backend/models.py",
        "backend/crud.py",
        "backend/database.py",
        "backend/schemas.py",
        "frontend/package.json",
        "frontend/index.html",
        "frontend/src/main.jsx",
        "frontend/src/App.jsx",
        "frontend/src/App.tsx",
        "infra/main.tf",
        "infra/network.tf",
        "infra/ecr.tf",
        "infra/ecs.tf",
        "infra/iam.tf",
        "infra/s3.tf",
        "infra/variables.tf",
        "infra/outputs.tf",
        ".github/workflows/deploy.yml",
    ]

    context = {}
    for rel_path in interesting_paths:
        path = ROOT / rel_path
        if path.exists() and path.is_file():
            context[rel_path] = read_text(path)[:12000]
    return context


def create_plan(prompt, existing_context):
    system = """
You are a senior cloud architect and DevOps engineer.

Return only valid JSON.

Required JSON shape:
{
  "goal": "text",
  "architecture": "text",
  "update_strategy": "text",
  "steps": [
    {
      "id": 1,
      "name": "text",
      "description": "text",
      "files_to_create_or_update": ["path"],
      "commands": ["command"],
      "risk": "low"
    }
  ],
  "safety_notes": ["text"]
}

Rules:
- Use only plain ASCII characters.
- Update existing files when possible.
- Do not create duplicate Terraform provider configuration.
- Do not create duplicate required_providers blocks.
- Do not create duplicate Terraform resources, data sources, variables, or outputs.
- Amend existing Terraform files instead of creating duplicates.
- Do not generate RDS, Aurora, NAT Gateway, custom VPC, or advanced networking.
- Do not require db_password, security_group_id, subnet_id, subnet_ids, or vpc_id variables.
- Prefer local PostgreSQL through docker-compose.yml.
- Terraform must be simple and low cost.
- Do not include destructive commands.
- Do not include terraform apply.
"""
    user = {"user_goal": prompt, "existing_project_context": existing_context}
    return llm_json(system, json.dumps(user, indent=2))


def generate_files(prompt, plan, existing_context, previous_feedback):
    system = """
You generate complete project files.

Return only valid JSON.

Required JSON shape:
{
  "files": [
    {
      "path": "relative/path",
      "action": "create_or_replace",
      "content": "complete file content"
    }
  ],
  "commands": ["validation command"],
  "notes": ["text"]
}

Rules:
- Use only plain ASCII characters when possible.
- Do not use Unicode tree characters.
- Do not output markdown fences.
- Do not output explanations outside JSON.
- Paths must be relative.
- Do not modify agent.py.
- Do not write .env.
- Do not write terraform.tfvars.
- Do not hardcode secrets.
- If a file exists, return the complete amended version of that file.
- Do not create duplicate artifacts if an equivalent file already exists.
- Terraform files must be valid together.
- Only one Terraform provider configuration is allowed across all Terraform files.
- Only one Terraform required_providers configuration is allowed across all Terraform files.
- Never duplicate an existing Terraform resource, data source, variable, or output.
- Amend the existing file that owns a Terraform block instead of creating the same block elsewhere.
- Do not generate Terraform variables that require interactive input.
- Do not use RDS or Aurora.
- Do not require existing VPC, subnet, security group, or DB password variables.
- Use default VPC lookup if ECS networking is needed.
- Prefer docker-compose.yml with local Postgres for MVP database.
- For Vite frontend, ensure frontend/index.html and frontend/src/main.jsx exist.
- For backend flat layout, use uvicorn main:app and not app.main:app.
"""
    user = {
        "user_goal": prompt,
        "plan": plan,
        "existing_project_context": existing_context,
        "previous_feedback": previous_feedback,
    }
    return llm_json(system, json.dumps(user, indent=2))


def write_files(files):
    for item in files:
        rel_path = item["path"].strip()
        if rel_path in FILES_TO_PROTECT:
            log("Skipped protected file: " + rel_path)
            continue
        if rel_path.startswith("/") or ".." in Path(rel_path).parts:
            log("Skipped unsafe path: " + rel_path)
            continue
        target = ROOT / rel_path
        if target.exists():
            backup_file(target)
        write_text(target, item["content"])
        log("Wrote file: " + rel_path)


def validate_environment():
    checks = {
        "git": shutil.which("git"),
        "terraform": shutil.which("terraform"),
        "docker": shutil.which("docker"),
        "aws": shutil.which("aws"),
        "python3": shutil.which("python3") or shutil.which("python"),
    }
    missing = [name for name, value in checks.items() if not value]
    if missing:
        raise RuntimeError("Missing tools: " + ", ".join(missing))
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is missing")
    git_check = run_command("git status")
    if git_check["returncode"] != 0:
        raise RuntimeError("Current folder is not a valid Git repository")
    log("Environment validation passed")


def validate_project():
    feedback = []
    ensure_project_self_healing()

    terraform_dir = find_terraform_dir()
    if terraform_dir:
        feedback.append(run_command("terraform fmt -recursive", cwd=terraform_dir))
        feedback.append(run_command("terraform init -input=false", cwd=terraform_dir))
        feedback.append(run_command("terraform validate", cwd=terraform_dir))
        feedback.append(run_command("terraform plan -input=false", cwd=terraform_dir))

    if (ROOT / "backend" / "Dockerfile").exists():
        feedback.append(run_command("docker build -t compliance-backend -f backend/Dockerfile backend"))

    if (ROOT / "Dockerfile").exists() and not (ROOT / "backend" / "Dockerfile").exists():
        feedback.append(run_command("docker build -t ai-saas-builder-test ."))

    if (ROOT / "backend").exists():
        py_files = [str(p.relative_to(ROOT)) for p in (ROOT / "backend").rglob("*.py") if "__pycache__" not in p.parts]
        if py_files:
            feedback.append(run_command("python3 -m py_compile " + " ".join(py_files)))

    if (ROOT / "frontend" / "package.json").exists():
        feedback.append(run_command("npm install --prefix frontend"))
        feedback.append(run_command("npm run build --prefix frontend"))

    return feedback


def summarize_feedback(feedback):
    system = """
You are a senior DevOps engineer.

Return only valid JSON.

Required JSON shape:
{
  "success": true,
  "summary": "text",
  "errors": ["text"],
  "recommended_fix": "text"
}

Rules:
- success must be false if any command has non-zero returncode.
- Be specific.
- Use only plain ASCII characters.
"""
    return llm_json(system, json.dumps(feedback, indent=2))


def get_terraform_output(terraform_dir, output_name):
    result = run_command("terraform show", cwd=terraform_dir)
    if result["returncode"] != 0:
        return ""
    out = subprocess.run(
        "terraform output -raw " + output_name,
        cwd=str(terraform_dir),
        shell=True,
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT,
    )
    if out.returncode != 0:
        return ""
    return out.stdout.strip()


def push_backend_image_if_enabled():
    if MODE != "autonomous" or not PUSH_IMAGES:
        log("Skipping ECR image push. Enable with AGENT_MODE=autonomous and AGENT_PUSH_IMAGES=true.")
        return

    terraform_dir = find_terraform_dir()
    if not terraform_dir:
        return

    repo_url = get_terraform_output(terraform_dir, "backend_ecr_repository_url")
    if not repo_url:
        repo_url = BACKEND_ECR_REPO

    registry = repo_url.split("/")[0]
    run_command("aws ecr get-login-password --region " + AWS_REGION + " | docker login --username AWS --password-stdin " + registry)
    run_command("docker buildx create --use", allow_failure=True)
    run_command("docker buildx build --platform linux/amd64 -t " + repo_url + ":latest -f backend/Dockerfile backend --push", allow_push=True)


def git_commit_and_push():
    run_command("git status")
    run_command("git add .")
    commit_message = "AI agent project update " + now_iso()
    commit = run_command('git commit -m "' + commit_message + '"')
    combined = (commit["stdout"] + commit["stderr"]).lower()
    if "nothing to commit" in combined:
        log("Nothing to commit")
        return
    if commit["returncode"] != 0:
        log("Git commit failed")
        return
    run_command("git push")


def maybe_apply_terraform():
    if MODE != "autonomous":
        log("Safe mode enabled. Skipping terraform apply.")
        return
    terraform_dir = find_terraform_dir()
    if not terraform_dir:
        log("No Terraform directory found")
        return
    deduplicate_terraform_files(terraform_dir)
    run_command("terraform apply -auto-approve -input=false", cwd=terraform_dir, allow_apply=True)


def run_agent():
    validate_environment()
    ensure_project_self_healing()

    log("Agent started in mode: " + MODE)

    existing_context = collect_existing_project_context()
    save_json("existing_project_context.json", existing_context)

    plan = create_plan(USER_PROMPT, existing_context)
    save_json("plan.json", plan)

    previous_feedback = ""

    for attempt in range(1, MAX_RETRIES + 1):
        log("Attempt " + str(attempt) + " of " + str(MAX_RETRIES))
        existing_context = collect_existing_project_context()
        generated = generate_files(USER_PROMPT, plan, existing_context, previous_feedback)
        save_json("generated_attempt_" + str(attempt) + ".json", generated)
        write_files(generated.get("files", []))
        ensure_project_self_healing()
        feedback = validate_project()
        save_json("validation_attempt_" + str(attempt) + ".json", feedback)
        analysis = summarize_feedback(feedback)
        save_json("analysis_attempt_" + str(attempt) + ".json", analysis)
        log("Validation summary: " + str(analysis.get("summary", "")))

        if analysis.get("success") is True:
            log("Validation successful")
            if MODE == "autonomous":
                maybe_apply_terraform()
                push_backend_image_if_enabled()
                git_commit_and_push()
            else:
                log("Safe mode enabled. Skipping apply, image push, and git push.")
            return

        previous_feedback = json.dumps(analysis, indent=2)
        log("Validation failed. Retrying with feedback.")
        time.sleep(2)

    log("Agent stopped after max retries")


if __name__ == "__main__":
    run_agent()
