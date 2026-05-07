from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from database import Base

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    country = Column(String, default="EU")
    sector = Column(String, nullable=True)
    size = Column(String, default="SME")
    created_at = Column(DateTime, default=datetime.utcnow)
    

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
