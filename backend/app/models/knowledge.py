from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class KnowledgeNode(Base):
    __tablename__ = "knowledge_nodes"
    __table_args__ = (Index("ix_knodes_ref", "module", "ref_id"),)

    id = Column(String(36), primary_key=True, default=new_id)
    node_type = Column(String(48), nullable=False, index=True)
    module = Column(String(32), nullable=False, index=True)
    ref_id = Column(String(36), nullable=True)
    label = Column(String(200), nullable=False, index=True)
    region = Column(String(120), default="", nullable=False, index=True)
    summary = Column(Text, default="", nullable=False)
    visibility = Column(String(24), default="public", nullable=False, index=True)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    metadata_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class KnowledgeRelationship(Base):
    __tablename__ = "knowledge_relationships"
    __table_args__ = (Index("ix_krel_endpoints", "source_node_id", "target_node_id"),)

    id = Column(String(36), primary_key=True, default=new_id)
    source_node_id = Column(String(36), ForeignKey("knowledge_nodes.id", ondelete="CASCADE"), nullable=False)
    target_node_id = Column(String(36), ForeignKey("knowledge_nodes.id", ondelete="CASCADE"), nullable=False)
    relationship_type = Column(String(64), nullable=False, index=True)
    description = Column(Text, default="", nullable=False)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    verification_label = Column(String(48), default="Verified Record", nullable=False)
    confidence = Column(Float, default=1.0, nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Collection(Base):
    __tablename__ = "collections"

    id = Column(String(36), primary_key=True, default=new_id)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, default="", nullable=False)
    collection_kind = Column(String(48), default="general", nullable=False, index=True)
    visibility = Column(String(24), default="private", nullable=False, index=True)
    share_token = Column(String(64), nullable=True, unique=True)
    is_exhibition = Column(Boolean, default=False, nullable=False)
    curator_name = Column(String(120), default="", nullable=False)
    exhibition_theme = Column(String(80), default="parchment", nullable=False)
    notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class CollectionItem(Base):
    __tablename__ = "collection_items"

    id = Column(String(36), primary_key=True, default=new_id)
    collection_id = Column(String(36), ForeignKey("collections.id", ondelete="CASCADE"), nullable=False, index=True)
    module = Column(String(32), nullable=False)
    item_id = Column(String(36), nullable=False)
    title = Column(String(200), nullable=False)
    curator_note = Column(Text, default="", nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    added_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (Index("ix_bookmarks_user_item", "user_id", "module", "item_id", unique=True),)

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module = Column(String(32), nullable=False)
    item_id = Column(String(36), nullable=False)
    title = Column(String(200), nullable=False)
    note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(48), default="archive", nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    link_path = Column(String(255), default="", nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Contribution(Base):
    __tablename__ = "contributions"

    id = Column(String(36), primary_key=True, default=new_id)
    contributor_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module = Column(String(32), nullable=False, index=True)
    target_id = Column(String(36), nullable=True)
    title = Column(String(220), nullable=False)
    summary = Column(Text, default="", nullable=False)
    payload_json = Column(Text, default="{}", nullable=False)
    status = Column(String(32), default="Submitted", nullable=False, index=True)
    verification_label = Column(String(48), default="Community Contribution", nullable=False)
    attribution_name = Column(String(120), default="", nullable=False)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    consent_id = Column(String(36), ForeignKey("consent_records.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Review(Base):
    __tablename__ = "reviews"

    id = Column(String(36), primary_key=True, default=new_id)
    contribution_id = Column(String(36), ForeignKey("contributions.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision = Column(String(32), nullable=False)
    notes = Column(Text, default="", nullable=False)
    source_verified = Column(Boolean, default=False, nullable=False)
    consent_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Correction(Base):
    __tablename__ = "corrections"

    id = Column(String(36), primary_key=True, default=new_id)
    requester_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    module = Column(String(32), nullable=False, index=True)
    entity_id = Column(String(36), nullable=False, index=True)
    field_name = Column(String(80), nullable=False)
    proposed_value = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    source_reference = Column(Text, default="", nullable=False)
    status = Column(String(32), default="Open", nullable=False, index=True)
    reviewer_notes = Column(Text, default="", nullable=False)
    reviewed_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
