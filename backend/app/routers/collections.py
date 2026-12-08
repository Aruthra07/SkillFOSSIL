import json
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import get_current_user, get_optional_current_user
from app.models.auth import User
from app.models.knowledge import (
    Bookmark,
    Collection,
    CollectionItem,
    Contribution,
    Correction,
    Notification,
)
from app.models.provenance import Citation, ConsentRecord, Source


router = APIRouter(tags=["Collections, Provenance & Contributions"])


class CollectionCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    collection_kind: str = "general"
    visibility: str = "private"  # private, shared_link, public
    is_exhibition: bool = False
    curator_name: str = ""
    exhibition_theme: str = "parchment"
    notes: str = ""


class CollectionItemAddRequest(BaseModel):
    module: str
    item_id: str
    title: str
    curator_note: str = ""
    sort_order: int = 0


class BookmarkCreateRequest(BaseModel):
    module: str
    item_id: str
    title: str
    note: str = ""


class SourceCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    author: str = ""
    institution: str = ""
    publication_date: str = ""
    source_type: str = "Community documentation"
    url_or_identifier: str = ""
    page_or_section: str = ""
    access_date: str = ""
    attribution: str = ""


class ContributionCreateRequest(BaseModel):
    module: str
    title: str = Field(min_length=3, max_length=220)
    summary: str = ""
    payload: dict = {}
    attribution_name: str = ""
    source_id: Optional[str] = None
    allow_public_publication: bool = True
    allow_ai_processing: bool = False
    cultural_restriction_note: str = ""


class CorrectionCreateRequest(BaseModel):
    module: str
    entity_id: str
    field_name: str
    proposed_value: str
    reason: str = Field(min_length=5)
    source_reference: str = ""


def _serialize_collection(c: Collection, db: Session) -> dict:
    items = (
        db.query(CollectionItem)
        .filter(CollectionItem.collection_id == c.id)
        .order_by(CollectionItem.sort_order.asc(), CollectionItem.added_at.asc())
        .all()
    )
    return {
        "id": c.id,
        "owner_id": c.owner_id,
        "title": c.title,
        "description": c.description,
        "collection_kind": c.collection_kind,
        "visibility": c.visibility,
        "share_token": c.share_token,
        "is_exhibition": c.is_exhibition,
        "curator_name": c.curator_name,
        "exhibition_theme": c.exhibition_theme,
        "notes": c.notes,
        "items": [
            {
                "id": it.id,
                "module": it.module,
                "item_id": it.item_id,
                "title": it.title,
                "curator_note": it.curator_note,
                "sort_order": it.sort_order,
            }
            for it in items
        ],
        "created_at": c.created_at,
    }


@router.get("/collections")
def list_collections(
    exhibitions_only: bool = False,
    public_only: bool = False,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Collection)
    if public_only or not current_user:
        q = q.filter(Collection.visibility == "public")
    else:
        q = q.filter((Collection.visibility == "public") | (Collection.owner_id == current_user.id))
    if exhibitions_only:
        q = q.filter(Collection.is_exhibition.is_(True))
    rows = q.order_by(Collection.created_at.desc()).all()
    return {"items": [_serialize_collection(c, db) for c in rows]}


@router.post("/collections", status_code=status.HTTP_201_CREATED)
def create_collection(
    payload: CollectionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    token = secrets.token_urlsafe(12) if payload.visibility == "shared_link" else None
    col = Collection(
        owner_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description,
        collection_kind=payload.collection_kind,
        visibility=payload.visibility if payload.visibility in ("private", "shared_link", "public") else "private",
        share_token=token,
        is_exhibition=payload.is_exhibition,
        curator_name=payload.curator_name or (current_user.profile.display_name if current_user.profile else ""),
        exhibition_theme=payload.exhibition_theme,
        notes=payload.notes,
    )
    db.add(col)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="collection.created",
        entity_type="collection",
        entity_id=col.id,
        summary=f"Created {'digital exhibition' if col.is_exhibition else 'collection'} '{col.title}'",
    )
    db.commit()
    db.refresh(col)
    return _serialize_collection(col, db)


@router.post("/collections/{collection_id}/items", status_code=status.HTTP_201_CREATED)
def add_collection_item(
    collection_id: str,
    payload: CollectionItemAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collection not found.")
    if col.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only collection owners can edit items.")
    item = CollectionItem(
        collection_id=col.id,
        module=payload.module,
        item_id=payload.item_id,
        title=payload.title,
        curator_note=payload.curator_note,
        sort_order=payload.sort_order,
    )
    db.add(item)
    db.commit()
    return _serialize_collection(col, db)


@router.get("/collections/{collection_id}")
def get_collection(
    collection_id: str,
    share_token: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collection not found.")
    if col.visibility == "private":
        if not current_user or col.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Collection is private.")
    elif col.visibility == "shared_link":
        is_owner = current_user and col.owner_id == current_user.id
        if not is_owner and share_token != col.share_token:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Valid share token required.")
    return _serialize_collection(col, db)


@router.get("/bookmarks")
def list_bookmarks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Bookmark).filter(Bookmark.user_id == current_user.id).order_by(Bookmark.created_at.desc()).all()
    return {
        "items": [
            {
                "id": b.id,
                "module": b.module,
                "item_id": b.item_id,
                "title": b.title,
                "note": b.note,
                "created_at": b.created_at,
            }
            for b in rows
        ]
    }


@router.post("/bookmarks", status_code=status.HTTP_201_CREATED)
def add_bookmark(
    payload: BookmarkCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id, Bookmark.module == payload.module, Bookmark.item_id == payload.item_id)
        .first()
    )
    if existing:
        return {"id": existing.id, "title": existing.title}
    b = Bookmark(
        user_id=current_user.id,
        module=payload.module,
        item_id=payload.item_id,
        title=payload.title,
        note=payload.note,
    )
    db.add(b)
    db.commit()
    db.refresh(b)
    return {"id": b.id, "title": b.title}


@router.delete("/bookmarks/{bookmark_id}")
def delete_bookmark(bookmark_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(Bookmark).filter(Bookmark.id == bookmark_id, Bookmark.user_id == current_user.id).first()
    if not b:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found.")
    db.delete(b)
    db.commit()
    return {"deleted": True}


@router.get("/provenance/sources")
def list_sources(db: Session = Depends(get_db)):
    rows = db.query(Source).order_by(Source.created_at.desc()).all()
    return {
        "items": [
            {
                "id": s.id,
                "title": s.title,
                "author": s.author,
                "institution": s.institution,
                "publication_date": s.publication_date,
                "source_type": s.source_type,
                "url_or_identifier": s.url_or_identifier,
                "page_or_section": s.page_or_section,
                "verification_status": s.verification_status,
                "is_demonstration": s.is_demonstration,
            }
            for s in rows
        ]
    }


@router.post("/provenance/sources", status_code=status.HTTP_201_CREATED)
def create_source(
    payload: SourceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    src = Source(
        title=payload.title.strip(),
        author=payload.author,
        institution=payload.institution,
        publication_date=payload.publication_date,
        source_type=payload.source_type,
        url_or_identifier=payload.url_or_identifier,
        page_or_section=payload.page_or_section,
        access_date=payload.access_date,
        attribution=payload.attribution,
        created_by=current_user.id,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return {"id": src.id, "title": src.title, "verification_status": src.verification_status}


@router.get("/contributions")
def list_my_contributions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Contribution)
        .filter(Contribution.contributor_id == current_user.id)
        .order_by(Contribution.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": c.id,
                "module": c.module,
                "title": c.title,
                "summary": c.summary,
                "status": c.status,
                "verification_label": c.verification_label,
                "attribution_name": c.attribution_name,
                "source_id": c.source_id,
                "created_at": c.created_at,
            }
            for c in rows
        ]
    }


@router.post("/contributions", status_code=status.HTTP_201_CREATED)
def submit_contribution(
    payload: ContributionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consent = ConsentRecord(
        user_id=current_user.id,
        subject_type="contribution",
        subject_id="pending",
        allow_recording=True,
        allow_transcription=True,
        allow_ai_processing=payload.allow_ai_processing,
        allow_public_publication=payload.allow_public_publication,
        allow_research_citation=payload.allow_public_publication,
        allow_model_training=False,
        cultural_restriction_note=payload.cultural_restriction_note,
    )
    db.add(consent)
    db.flush()

    contrib = Contribution(
        contributor_id=current_user.id,
        module=payload.module,
        title=payload.title.strip(),
        summary=payload.summary,
        payload_json=json.dumps(payload.payload),
        status="Submitted",
        verification_label="Community Contribution",
        attribution_name=payload.attribution_name or (current_user.profile.display_name if current_user.profile else "Contributor"),
        source_id=payload.source_id,
        consent_id=consent.id,
    )
    db.add(contrib)
    db.flush()
    consent.subject_id = contrib.id
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="contribution.submitted",
        entity_type="contribution",
        entity_id=contrib.id,
        summary=f"Submitted {contrib.module} contribution '{contrib.title}'",
        source_id=payload.source_id,
        consent_changed=True,
    )
    db.commit()
    db.refresh(contrib)
    return {"id": contrib.id, "status": contrib.status, "title": contrib.title}


@router.post("/corrections", status_code=status.HTTP_201_CREATED)
def submit_correction(
    payload: CorrectionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    corr = Correction(
        requester_id=current_user.id,
        module=payload.module,
        entity_id=payload.entity_id,
        field_name=payload.field_name,
        proposed_value=payload.proposed_value,
        reason=payload.reason,
        source_reference=payload.source_reference,
        status="Open",
    )
    db.add(corr)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="correction.submitted",
        entity_type=payload.module,
        entity_id=payload.entity_id,
        summary=f"Proposed correction for field '{payload.field_name}'",
    )
    db.commit()
    db.refresh(corr)
    return {"id": corr.id, "status": corr.status}


@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    return {
        "items": [
            {
                "id": n.id,
                "category": n.category,
                "title": n.title,
                "message": n.message,
                "link_path": n.link_path,
                "is_read": n.is_read,
                "created_at": n.created_at,
            }
            for n in rows
        ]
    }


@router.put("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}
