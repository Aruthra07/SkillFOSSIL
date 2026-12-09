import html
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import get_current_user
from app.integrations.rss_service import rss_service
from app.models.auth import User
from app.models.editorial import (
    RSSArticle,
    RSSSource,
    ReadingProgress,
    SavedStory,
    UserLanguagePreference,
    UserThemePreference,
)


router = APIRouter(tags=["Heritage Dispatch, Reading Room & Preferences"])


class SaveStoryRequest(BaseModel):
    story_type: str
    story_id: str
    title: str
    source_url: str = ""


class ReadingProgressRequest(BaseModel):
    story_type: str
    story_id: str
    title: str = ""
    current_page: int = 1
    total_pages: int = 1
    font_size: int = 17
    line_spacing: str = "1.75"


class PreferencesUpdateRequest(BaseModel):
    language_code: Optional[str] = None
    show_original_scripts: Optional[bool] = None
    theme_mode: Optional[str] = None  # daylight, candlelight, night


@router.get("/dispatch/sources")
def list_rss_sources(db: Session = Depends(get_db)):
    rows = db.query(RSSSource).order_by(RSSSource.name.asc()).all()
    return {
        "items": [
            {
                "id": s.id,
                "name": s.name,
                "category": s.category,
                "feed_url": s.feed_url,
                "site_url": s.site_url,
                "license_note": s.license_note,
                "reliability_status": (
                    "Active"
                    if ("UniqueViolation" in (s.last_error or "") or "[SQL:" in (s.last_error or ""))
                    else s.reliability_status
                ),
                "last_fetched_at": s.last_fetched_at,
                "last_failed_at": s.last_failed_at,
                "last_error": (
                    ""
                    if ("UniqueViolation" in (s.last_error or "") or "[SQL:" in (s.last_error or ""))
                    else s.last_error
                ),
            }
            for s in rows
        ]
    }


@router.get("/dispatch/articles")
def list_dispatch_articles(
    category: Optional[str] = None,
    source_id: Optional[str] = None,
    region: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(default=12, ge=1, le=120),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    # On initial visit with zero cached articles, perform one genuine feed sync
    if db.query(RSSArticle).count() == 0:
        rss_service.sync_all_sources(db)

    query = db.query(RSSArticle)
    if category:
        query = query.filter(RSSArticle.category == category)
    if source_id:
        query = query.filter(RSSArticle.rss_source_id == source_id)
    if region:
        query = query.filter(RSSArticle.region_tag.ilike(f"%{region}%"))
    if q:
        query = query.filter(RSSArticle.title.ilike(f"%{q}%") | RSSArticle.excerpt.ilike(f"%{q}%"))
    total = query.count()
    rows = query.order_by(RSSArticle.published_at.desc().nullslast(), RSSArticle.retrieved_at.desc()).offset(offset).limit(limit).all()

    sources = db.query(RSSSource).all()
    src_by_id = {s.id: s for s in sources}
    successful_times = [s.last_fetched_at for s in sources if s.last_fetched_at]
    last_successful_sync = max(successful_times) if successful_times else None
    failed_sources = [
        {"name": s.name, "last_error": s.last_error}
        for s in sources
        if (s.reliability_status != "Active" or s.last_error)
        and "UniqueViolation" not in (s.last_error or "")
        and "[SQL:" not in (s.last_error or "")
    ]
    stale_warning = False
    if last_successful_sync:
        sync_dt = last_successful_sync if last_successful_sync.tzinfo else last_successful_sync.replace(tzinfo=timezone.utc)
        stale_warning = (datetime.now(timezone.utc) - sync_dt) > timedelta(hours=24)

    items = []
    for a in rows:
        src = src_by_id.get(a.rss_source_id)
        clean_title = re.sub(r"\s+", " ", html.unescape(a.title or "").replace("\xa0", " ")).strip()
        clean_excerpt = re.sub(r"\s+", " ", html.unescape(a.excerpt or "").replace("\xa0", " ")).strip()
        items.append(
            {
                "id": a.id,
                "rss_source_id": a.rss_source_id,
                "title": clean_title,
                "excerpt": clean_excerpt,
                "author": a.author,
                "image_url": a.image_url,
                "category": a.category,
                "region_tag": a.region_tag,
                "canonical_url": a.canonical_url,
                "published_at": a.published_at,
                "retrieved_at": a.retrieved_at,
                "publisher_name": src.name if src else "Heritage Publisher",
                "publisher_site": src.site_url if src else "",
            }
        )
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(items)) < total,
        "next_offset": (offset + len(items)) if (offset + len(items)) < total else None,
        "last_successful_sync": last_successful_sync,
        "stale_warning": stale_warning,
        "failed_sources": failed_sources,
    }


@router.post("/dispatch/sync")
def trigger_rss_sync(db: Session = Depends(get_db)):
    return rss_service.sync_all_sources(db)


@router.get("/dispatch/saved-stories")
def list_saved_stories(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedStory).filter(SavedStory.user_id == current_user.id).order_by(SavedStory.created_at.desc()).all()
    return {
        "items": [
            {
                "id": s.id,
                "story_type": s.story_type,
                "story_id": s.story_id,
                "title": s.title,
                "source_url": s.source_url,
                "created_at": s.created_at,
            }
            for s in rows
        ]
    }


@router.post("/dispatch/saved-stories", status_code=status.HTTP_201_CREATED)
def save_story(payload: SaveStoryRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = (
        db.query(SavedStory)
        .filter(SavedStory.user_id == current_user.id, SavedStory.story_type == payload.story_type, SavedStory.story_id == payload.story_id)
        .first()
    )
    if existing:
        return {"id": existing.id}
    st = SavedStory(
        user_id=current_user.id,
        story_type=payload.story_type,
        story_id=payload.story_id,
        title=payload.title,
        source_url=payload.source_url,
    )
    db.add(st)
    db.commit()
    db.refresh(st)
    return {"id": st.id}


@router.delete("/dispatch/saved-stories/{saved_id}")
def delete_saved_story(saved_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    st = db.query(SavedStory).filter(SavedStory.id == saved_id, SavedStory.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved story not found.")
    db.delete(st)
    db.commit()
    return {"deleted": True}


@router.get("/reading/progress")
def get_reading_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(ReadingProgress).filter(ReadingProgress.user_id == current_user.id).order_by(ReadingProgress.updated_at.desc()).all()
    return {
        "items": [
            {
                "id": r.id,
                "story_type": r.story_type,
                "story_id": r.story_id,
                "title": r.title,
                "current_page": r.current_page,
                "total_pages": r.total_pages,
                "font_size": r.font_size,
                "line_spacing": r.line_spacing,
                "updated_at": r.updated_at,
            }
            for r in rows
        ]
    }


@router.post("/reading/progress")
def upsert_reading_progress(
    payload: ReadingProgressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(ReadingProgress)
        .filter(
            ReadingProgress.user_id == current_user.id,
            ReadingProgress.story_type == payload.story_type,
            ReadingProgress.story_id == payload.story_id,
        )
        .first()
    )
    if not row:
        row = ReadingProgress(
            user_id=current_user.id,
            story_type=payload.story_type,
            story_id=payload.story_id,
        )
        db.add(row)
    row.title = payload.title or row.title
    row.current_page = max(1, payload.current_page)
    row.total_pages = max(1, payload.total_pages)
    row.font_size = payload.font_size
    row.line_spacing = payload.line_spacing
    db.commit()
    return {"id": row.id, "current_page": row.current_page, "total_pages": row.total_pages}


@router.get("/preferences")
def get_preferences(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lang_row = db.query(UserLanguagePreference).filter(UserLanguagePreference.user_id == current_user.id).first()
    theme_row = db.query(UserThemePreference).filter(UserThemePreference.user_id == current_user.id).first()
    return {
        "language_code": lang_row.language_code if lang_row else (current_user.profile.preferred_language if current_user.profile else "en"),
        "show_original_scripts": lang_row.show_original_scripts if lang_row else True,
        "theme_mode": theme_row.theme_mode if theme_row else "daylight",
    }


@router.put("/preferences")
def update_preferences(
    payload: PreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.language_code is not None:
        lang_row = db.query(UserLanguagePreference).filter(UserLanguagePreference.user_id == current_user.id).first()
        if not lang_row:
            lang_row = UserLanguagePreference(user_id=current_user.id)
            db.add(lang_row)
        lang_row.language_code = payload.language_code
        if payload.show_original_scripts is not None:
            lang_row.show_original_scripts = payload.show_original_scripts
        if current_user.profile:
            current_user.profile.preferred_language = payload.language_code

    if payload.theme_mode in ("daylight", "candlelight", "night"):
        theme_row = db.query(UserThemePreference).filter(UserThemePreference.user_id == current_user.id).first()
        if not theme_row:
            theme_row = UserThemePreference(user_id=current_user.id)
            db.add(theme_row)
        theme_row.theme_mode = payload.theme_mode

    db.commit()
    return get_preferences(current_user, db)
