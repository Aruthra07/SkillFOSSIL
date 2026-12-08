from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class GeographicalRegion(Base):
    __tablename__ = "geographical_regions"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(160), nullable=False, index=True)
    district = Column(String(120), default="", nullable=False, index=True)
    state = Column(String(120), default="", nullable=False, index=True)
    country = Column(String(80), default="India", nullable=False)
    centroid_lat = Column(Float, nullable=True)
    centroid_lng = Column(Float, nullable=True)
    geography_notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CulturalPlace(Base):
    __tablename__ = "cultural_places"
    __table_args__ = (Index("ix_cultural_places_coords", "latitude", "longitude"),)

    id = Column(String(36), primary_key=True, default=new_id)
    slug = Column(String(200), unique=True, nullable=False, index=True)
    name = Column(String(220), nullable=False, index=True)
    local_name = Column(String(220), default="", nullable=False)
    region_id = Column(String(36), ForeignKey("geographical_regions.id", ondelete="SET NULL"), nullable=True)
    district = Column(String(120), default="", nullable=False, index=True)
    state = Column(String(120), default="", nullable=False, index=True)
    country = Column(String(80), default="India", nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation_m = Column(Float, nullable=True)
    place_category = Column(String(80), default="Historical Place", nullable=False, index=True)
    historical_background = Column(Text, default="", nullable=False)
    cultural_significance = Column(Text, default="", nullable=False)
    architectural_style = Column(String(180), default="", nullable=False)
    historical_periods_json = Column(Text, default="[]", nullable=False)
    communities_json = Column(Text, default="[]", nullable=False)
    festivals_json = Column(Text, default="[]", nullable=False)
    visitor_facilities_json = Column(Text, default="[]", nullable=False)
    accessibility_info = Column(Text, default="", nullable=False)
    gallery_json = Column(Text, default="[]", nullable=False)
    external_ref_id = Column(String(120), default="", nullable=False)
    source_name = Column(String(180), default="OpenStreetMap / Nominatim", nullable=False)
    source_url = Column(String(500), default="", nullable=False)
    verification_status = Column(String(48), default="Verified Record", nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class PlaceAlias(Base):
    __tablename__ = "place_aliases"

    id = Column(String(36), primary_key=True, default=new_id)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=False, index=True)
    alias_name = Column(String(220), nullable=False, index=True)
    language_code = Column(String(16), default="en", nullable=False)
    alias_type = Column(String(48), default="historical_or_local", nullable=False)


class HistoricalRecord(Base):
    __tablename__ = "historical_records"

    id = Column(String(36), primary_key=True, default=new_id)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(240), nullable=False)
    period_label = Column(String(140), default="", nullable=False)
    date_precision = Column(String(32), default="approximate", nullable=False)
    summary = Column(Text, nullable=False)
    epistemic_status = Column(String(48), default="Verified Record", nullable=False)
    source_url = Column(String(500), default="", nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CulturalPractice(Base):
    __tablename__ = "cultural_practices"

    id = Column(String(36), primary_key=True, default=new_id)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=True, index=True)
    cultural_record_id = Column(String(36), ForeignKey("cultural_records.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(200), nullable=False, index=True)
    practice_type = Column(String(80), default="Tradition", nullable=False)
    description = Column(Text, default="", nullable=False)
    season_or_timing = Column(String(120), default="", nullable=False)
    source_url = Column(String(500), default="", nullable=False)


class NearbyPlace(Base):
    __tablename__ = "nearby_places"
    __table_args__ = (Index("ix_nearby_anchor_cat", "anchor_place_id", "category"),)

    id = Column(String(36), primary_key=True, default=new_id)
    anchor_place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=False, index=True)
    osm_id = Column(String(80), default="", nullable=False)
    name = Column(String(220), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    distance_km = Column(Float, nullable=False)
    address = Column(String(300), default="", nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    opening_hours = Column(String(180), default="", nullable=False)
    website = Column(String(320), default="", nullable=False)
    phone = Column(String(80), default="", nullable=False)
    data_source = Column(String(120), default="OpenStreetMap Overpass API", nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AccommodationRecord(Base):
    __tablename__ = "accommodation_records"

    id = Column(String(36), primary_key=True, default=new_id)
    anchor_place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=False, index=True)
    osm_id = Column(String(80), default="", nullable=False)
    name = Column(String(220), nullable=False)
    stay_type = Column(String(64), nullable=False, index=True)  # hotel, guest_house, hostel, homestay, lodge, ashram
    distance_km = Column(Float, nullable=False)
    address = Column(String(300), default="", nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    website = Column(String(320), default="", nullable=False)
    phone = Column(String(80), default="", nullable=False)
    accessibility_info = Column(String(220), default="", nullable=False)
    facilities_json = Column(Text, default="[]", nullable=False)
    price_note = Column(String(160), default="Check official provider for current tariffs", nullable=False)
    availability_status = Column(String(120), default="Live availability unverified — open official/booking link", nullable=False)
    data_source = Column(String(120), default="OpenStreetMap Overpass API", nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SavedPlace(Base):
    __tablename__ = "saved_places"
    __table_args__ = (Index("ix_saved_places_user_place", "user_id", "place_id", unique=True),)

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=False)
    personal_note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
