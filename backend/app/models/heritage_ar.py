from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class HeritageSite(Base):
    __tablename__ = "heritage_sites"

    id = Column(String(36), primary_key=True, default=new_id)
    slug = Column(String(180), unique=True, nullable=False, index=True)
    name = Column(String(220), nullable=False, index=True)
    site_type = Column(String(64), nullable=False, index=True)
    region = Column(String(140), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    historical_period = Column(String(140), nullable=False)
    date_precision = Column(String(32), default="verified", nullable=False)
    architectural_details = Column(Text, default="", nullable=False)
    documented_history = Column(Text, default="", nullable=False)
    inscriptions_json = Column(Text, default="[]", nullable=False)
    related_traditions_json = Column(Text, default="[]", nullable=False)
    timeline_events_json = Column(Text, default="[]", nullable=False)
    reconstruction_layers_json = Column(Text, default="[]", nullable=False)  # [{layer_name, epistemic_category, description}]
    model_3d_config_json = Column(Text, default="{}", nullable=False)
    audio_narration_text = Column(Text, default="", nullable=False)
    ar_readiness_status = Column(String(64), default="architecture_ready_not_deployed", nullable=False)
    research_notes = Column(Text, default="", nullable=False)
    verification_status = Column(String(48), default="Verified Record", nullable=False)
    visibility = Column(String(24), default="public", nullable=False, index=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class HistoricalObject(Base):
    __tablename__ = "historical_objects"

    id = Column(String(36), primary_key=True, default=new_id)
    site_id = Column(String(36), ForeignKey("heritage_sites.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    object_type = Column(String(64), nullable=False)
    period_label = Column(String(120), default="", nullable=False)
    material = Column(String(120), default="", nullable=False)
    description = Column(Text, default="", nullable=False)
    provenance_note = Column(Text, default="", nullable=False)
    verification_status = Column(String(48), default="Verified Record", nullable=False)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class HeritageTrail(Base):
    __tablename__ = "heritage_trails"

    id = Column(String(36), primary_key=True, default=new_id)
    title = Column(String(200), nullable=False, index=True)
    region = Column(String(140), nullable=False)
    description = Column(Text, default="", nullable=False)
    estimated_duration_hours = Column(Float, default=2.0, nullable=False)
    creator_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    visibility = Column(String(24), default="public", nullable=False)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class HeritageTrailStop(Base):
    __tablename__ = "heritage_trail_stops"

    id = Column(String(36), primary_key=True, default=new_id)
    trail_id = Column(String(36), ForeignKey("heritage_trails.id", ondelete="CASCADE"), nullable=False, index=True)
    site_id = Column(String(36), ForeignKey("heritage_sites.id", ondelete="CASCADE"), nullable=False)
    stop_order = Column(Integer, default=1, nullable=False)
    audio_guide_script = Column(Text, default="", nullable=False)
    stop_note = Column(Text, default="", nullable=False)
