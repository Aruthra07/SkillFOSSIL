from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id = Column(String(36), primary_key=True, default=new_id)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)
    mime_type = Column(String(120), nullable=False)
    media_kind = Column(String(32), nullable=False, index=True)  # image, video, audio, document
    file_size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    visibility = Column(String(24), default="private", nullable=False, index=True)
    share_token = Column(String(64), nullable=True, unique=True)
    processing_status = Column(String(32), default="pending", nullable=False)
    processing_notes = Column(Text, default="", nullable=False)
    duration_seconds = Column(Float, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Memory(Base):
    __tablename__ = "memories"
    __table_args__ = (Index("ix_memories_owner_date", "owner_id", "captured_at"),)

    id = Column(String(36), primary_key=True, default=new_id)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    media_asset_id = Column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(220), nullable=False)
    description = Column(Text, default="", nullable=False)
    personal_collection = Column(String(120), default="Family Archive", nullable=False, index=True)
    captured_at = Column(DateTime(timezone=True), nullable=True)
    location_label = Column(String(160), default="", nullable=False)
    people_labels_json = Column(Text, default="[]", nullable=False)
    topics_json = Column(Text, default="[]", nullable=False)
    ai_caption = Column(Text, default="", nullable=False)
    ai_summary = Column(Text, default="", nullable=False)
    ocr_text = Column(Text, default="", nullable=False)
    visibility = Column(String(24), default="private", nullable=False, index=True)
    private_notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class DocumentIndex(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=new_id)
    memory_id = Column(String(36), ForeignKey("memories.id", ondelete="CASCADE"), nullable=False, index=True)
    extracted_text = Column(Text, default="", nullable=False)
    entities_json = Column(Text, default="[]", nullable=False)
    page_count = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(String(36), primary_key=True, default=new_id)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    memory_id = Column(String(36), ForeignKey("memories.id", ondelete="CASCADE"), nullable=True, index=True)
    interview_id = Column(String(36), nullable=True, index=True)
    language = Column(String(32), default="en", nullable=False)
    full_text = Column(Text, default="", nullable=False)
    segments_json = Column(Text, default="[]", nullable=False)  # [{start_sec, end_sec, speaker, text}]
    transcription_engine = Column(String(64), default="manual_or_fallback", nullable=False)
    is_ai_generated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SemanticChunk(Base):
    __tablename__ = "semantic_chunks"
    __table_args__ = (Index("ix_semantic_owner_module", "owner_id", "module"),)

    id = Column(String(36), primary_key=True, default=new_id)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    module = Column(String(32), nullable=False, index=True)
    ref_id = Column(String(36), nullable=False, index=True)
    visibility = Column(String(24), default="private", nullable=False, index=True)
    chunk_text = Column(Text, nullable=False)
    timestamp_sec = Column(Float, nullable=True)
    embedding_json = Column(Text, default="[]", nullable=False)
    metadata_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
