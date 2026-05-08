from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

from fastapi_users.db import SQLAlchemyBaseUserTable

class User(SQLAlchemyBaseUserTable[int], Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(length=320), unique=True, index=True, nullable=False)
    hashed_password = Column(String(length=1024), nullable=False)
    is_active = Column(Integer, default=True, nullable=False)
    is_superuser = Column(Integer, default=False, nullable=False)
    is_verified = Column(Integer, default=False, nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization", back_populates="users")
    created_at = Column(DateTime, default=datetime.utcnow)

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    country = Column(String, default="EU")
    sector = Column(String, nullable=True)
    size = Column(String, default="SME")
    created_at = Column(DateTime, default=datetime.utcnow)
    users = relationship("User", back_populates="organization")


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


class ControlMeta(Base):
    __tablename__ = "control_meta"
    id = Column(Integer, primary_key=True, index=True)
    control_id = Column(Integer, index=True)
    article = Column(String, nullable=True)
    reference_url = Column(String, nullable=True)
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
    owner = Column(String, nullable=True)
    status = Column(String, default="new")  # new|in_review|approved|rejected
    tags = Column(Text, nullable=True)  # comma-separated tags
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


class LoaderRun(Base):
    __tablename__ = "loader_runs"
    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String, index=True)  # e.g., 'regulations'
    finished_at = Column(DateTime, default=datetime.utcnow)


class Risk(Base):
    __tablename__ = "risks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text, nullable=True)
    severity = Column(String, default="medium")  # low|medium|high|critical
    status = Column(String, default="open")  # open|in_progress|mitigated|accepted|closed
    owner = Column(String, nullable=True)
    due_date = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Vendor(Base):
    __tablename__ = "vendors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    category = Column(String, nullable=True)  # e.g., cloud, payments, hr, it, security
    criticality = Column(String, default="medium")  # low|medium|high
    status = Column(String, default="active")
    last_assessed = Column(String, nullable=True)
    risk_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class Integration(Base):
    __tablename__ = "integrations"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    category = Column(String, nullable=True)  # cloud,idp,devops,productivity,security
    status = Column(String, default="disconnected")  # connected,disconnected,error
    config = Column(Text, nullable=True)  # JSON string for config
    last_sync = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    description = Column(Text, nullable=True)
    owner = Column(String, nullable=True)
    due_date = Column(String, nullable=True)
    status = Column(String, default="open")  # open,in_progress,done
    regulation = Column(String, nullable=True)  # e.g., NIS2,GDPR,DORA
    control_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class IntegrationCheck(Base):
    __tablename__ = "integration_checks"
    id = Column(Integer, primary_key=True, index=True)
    integration_name = Column(String, index=True)
    check_key = Column(String, index=True)
    status = Column(String, default="unknown")  # pass|fail|warn|unknown
    details = Column(Text, nullable=True)
    related_control_id = Column(Integer, index=True, nullable=True)
    last_run_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class Crosswalk(Base):
    __tablename__ = "crosswalk"
    id = Column(Integer, primary_key=True, index=True)
    source_reg = Column(String, index=True)
    source_title = Column(String)
    target_reg = Column(String, index=True)
    target_title = Column(String)
    confidence = Column(Float, default=0.7)
    created_at = Column(DateTime, default=datetime.utcnow)
