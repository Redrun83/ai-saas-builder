from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean, Enum, UniqueConstraint, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import datetime

Base = declarative_base()

class Organization(Base):
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    memberships = relationship("Membership", back_populates="organization")
    users = relationship("User", secondary="memberships", back_populates="organizations")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    memberships = relationship("Membership", back_populates="user")
    organizations = relationship("Organization", secondary="memberships", back_populates="users")

class Membership(Base):
    __tablename__ = "memberships"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    role = Column(String(32), default="member")  # member, admin, owner
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    user = relationship("User", back_populates="memberships")
    organization = relationship("Organization", back_populates="memberships")
    __table_args__ = (UniqueConstraint('user_id', 'organization_id', name='_user_org_uc'),)

class Control(Base):
    __tablename__ = "controls"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="pending")  # pending, completed, failed
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)  # null for global controls
    evidences = relationship("Evidence", back_populates="control")
    # Regulatory linkage
    control_mappings = relationship("ControlMapping", back_populates="control")

class Evidence(Base):
    __tablename__ = "evidences"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(256), nullable=False)
    path = Column(String(512), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    control_id = Column(Integer, ForeignKey("controls.id"), nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    control = relationship("Control", back_populates="evidences")

# Regulatory Data Model
class Regulation(Base):
    __tablename__ = "regulations"
    id = Column(Integer, primary_key=True, index=True)
    celex_id = Column(String(32), unique=True, nullable=True)
    title = Column(String(256), nullable=False)
    description = Column(Text, nullable=True)
    source_url = Column(String(512), nullable=True)
    effective_date = Column(DateTime, nullable=True)
    last_checked = Column(DateTime, default=datetime.datetime.utcnow)
    versions = relationship("RegulationVersion", back_populates="regulation")
    articles = relationship("LegalArticle", back_populates="regulation")

class RegulationVersion(Base):
    __tablename__ = "regulation_versions"
    id = Column(Integer, primary_key=True, index=True)
    regulation_id = Column(Integer, ForeignKey("regulations.id"), nullable=False)
    version = Column(String(32), nullable=False)
    published_at = Column(DateTime, nullable=True)
    regulation = relationship("Regulation", back_populates="versions")

class LegalArticle(Base):
    __tablename__ = "legal_articles"
    id = Column(Integer, primary_key=True, index=True)
    regulation_id = Column(Integer, ForeignKey("regulations.id"), nullable=False)
    article_number = Column(String(32), nullable=False)
    title = Column(String(256), nullable=True)
    text = Column(Text, nullable=False)
    regulation = relationship("Regulation", back_populates="articles")
    obligations = relationship("Obligation", back_populates="article")

class Obligation(Base):
    __tablename__ = "obligations"
    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey("legal_articles.id"), nullable=False)
    text = Column(Text, nullable=False)
    normalized_text = Column(Text, nullable=True)
    article = relationship("LegalArticle", back_populates="obligations")
    control_mappings = relationship("ControlMapping", back_populates="obligation")

class ControlMapping(Base):
    __tablename__ = "control_mappings"
    id = Column(Integer, primary_key=True, index=True)
    obligation_id = Column(Integer, ForeignKey("obligations.id"), nullable=False)
    control_id = Column(Integer, ForeignKey("controls.id"), nullable=False)
    mapping_confidence = Column(Integer, nullable=True)  # 0-100
    mapping_method = Column(String(64), nullable=True)  # e.g., 'manual', 'llm', 'rule-based'
    obligation = relationship("Obligation", back_populates="control_mappings")
    control = relationship("Control", back_populates="control_mappings")
    evidence_requirements = relationship("EvidenceRequirement", back_populates="control_mapping")
    __table_args__ = (UniqueConstraint('obligation_id', 'control_id', name='_obligation_control_uc'),)

class EvidenceRequirement(Base):
    __tablename__ = "evidence_requirements"
    id = Column(Integer, primary_key=True, index=True)
    control_mapping_id = Column(Integer, ForeignKey("control_mappings.id"), nullable=False)
    requirement_type = Column(String(64), nullable=False)  # e.g., 'questionnaire', 'document', 'integration', 'signal'
    description = Column(Text, nullable=True)
    weight = Column(Integer, nullable=True)  # for scoring
    control_mapping = relationship("ControlMapping", back_populates="evidence_requirements")
