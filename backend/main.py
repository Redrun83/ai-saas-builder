from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from loguru import logger
from jose import JWTError, jwt
from datetime import datetime, timedelta
import os

from config import settings
from database import init_db, SessionLocal, engine
from routers.compliance import router as compliance_router
from routers.risk import router as risk_router
from routers.vendors import router as vendors_router
from routers.integrations import router as integrations_router
from routers.tasks import router as tasks_router
from routers.ai import router as ai_router
from routers.policies import router as policies_router
from services.integrations_scheduler import loop_checks
from data_loader import load_all as load_regulations
from sqlalchemy import text
from routers.crosswalk import router as crosswalk_router
from routers.trust import router as trust_router
from routers.alerts import router as alerts_router
from routers.demo import router as demo_router
from services.rules_engine import evaluate_and_alert

logger.add("logs/backend.log", rotation="10 MB", retention="1 week")

init_db()

app = FastAPI(
    title="Compliance Copilot API",
    version="1.0.0",
    description="AI-powered Micro-RegTech SaaS for NIS2 compliance"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(compliance_router)
app.include_router(risk_router)
app.include_router(vendors_router)
app.include_router(integrations_router)
app.include_router(tasks_router)
app.include_router(ai_router)
app.include_router(policies_router)
app.include_router(crosswalk_router)
app.include_router(trust_router)
app.include_router(alerts_router, prefix="/alerts")
app.include_router(demo_router)

# Simple JWT auth
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/jwt/login")
ALLOW_ANY_LOGIN = os.getenv("DEV_AUTH_ALLOW_ANY", "false").lower() == "true"

def create_access_token(data: dict, expires_delta=None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm="HS256")
    return encoded_jwt

def verify_token(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.post("/auth/jwt/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # Dev override: accept any credentials if enabled
    if ALLOW_ANY_LOGIN:
        access_token = create_access_token({"sub": form_data.username or "user@example.com"})
        return {"access_token": access_token, "token_type": "bearer"}
    # Default demo credentials
    if form_data.username == "admin@example.com" and form_data.password == "password123":
        access_token = create_access_token({"sub": form_data.username})
        return {"access_token": access_token, "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.on_event("startup")
async def startup_event():
    logger.info("Starting Compliance Copilot API")
    logger.info("Login credentials: admin@example.com / password123")
    if ALLOW_ANY_LOGIN:
        logger.warning("DEV_AUTH_ALLOW_ANY=true — login accepts any credentials (DEV ONLY)")
    # Ensure DB schema compatibility (lightweight migration for SQLite)
    try:
        with engine.connect() as conn:
            # add missing columns to evidence if needed
            info = conn.execute(text("PRAGMA table_info(evidence)")).fetchall()
            existing_cols = {row[1] for row in info}
            if 'owner' not in existing_cols:
                conn.execute(text("ALTER TABLE evidence ADD COLUMN owner TEXT"))
            if 'status' not in existing_cols:
                conn.execute(text("ALTER TABLE evidence ADD COLUMN status TEXT DEFAULT 'new'"))
            if 'tags' not in existing_cols:
                conn.execute(text("ALTER TABLE evidence ADD COLUMN tags TEXT"))
    except Exception as e:
        logger.error(f"Schema ensure failed: {e}")

    # Load regulations and controls from data files (idempotent)
    try:
        load_regulations()
    except Exception as e:
        logger.error(f"Error loading regulations: {e}")
    # start integration checks loop (non-blocking)
    try:
        import asyncio
        asyncio.create_task(loop_checks())
        logger.info("Started integrations checks scheduler")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
    # run rules engine once on startup
    try:
        db = SessionLocal()
        created = evaluate_and_alert(db)
        db.close()
        if created:
            logger.info(f"Rules engine created {created} tasks for weak controls")
    except Exception as e:
        logger.error(f"Rules engine error: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down Compliance Copilot API")

@app.get("/")
def root():
    return {"status": "ok", "service": "compliance-backend"}

@app.get("/health")
def health():
    return {"status": "healthy"}