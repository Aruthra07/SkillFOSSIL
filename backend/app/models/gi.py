from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class GISource(Base):
    __tablename__ = "gi_sources"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(220), nullable=False)
    publisher = Column(String(200), default="Intellectual Property India (IP India)", nullable=False)
    official_url = Column(String(500), nullable=False)
    document_reference = Column(String(220), default="", nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GIProduct(Base):
    __tablename__ = "gi_products"

    id = Column(String(36), primary_key=True, default=new_id)
    slug = Column(String(180), unique=True, nullable=False, index=True)
    name = Column(String(220), nullable=False, index=True)
    tamil_name = Column(String(240), default="", nullable=False, index=True)
    alternate_names_json = Column(Text, default="[]", nullable=False)
    category = Column(String(80), nullable=False, index=True)
    state = Column(String(120), nullable=False, index=True)
    district = Column(String(140), default="", nullable=False, index=True)
    geographical_region = Column(String(200), nullable=False)
    geographical_area = Column(Text, default="", nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    boundary_geojson = Column(Text, default="{}", nullable=False)
    description = Column(Text, nullable=False)
    detailed_description = Column(Text, default="", nullable=False)
    traditional_method = Column(Text, default="", nullable=False)
    cultural_practices = Column(Text, default="", nullable=False)
    geographical_characteristics = Column(Text, default="", nullable=False)
    historical_evolution = Column(Text, default="", nullable=False)
    communities_involved = Column(Text, default="", nullable=False)
    materials_json = Column(Text, default="[]", nullable=False)
    current_challenges = Column(Text, default="", nullable=False)
    primary_image_json = Column(Text, default="{}", nullable=False)
    image_gallery_json = Column(Text, default="[]", nullable=False)
    secondary_sources_json = Column(Text, default="[]", nullable=False)
    translations_json = Column(Text, default="{}", nullable=False)
    linked_skill_id = Column(String(36), ForeignKey("skills.id", ondelete="SET NULL"), nullable=True)
    linked_cultural_record_id = Column(String(36), ForeignKey("cultural_records.id", ondelete="SET NULL"), nullable=True)
    verification_status = Column(String(120), default="Verified Official Registry Record", nullable=False)
    last_verified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    is_demonstration = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GIRegistration(Base):
    __tablename__ = "gi_registrations"

    id = Column(String(36), primary_key=True, default=new_id)
    gi_product_id = Column(String(36), ForeignKey("gi_products.id", ondelete="CASCADE"), nullable=False, index=True)
    gi_source_id = Column(String(36), ForeignKey("gi_sources.id", ondelete="SET NULL"), nullable=True)
    application_number = Column(String(64), nullable=False, index=True)
    certificate_number = Column(String(64), default="", nullable=False)
    filing_date = Column(String(64), default="", nullable=False)
    registration_date = Column(String(64), default="", nullable=False)
    registration_status = Column(String(64), default="Registered", nullable=False, index=True)
    applicant_name = Column(String(260), default="", nullable=False)
    authorised_users_note = Column(Text, default="", nullable=False)
    official_registry_url = Column(String(500), default="https://search.ipindia.gov.in/GIRPublicSearch/", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
