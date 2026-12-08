from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class Practitioner(Base):
    __tablename__ = "practitioners"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    display_name = Column(String(160), nullable=False, index=True)
    region = Column(String(140), nullable=False, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    primary_skill = Column(String(140), nullable=False, index=True)
    expertise_summary = Column(Text, default="", nullable=False)
    years_experience = Column(Integer, nullable=True)
    tools_json = Column(Text, default="[]", nullable=False)
    materials_json = Column(Text, default="[]", nullable=False)
    techniques_json = Column(Text, default="[]", nullable=False)
    languages_json = Column(Text, default='["English"]', nullable=False)
    training_available = Column(Boolean, default=False, nullable=False)
    portfolio_notes = Column(Text, default="", nullable=False)
    contact_consent = Column(Boolean, default=False, nullable=False)
    contact_channel = Column(String(120), default="Through Archive Request", nullable=False)
    visibility = Column(String(24), default="public", nullable=False, index=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Skill(Base):
    __tablename__ = "skills"

    id = Column(String(36), primary_key=True, default=new_id)
    slug = Column(String(160), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    region = Column(String(140), nullable=False, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    description = Column(Text, nullable=False)
    tools_json = Column(Text, default="[]", nullable=False)
    materials_json = Column(Text, default="[]", nullable=False)
    techniques_json = Column(Text, default="[]", nullable=False)
    documentation_status = Column(String(48), default="Documented", nullable=False)
    external_decline_evidence = Column(Text, default="", nullable=False)
    verification_status = Column(String(48), default="Verified Record", nullable=False)
    visibility = Column(String(24), default="public", nullable=False, index=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class SkillDocumentation(Base):
    __tablename__ = "skill_documentations"

    id = Column(String(36), primary_key=True, default=new_id)
    skill_id = Column(String(36), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    practitioner_id = Column(String(36), ForeignKey("practitioners.id", ondelete="SET NULL"), nullable=True)
    author_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(220), nullable=False)
    preparation_notes = Column(Text, default="", nullable=False)
    steps_json = Column(Text, default="[]", nullable=False)
    common_mistakes = Column(Text, default="", nullable=False)
    safety_considerations = Column(Text, default="", nullable=False)
    regional_variations = Column(Text, default="", nullable=False)
    learning_requirements = Column(Text, default="", nullable=False)
    media_refs_json = Column(Text, default="[]", nullable=False)
    review_status = Column(String(32), default="Published", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class TrainingRequest(Base):
    __tablename__ = "training_requests"

    id = Column(String(36), primary_key=True, default=new_id)
    skill_id = Column(String(36), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    practitioner_id = Column(String(36), ForeignKey("practitioners.id", ondelete="CASCADE"), nullable=False, index=True)
    learner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    request_type = Column(String(48), default="apprenticeship_inquiry", nullable=False)  # apprenticeship_inquiry, workshop, institutional_sponsorship
    message = Column(Text, nullable=False)
    status = Column(String(32), default="Pending", nullable=False, index=True)  # Pending, Accepted, Declined
    practitioner_reply = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
