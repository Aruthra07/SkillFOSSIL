from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class KnowledgeKeeper(Base):
    __tablename__ = "knowledge_keepers"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    display_name = Column(String(160), nullable=False, index=True)
    biography = Column(Text, default="", nullable=False)
    knowledge_areas_json = Column(Text, default="[]", nullable=False)
    languages_json = Column(Text, default='["English"]', nullable=False)
    region = Column(String(140), default="", nullable=False)
    region_consent = Column(Boolean, default=False, nullable=False)
    legacy_group = Column(String(80), default="Elders", nullable=False)  # Grandparents, Teachers, Artisans, Elders...
    visibility = Column(String(24), default="public", nullable=False, index=True)
    consent_id = Column(String(36), ForeignKey("consent_records.id", ondelete="SET NULL"), nullable=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(String(36), primary_key=True, default=new_id)
    keeper_id = Column(String(36), ForeignKey("knowledge_keepers.id", ondelete="CASCADE"), nullable=False, index=True)
    interviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(220), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    language = Column(String(32), default="English", nullable=False)
    status = Column(String(32), default="Draft", nullable=False, index=True)  # Draft, Recorded, Transcribed, Approved, Published
    visibility = Column(String(24), default="private", nullable=False, index=True)
    recorded_at = Column(DateTime(timezone=True), nullable=True)
    media_asset_id = Column(String(36), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True)
    interviewer_notes = Column(Text, default="", nullable=False)
    ai_summary = Column(Text, default="", nullable=False)
    extracted_knowledge_json = Column(Text, default="{}", nullable=False)
    consent_id = Column(String(36), ForeignKey("consent_records.id", ondelete="SET NULL"), nullable=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class InterviewSegment(Base):
    __tablename__ = "interview_segments"

    id = Column(String(36), primary_key=True, default=new_id)
    interview_id = Column(String(36), ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    segment_order = Column(Integer, default=0, nullable=False)
    prompt_question = Column(Text, default="", nullable=False)
    response_text = Column(Text, default="", nullable=False)
    start_sec = Column(Float, default=0.0, nullable=False)
    end_sec = Column(Float, default=0.0, nullable=False)
    topics_json = Column(Text, default="[]", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
