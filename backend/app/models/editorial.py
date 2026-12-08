from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class RSSSource(Base):
    __tablename__ = "rss_sources"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(200), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    feed_url = Column(String(500), unique=True, nullable=False)
    site_url = Column(String(500), default="", nullable=False)
    license_note = Column(String(240), default="Publisher RSS excerpt; full text on original site", nullable=False)
    attribution = Column(String(240), default="", nullable=False)
    update_frequency_hours = Column(Integer, default=12, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    reliability_status = Column(String(48), default="Active", nullable=False)
    last_fetched_at = Column(DateTime(timezone=True), nullable=True)
    last_failed_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RSSArticle(Base):
    __tablename__ = "rss_articles"
    __table_args__ = (Index("ix_rss_articles_cat_pub", "category", "published_at"),)

    id = Column(String(36), primary_key=True, default=new_id)
    rss_source_id = Column(String(36), ForeignKey("rss_sources.id", ondelete="CASCADE"), nullable=False, index=True)
    canonical_url = Column(String(600), unique=True, nullable=False)
    content_fingerprint = Column(String(64), nullable=False, index=True)
    title = Column(String(320), nullable=False, index=True)
    excerpt = Column(Text, default="", nullable=False)
    author = Column(String(180), default="", nullable=False)
    image_url = Column(String(600), default="", nullable=False)
    category = Column(String(80), nullable=False, index=True)
    region_tag = Column(String(120), default="", nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReadingProgress(Base):
    __tablename__ = "reading_progress"
    __table_args__ = (Index("ix_reading_user_story", "user_id", "story_type", "story_id", unique=True),)

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    story_type = Column(String(48), nullable=False)  # culture, heritage, rss_article, gi_story
    story_id = Column(String(64), nullable=False)
    title = Column(String(240), default="", nullable=False)
    current_page = Column(Integer, default=1, nullable=False)
    total_pages = Column(Integer, default=1, nullable=False)
    font_size = Column(Integer, default=17, nullable=False)
    line_spacing = Column(String(16), default="1.75", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class SavedStory(Base):
    __tablename__ = "saved_stories"
    __table_args__ = (Index("ix_saved_stories_user_item", "user_id", "story_type", "story_id", unique=True),)

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    story_type = Column(String(48), nullable=False)
    story_id = Column(String(64), nullable=False)
    title = Column(String(260), nullable=False)
    source_url = Column(String(500), default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserLanguagePreference(Base):
    __tablename__ = "user_language_preferences"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    language_code = Column(String(16), default="en", nullable=False)
    show_original_scripts = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class UserThemePreference(Base):
    __tablename__ = "user_theme_preferences"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    theme_mode = Column(String(32), default="daylight", nullable=False)  # daylight, candlelight, night
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class SourceProvenance(Base):
    __tablename__ = "source_provenance"

    id = Column(String(36), primary_key=True, default=new_id)
    source_name = Column(String(200), nullable=False)
    source_category = Column(String(80), nullable=False, index=True)
    official_url = Column(String(500), nullable=False)
    data_format = Column(String(64), default="JSON/REST", nullable=False)
    license_name = Column(String(160), default="Open / Public", nullable=False)
    access_method = Column(String(120), default="Server-side HTTP", nullable=False)
    update_frequency = Column(String(64), default="On-demand / Cached", nullable=False)
    attribution_requirement = Column(Text, default="", nullable=False)
    reliability_status = Column(String(48), default="Active", nullable=False)
    last_successful_at = Column(DateTime(timezone=True), nullable=True)
    last_failed_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, default="", nullable=False)


class DataSyncLog(Base):
    __tablename__ = "data_sync_logs"

    id = Column(String(36), primary_key=True, default=new_id)
    source_name = Column(String(200), nullable=False, index=True)
    sync_type = Column(String(64), nullable=False)  # rss, gi, gtfs, osm, wikipedia
    status = Column(String(32), nullable=False)  # success, fallback, failed
    records_processed = Column(Integer, default=0, nullable=False)
    message = Column(Text, default="", nullable=False)
    synced_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
