from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class Source(Base):
    __tablename__ = "sources"

    id = Column(String(36), primary_key=True, default=new_id)
    title = Column(String(255), nullable=False, index=True)
    author = Column(String(200), default="", nullable=False)
    institution = Column(String(200), default="", nullable=False)
    publication_date = Column(String(64), default="", nullable=False)
    source_type = Column(String(64), nullable=False, index=True)
    url_or_identifier = Column(String(500), default="", nullable=False)
    page_or_section = Column(String(120), default="", nullable=False)
    access_date = Column(String(64), default="", nullable=False)
    attribution = Column(Text, default="", nullable=False)
    reviewer_notes = Column(Text, default="", nullable=False)
    verification_status = Column(String(40), default="Community Contribution", nullable=False, index=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (Index("ix_claims_entity", "entity_type", "entity_id"),)

    id = Column(String(36), primary_key=True, default=new_id)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(36), nullable=False)
    claim_text = Column(Text, nullable=False)
    epistemic_label = Column(String(48), default="Community Contribution", nullable=False)
    uncertainty_note = Column(Text, default="", nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Citation(Base):
    __tablename__ = "citations"
    __table_args__ = (Index("ix_citations_entity", "entity_type", "entity_id"),)

    id = Column(String(36), primary_key=True, default=new_id)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True)
    claim_id = Column(String(36), ForeignKey("claims.id", ondelete="SET NULL"), nullable=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(36), nullable=False)
    note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    __table_args__ = (Index("ix_consent_subject", "subject_type", "subject_id"),)

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_type = Column(String(64), nullable=False)
    subject_id = Column(String(36), nullable=False)
    allow_recording = Column(Boolean, default=False, nullable=False)
    allow_transcription = Column(Boolean, default=False, nullable=False)
    allow_ai_processing = Column(Boolean, default=False, nullable=False)
    allow_public_publication = Column(Boolean, default=False, nullable=False)
    allow_research_citation = Column(Boolean, default=False, nullable=False)
    allow_model_training = Column(Boolean, default=False, nullable=False)
    cultural_restriction_note = Column(Text, default="", nullable=False)
    withdrawn_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_entity", "entity_type", "entity_id"),)

    id = Column(String(36), primary_key=True, default=new_id)
    actor_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(80), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(36), nullable=False)
    summary = Column(Text, nullable=False)
    before_json = Column(Text, nullable=True)
    after_json = Column(Text, nullable=True)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    consent_changed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
