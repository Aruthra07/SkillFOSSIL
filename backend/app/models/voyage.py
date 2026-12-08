from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class RegionalFood(Base):
    __tablename__ = "regional_foods"

    id = Column(String(36), primary_key=True, default=new_id)
    slug = Column(String(160), unique=True, nullable=False, index=True)
    name = Column(String(180), nullable=False, index=True)
    local_name = Column(String(180), default="", nullable=False)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="SET NULL"), nullable=True, index=True)
    district = Column(String(120), default="", nullable=False, index=True)
    state = Column(String(120), default="", nullable=False, index=True)
    cuisine_subregion = Column(String(120), default="", nullable=False, index=True)
    dish_category = Column(String(80), default="Famous Local Dish", nullable=False)
    short_description = Column(Text, default="", nullable=False)
    ingredients_json = Column(Text, default="[]", nullable=False)
    speciality_note = Column(Text, default="", nullable=False)
    festival_tradition = Column(String(240), default="", nullable=False)
    iconic_venues_json = Column(Text, default="[]", nullable=False)
    translations_json = Column(Text, default="{}", nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    image_json = Column(Text, default="{}", nullable=False)
    source_name = Column(String(180), default="Regional Culinary Heritage Documentation", nullable=False)
    source_url = Column(String(500), default="", nullable=False)
    verification_status = Column(String(64), default="Verified Cultural Tradition", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DestinationHighlight(Base):
    __tablename__ = "destination_highlights"

    id = Column(String(36), primary_key=True, default=new_id)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    stamp_code = Column(String(64), unique=True, nullable=False)
    stamp_title = Column(String(160), nullable=False)
    stamp_subtitle = Column(String(180), default="", nullable=False)
    emblem_type = Column(String(48), default="compass", nullable=False)
    curiosity_fact = Column(Text, nullable=False)
    hidden_gem_name = Column(String(180), default="", nullable=False)
    hidden_gem_note = Column(Text, default="", nullable=False)
    quiz_question = Column(Text, nullable=False)
    quiz_options_json = Column(Text, default="[]", nullable=False)
    quiz_correct_index = Column(Integer, default=0, nullable=False)
    quiz_explanation = Column(Text, default="", nullable=False)
    translations_json = Column(Text, default="{}", nullable=False)
    source_url = Column(String(500), default="", nullable=False)


class ExplorerProgress(Base):
    __tablename__ = "explorer_progress"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    preferred_travel_mode = Column(String(32), default="train", nullable=False)
    discovered_places_json = Column(Text, default="[]", nullable=False)
    collected_stamps_json = Column(Text, default="[]", nullable=False)
    earned_badges_json = Column(Text, default="[]", nullable=False)
    completed_quizzes_json = Column(Text, default="[]", nullable=False)
    dial_spins_count = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
