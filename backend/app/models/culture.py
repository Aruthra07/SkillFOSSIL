from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class Place(Base):
    __tablename__ = "places"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(180), nullable=False, index=True)
    region = Column(String(140), nullable=False, index=True)
    country = Column(String(80), default="India", nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    is_approximate_location = Column(Boolean, default=True, nullable=False)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Community(Base):
    __tablename__ = "communities"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(160), nullable=False, index=True)
    region = Column(String(140), default="", nullable=False)
    language = Column(String(64), default="", nullable=False)
    description = Column(Text, default="", nullable=False)
    cultural_protocol_note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Person(Base):
    __tablename__ = "people"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(160), nullable=False, index=True)
    role_or_title = Column(String(160), default="", nullable=False)
    era_or_dates = Column(String(120), default="", nullable=False)
    region = Column(String(120), default="", nullable=False)
    biography = Column(Text, default="", nullable=False)
    is_public_historical = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Tradition(Base):
    __tablename__ = "traditions"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(180), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    region = Column(String(120), default="", nullable=False)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CulturalRecord(Base):
    __tablename__ = "cultural_records"

    id = Column(String(36), primary_key=True, default=new_id)
    slug = Column(String(180), unique=True, nullable=False, index=True)
    name = Column(String(220), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    region = Column(String(140), nullable=False, index=True)
    language = Column(String(64), default="English", nullable=False, index=True)
    description = Column(Text, nullable=False)
    historical_context = Column(Text, default="", nullable=False)
    date_precision = Column(String(32), default="approximate", nullable=False)
    period_label = Column(String(120), default="", nullable=False)
    start_year = Column(Integer, nullable=True)
    end_year = Column(Integer, nullable=True)
    materials_json = Column(Text, default="[]", nullable=False)
    techniques_json = Column(Text, default="[]", nullable=False)
    communities_json = Column(Text, default="[]", nullable=False)
    people_json = Column(Text, default="[]", nullable=False)
    media_urls_json = Column(Text, default="[]", nullable=False)
    place_id = Column(String(36), ForeignKey("places.id", ondelete="SET NULL"), nullable=True)
    tradition_id = Column(String(36), ForeignKey("traditions.id", ondelete="SET NULL"), nullable=True)
    verification_status = Column(String(48), default="Verified Record", nullable=False, index=True)
    review_status = Column(String(32), default="Published", nullable=False, index=True)
    visibility = Column(String(24), default="public", nullable=False, index=True)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    contributor_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
