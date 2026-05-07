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
MODE = os.getenv("AGENT_MODE", "safe")
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
MAX_RETRIES = int(os.getenv("AGENT_MAX_RETRIES", "3"))
COMMAND_TIMEOUT = int(os.getenv("AGENT_COMMAND_TIMEOUT", "300"))

ROOT = Path.cwd()
LOG_DIR = ROOT / "agent_logs"
LOG_DIR.mkdir(exist_ok=True)

client = OpenAI(api_key=OPENAI_API_KEY)

USER_PROMPT = """
Build or update the MVP for my compliance SaaS.

Requirements:
- FastAPI backend
- simple React frontend
- PostgreSQL-compatible database for local development through Docker Compose
- Dockerfile
- Terraform for simple low-cost AWS infrastructure
- GitHub Actions deployment pipeline
- evidence upload API
- control checklist API
- basic scoring engine

Important constraints:
- Update existing files when they already exist.
- Do not create duplicate artifacts.
- Do not create duplicate provider blocks in Terraform.
- Avoid RDS, Aurora, NAT Gateways, custom VPCs, and advanced networking for MVP.
- Use default VPC and default subnets if ECS is generated.
- Do not require manual Terraform variables such as security_group_id, subnet_id, vpc_id, or db_password.
- Do not use Unicode tree characters.
- Use only plain ASCII characters in generated files when possible.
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
    "docker compose",
    "python3",
    "python",
    "pip",
    "npm",
    "ls",
    "cat",
    "mkdir",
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


def run_command(command, cwd=ROOT, allow_apply=False):
    command = command.strip()

    allowed, reason = is_allowed_command(command)
    if not allowed:
        raise RuntimeError(reason + ": " + command)

    if command.startswith("terraform apply") and not allow_apply:
        raise RuntimeError("terraform apply is blocked unless allow_apply=True")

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

    m = re.match(r'terraform\s*\{', header)
    if m:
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
            blocks.append(
                {
                    "start": start,
                    "end": end_brace + 1,
                    "header": header,
                    "signature": signature,
                    "text": text[start : end_brace + 1],
                }
            )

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

    remove_names = {
        "security_group_id",
        "subnet_id",
        "subnet_ids",
        "vpc_id",
        "db_password",
    }

    changed = False
    new_text = text

    for block in sorted(blocks, key=lambda b: b["start"], reverse=True):
        sig = block["signature"]

        if sig[0] == "variable" and sig[1] in remove_names:
            backup_file(variables_file)
            log("Removing interactive variable: " + sig[1])
            new_text = new_text[: block["start"]] + "\n" + new_text[block["end"] :]
            changed = True
            continue

        if sig[0] == "variable" and "${" in block["text"]:
            backup_file(variables_file)
            log("Removing invalid variable with expression default: " + sig[1])
            new_text = new_text[: block["start"]] + "\n" + new_text[block["end"] :]
            changed = True

    if changed:
        new_text = re.sub(r"\n{3,}", "\n\n", new_text).strip()
        if not new_text:
            new_text = "# No required input variables for MVP."
        write_text(variables_file, new_text + "\n")

    return changed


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


def collect_existing_project_context():
    interesting_paths = [
        "README.md",
        "docker-compose.yml",
        "Dockerfile",
        "requirements.txt",
        "package.json",
        "backend/requirements.txt",
        "backend/Dockerfile",
        "backend/app/main.py",
        "backend/app/models.py",
        "backend/app/crud.py",
        "frontend/package.json",
        "frontend/index.html",
        "frontend/public/index.html",
        "frontend/src/main.jsx",
        "frontend/src/App.jsx",
        "frontend/src/App.tsx",
        "infra/main.tf",
        "infra/network.tf",
        "infra/ecr.tf",
        "infra/ecs.tf",
        "infra/iam.tf",
        "infra/variables.tf",
        "infra/outputs.tf",
        "terraform/main.tf",
        "terraform/network.tf",
        "terraform/ecr.tf",
        "terraform/ecs.tf",
        "terraform/iam.tf",
        "terraform/variables.tf",
        "terraform/outputs.tf",
        ".github/workflows/deploy.yml",
    ]

    context = {}

    for rel_path in interesting_paths:
        path = ROOT / rel_path
        if path.exists() and path.is_file():
            text = read_text(path)
            context[rel_path] = text[:12000]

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

    user = {
        "user_goal": prompt,
        "existing_project_context": existing_context,
    }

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
  "commands": [
    "validation command"
  ],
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

        content = item["content"]
        target = ROOT / rel_path

        if target.exists():
            backup_file(target)

        write_text(target, content)
        log("Wrote file: " + rel_path)


def validate_environment():
    checks = {
        "git": shutil.which("git"),
        "terraform": shutil.which("terraform"),
        "docker": shutil.which("docker"),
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

    terraform_dir = find_terraform_dir()

    if terraform_dir:
        deduplicate_terraform_files(terraform_dir)
        feedback.append(run_command("terraform fmt -recursive", cwd=terraform_dir))
        feedback.append(run_command("terraform init -input=false", cwd=terraform_dir))
        feedback.append(run_command("terraform validate", cwd=terraform_dir))
        feedback.append(run_command("terraform plan -input=false", cwd=terraform_dir))

    if (ROOT / "Dockerfile").exists():
        feedback.append(run_command("docker build -t ai-saas-builder-test ."))

    if (ROOT / "backend" / "Dockerfile").exists():
        feedback.append(run_command("docker build -t ai-saas-builder-backend-test backend"))

    if (ROOT / "requirements.txt").exists():
        feedback.append(run_command("python3 -m py_compile agent.py"))

    if (ROOT / "backend" / "app").exists():
        feedback.append(run_command("python3 -m py_compile backend/app/*.py"))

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

    log("Agent started in mode: " + MODE)

    existing_context = collect_existing_project_context()
    save_json("existing_project_context.json", existing_context)

    plan = create_plan(USER_PROMPT, existing_context)
    save_json("plan.json", plan)

    previous_feedback = ""

    for attempt in range(1, MAX_RETRIES + 1):
        log("Attempt " + str(attempt) + " of " + str(MAX_RETRIES))

        existing_context = collect_existing_project_context()

        generated = generate_files(
            USER_PROMPT,
            plan,
            existing_context,
            previous_feedback,
        )

        save_json("generated_attempt_" + str(attempt) + ".json", generated)

        write_files(generated.get("files", []))

        terraform_dir = find_terraform_dir()
        if terraform_dir:
            deduplicate_terraform_files(terraform_dir)

        feedback = validate_project()
        save_json("validation_attempt_" + str(attempt) + ".json", feedback)

        analysis = summarize_feedback(feedback)
        save_json("analysis_attempt_" + str(attempt) + ".json", analysis)

        log("Validation summary: " + str(analysis.get("summary", "")))

        if analysis.get("success") is True:
            log("Validation successful")

            if MODE == "autonomous":
                maybe_apply_terraform()
                git_commit_and_push()
            else:
                log("Safe mode enabled. Skipping apply and push.")

            return

        previous_feedback = json.dumps(analysis, indent=2)

        log("Validation failed. Retrying with feedback.")
        time.sleep(2)

    log("Agent stopped after max retries")


if __name__ == "__main__":
    run_agent()
