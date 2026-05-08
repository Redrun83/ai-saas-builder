import os
from pathlib import Path

class Settings:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./compliance_copilot.db")
    api_host = os.getenv("API_HOST", "0.0.0.0")
    api_port = int(os.getenv("API_PORT", "8000"))
    secret_key = os.getenv("SECRET_KEY", "your-secret-key-here")
    algorithm = os.getenv("ALGORITHM", "HS256")
    access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    openai_api_key = os.getenv("OPENAI_API_KEY", "")
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4")
    aws_region = os.getenv("AWS_REGION", "eu-central-1")
    aws_account_id = os.getenv("AWS_ACCOUNT_ID", "")
    ecr_registry = os.getenv("ECR_REGISTRY", "")
    backend_dir = Path(os.getenv("BACKEND_DIR", "backend"))
    frontend_dir = Path(os.getenv("FRONTEND_DIR", "frontend"))
    agent_mode = os.getenv("AGENT_MODE", "safe")
    agent_command_timeout = int(os.getenv("AGENT_COMMAND_TIMEOUT", "300"))
    agent_max_retries = int(os.getenv("AGENT_MAX_RETRIES", "2"))
    agent_auto_fix = os.getenv("AGENT_AUTO_FIX", "true").lower() == "true"
    agent_run_llm = os.getenv("AGENT_RUN_LLM", "false").lower() == "true"
    agent_apply_terraform = os.getenv("AGENT_APPLY_TERRAFORM", "false").lower() == "true"
    agent_push_images = os.getenv("AGENT_PUSH_IMAGES", "false").lower() == "true"
    agent_commit_changes = os.getenv("AGENT_COMMIT_CHANGES", "false").lower() == "true"
    slack_webhook_url = os.getenv("SLACK_WEBHOOK_URL", "")

settings = Settings()