import json
import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import get_optional_current_user
from app.integrations.media_commons import normalize_image_list
from app.integrations.discovery_catalog import (
    DIAL_CATEGORY_MAP,
    TRAVEL_MODE_TRANSLATIONS,
    WHEEL_CATEGORIES,
    build_category_items,
    category_label,
    localize_food,
    localize_highlight,
    resolve_discovery,
)
from app.models.atlas import CulturalPlace
from app.models.auth import User
from app.models.voyage import DestinationHighlight, ExplorerProgress, RegionalFood


router = APIRouter(prefix="/voyage", tags=["Living Heritage Voyage & Gamification"])


BADGE_CATALOG_LOCALIZED = {
    "en": [
        {"code": "first_stamp", "title": "First Heritage Seal", "description": "Stamped your first cultural destination in the Explorer Passport."},
        {"code": "three_stamps", "title": "Southern Corridor Chronicler", "description": "Collected 3 or more destination stamps across heritage hubs."},
        {"code": "lore_scholar", "title": "Guild Lore Scholar", "description": "Solved an interactive heritage trivia card with verified provenance."},
        {"code": "dial_caller", "title": "Curiosity Operator", "description": "Consulted the antique rotary telephone & discovery wheel."},
    ],
    "ta": [
        {"code": "first_stamp", "title": "முதல் மரபு முத்திரை", "description": "உங்கள் ஆய்வாளர் கடவுச்சீட்டில் முதல் மரபுத் தலத்தை முத்திரையிட்டீர்கள்."},
        {"code": "three_stamps", "title": "தென்வழிப் பயண வரலாற்றாளர்", "description": "3 அல்லது அதற்கு மேற்பட்ட மரபுத் தல முத்திரைகளைச் சேகரித்தீர்கள்."},
        {"code": "lore_scholar", "title": "மரபு அறிவு ஆய்வாளர்", "description": "சரிபார்க்கப்பட்ட பண்பாட்டுப் புதிருக்குச் சரியான விடை அளித்தீர்கள்."},
        {"code": "dial_caller", "title": "ஆர்வத் தொலைபேசி ஆய்வாளர்", "description": "பழமையான சுழல் டயல் & சக்கரத்தை இயக்கிப் புதிய செய்தியைப் பெற்றீர்கள்."},
    ],
    "hi": [
        {"code": "first_stamp", "title": "प्रथम धरोहर मुहर", "description": "अपने अन्वेषक पासपोर्ट में पहला विरासत गंतव्य अंकित किया।"},
        {"code": "three_stamps", "title": "दक्षिण गलियारा इतिहासकार", "description": "3 या अधिक विरासत स्थलों की मुहरें एकत्र कीं।"},
        {"code": "lore_scholar", "title": "लोक-ज्ञान विद्वान", "description": "सत्यापित संदर्भ के साथ सांस्कृतिक प्रश्नोत्तरी हल की।"},
        {"code": "dial_caller", "title": "जिज्ञासा ऑपरेटर", "description": "पुरातन रोटरी टेलीफ़ोन और खोज चक्र से रहस्य खोजा।"},
    ],
}


def _get_or_create_progress(db: Session, user: User) -> ExplorerProgress:
    prog = db.query(ExplorerProgress).filter(ExplorerProgress.user_id == user.id).first()
    if not prog:
        prog = ExplorerProgress(user_id=user.id)
        db.add(prog)
        db.flush()
    return prog


def _serialize_progress(prog: Optional[ExplorerProgress]) -> Dict[str, Any]:
    if not prog:
        return {
            "authenticated": False,
            "preferred_travel_mode": "train",
            "discovered_places": [],
            "collected_stamps": [],
            "earned_badges": [],
            "completed_quizzes": [],
            "dial_spins_count": 0,
        }
    return {
        "authenticated": True,
        "preferred_travel_mode": prog.preferred_travel_mode,
        "discovered_places": json.loads(prog.discovered_places_json or "[]"),
        "collected_stamps": json.loads(prog.collected_stamps_json or "[]"),
        "earned_badges": json.loads(prog.earned_badges_json or "[]"),
        "completed_quizzes": json.loads(prog.completed_quizzes_json or "[]"),
        "dial_spins_count": prog.dial_spins_count,
    }


def _award_badge(earned: List[Dict[str, Any]], code: str) -> List[Dict[str, Any]]:
    if any(b.get("code") == code for b in earned):
        return earned
    meta = next((b for b in BADGE_CATALOG_LOCALIZED["en"] if b["code"] == code), None)
    if meta:
        earned.append({**meta, "earned_at": datetime.now(timezone.utc).isoformat()})
    return earned


@router.get("/overview")
def get_voyage_overview(
    lang: str = Query(default="en"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lang = lang if lang in ("en", "ta", "hi") else "en"
    places = db.query(CulturalPlace).all()
    highlights = {h.place_id: h for h in db.query(DestinationHighlight).all()}
    foods = db.query(RegionalFood).limit(12).all()

    destinations = []
    for p in places:
        gallery = normalize_image_list(json.loads(p.gallery_json or "[]"))
        hl = highlights.get(p.id)
        if not hl:
            continue
        hl_loc = localize_highlight(hl, lang)
        destinations.append(
            {
                "place_id": p.id,
                "slug": p.slug,
                "name": p.local_name if (lang == "ta" and p.local_name and p.state == "Tamil Nadu") else p.name,
                "english_name": p.name,
                "local_name": p.local_name,
                "district": p.district,
                "state": p.state,
                "latitude": p.latitude,
                "longitude": p.longitude,
                "place_category": p.place_category,
                "hero_image": gallery[0] if gallery else None,
                **hl_loc,
                "source_url": hl.source_url or p.source_url,
            }
        )

    food_cards = [localize_food(f, lang) for f in foods]

    day_idx = datetime.now(timezone.utc).timetuple().tm_yday
    todays_treasure = None
    if destinations:
        chosen = destinations[day_idx % len(destinations)]
        todays_treasure = {
            "place_id": chosen["place_id"],
            "place_name": chosen["name"],
            "state": chosen["state"],
            "hidden_gem_name": chosen["hidden_gem_name"],
            "hidden_gem_note": chosen["hidden_gem_note"],
            "curiosity_fact": chosen["curiosity_fact"],
            "image": chosen["hero_image"],
            "source_url": chosen["source_url"],
            "atlas_href": f"/atlas?place={chosen['slug']}",
        }

    prog = None
    if current_user:
        prog = db.query(ExplorerProgress).filter(ExplorerProgress.user_id == current_user.id).first()

    travel_modes_out = []
    for mode_key, lang_map in TRAVEL_MODE_TRANSLATIONS.items():
        mdata = lang_map.get(lang, lang_map["en"])
        travel_modes_out.append({"key": mode_key, "label": mdata["label"], "persona": mdata["persona"], "quotes": mdata["quotes"]})

    return {
        "lang": lang,
        "destinations": destinations,
        "regional_foods": food_cards,
        "todays_treasure": todays_treasure,
        "travel_modes": travel_modes_out,
        "wheel_categories": [
            {"category_id": cid, "label": category_label(cid, lang)}
            for cid in WHEEL_CATEGORIES
        ],
        "dial_mappings": [
            {"dial": num, "category_id": cid, "label": category_label(cid, lang)}
            for num, cid in sorted(DIAL_CATEGORY_MAP.items())
        ],
        "badge_catalog": BADGE_CATALOG_LOCALIZED.get(lang, BADGE_CATALOG_LOCALIZED["en"]),
        "progress": _serialize_progress(prog),
    }


@router.get("/discoveries")
def list_discoveries_by_category(
    category_id: str = Query(default="DESTINATION"),
    lang: str = Query(default="en"),
    limit: int = Query(default=12, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    lang = lang if lang in ("en", "ta", "hi") else "en"
    cat = category_id.strip().upper()
    items = build_category_items(db, cat, lang=lang)
    validated = [it for it in items if it.get("category_id") == cat]
    total = len(validated)
    sliced = validated[offset : offset + limit]
    return {
        "category_id": cat,
        "category_label": category_label(cat, lang),
        "items": sliced,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(sliced)) < total,
        "next_offset": (offset + len(sliced)) if (offset + len(sliced)) < total else None,
    }


class SpinRequest(BaseModel):
    category: Optional[str] = None
    category_id: Optional[str] = None
    dial_digit: Optional[int] = None
    lang: str = "en"
    exclude_ids: List[str] = []


@router.post("/spin")
def spin_discovery_dial(
    payload: SpinRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Strict category-validated Discovery Wheel & Rotary Heritage Dial resolver."""
    lang = payload.lang if payload.lang in ("en", "ta", "hi") else "en"
    target_cat = payload.category_id or payload.category
    resolved = resolve_discovery(
        db,
        category=target_cat,
        dial_number=payload.dial_digit,
        lang=lang,
        exclude_ids=payload.exclude_ids,
    )
    if not resolved:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No verified discoveries available for the requested category.",
        )

    progress_out = None
    if current_user:
        prog = _get_or_create_progress(db, current_user)
        prog.dial_spins_count = (prog.dial_spins_count or 0) + 1
        earned = _award_badge(json.loads(prog.earned_badges_json or "[]"), "dial_caller")
        prog.earned_badges_json = json.dumps(earned)
        db.commit()
        db.refresh(prog)
        progress_out = _serialize_progress(prog)

    return {
        "discovery": resolved["item"],
        "requested_category": resolved["requested_category"],
        "resolved_category": resolved["resolved_category"],
        "progress": progress_out,
    }


class StampRequest(BaseModel):
    place_id: str


@router.post("/stamp")
def collect_heritage_stamp(
    payload: StampRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    place = db.query(CulturalPlace).filter((CulturalPlace.id == payload.place_id) | (CulturalPlace.slug == payload.place_id)).first()
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Place not found.")
    hl = db.query(DestinationHighlight).filter(DestinationHighlight.place_id == place.id).first()
    stamp_entry = {
        "stamp_code": hl.stamp_code if hl else f"STAMP-{place.slug.upper()[:8]}",
        "place_id": place.id,
        "place_name": place.name,
        "stamp_title": hl.stamp_title if hl else f"{place.name} Explorer Seal",
        "emblem_type": hl.emblem_type if hl else "compass",
        "collected_at": datetime.now(timezone.utc).isoformat(),
    }

    progress_out = None
    if current_user:
        prog = _get_or_create_progress(db, current_user)
        discovered = json.loads(prog.discovered_places_json or "[]")
        if place.id not in discovered:
            discovered.append(place.id)
        stamps = json.loads(prog.collected_stamps_json or "[]")
        if not any(s.get("place_id") == place.id for s in stamps):
            stamps.append(stamp_entry)
        earned = json.loads(prog.earned_badges_json or "[]")
        if len(stamps) >= 1:
            earned = _award_badge(earned, "first_stamp")
        if len(stamps) >= 3:
            earned = _award_badge(earned, "three_stamps")
        prog.discovered_places_json = json.dumps(discovered)
        prog.collected_stamps_json = json.dumps(stamps)
        prog.earned_badges_json = json.dumps(earned)
        db.commit()
        db.refresh(prog)
        progress_out = _serialize_progress(prog)

    return {"stamp": stamp_entry, "progress": progress_out}


class QuizRequest(BaseModel):
    place_id: str
    selected_index: int
    lang: str = "en"


@router.post("/quiz")
def check_destination_quiz(
    payload: QuizRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lang = payload.lang if payload.lang in ("en", "ta", "hi") else "en"
    hl = db.query(DestinationHighlight).filter(DestinationHighlight.place_id == payload.place_id).first()
    if not hl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not available for this place.")

    correct = payload.selected_index == hl.quiz_correct_index
    hl_loc = localize_highlight(hl, lang)
    progress_out = None
    if current_user:
        prog = _get_or_create_progress(db, current_user)
        quizzes = json.loads(prog.completed_quizzes_json or "[]")
        quizzes = [q for q in quizzes if q.get("place_id") != payload.place_id]
        quizzes.append(
            {
                "highlight_id": hl.id,
                "place_id": payload.place_id,
                "correct": correct,
                "answered_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        prog.completed_quizzes_json = json.dumps(quizzes)
        if correct:
            earned = _award_badge(json.loads(prog.earned_badges_json or "[]"), "lore_scholar")
            prog.earned_badges_json = json.dumps(earned)
        db.commit()
        db.refresh(prog)
        progress_out = _serialize_progress(prog)

    return {
        "correct": correct,
        "correct_index": hl.quiz_correct_index,
        "explanation": hl_loc["quiz_explanation"],
        "source_url": hl.source_url,
        "progress": progress_out,
    }


class TravelModeRequest(BaseModel):
    mode: str
    lang: str = "en"


@router.post("/travel-mode")
def set_explorer_travel_mode(
    payload: TravelModeRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lang = payload.lang if payload.lang in ("en", "ta", "hi") else "en"
    mode_key = payload.mode.lower().strip()
    if mode_key not in TRAVEL_MODE_TRANSLATIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported travel mode.")

    progress_out = None
    if current_user:
        prog = _get_or_create_progress(db, current_user)
        prog.preferred_travel_mode = mode_key
        db.commit()
        db.refresh(prog)
        progress_out = _serialize_progress(prog)

    mdata = TRAVEL_MODE_TRANSLATIONS[mode_key].get(lang, TRAVEL_MODE_TRANSLATIONS[mode_key]["en"])
    return {
        "mode": mode_key,
        "label": mdata["label"],
        "persona": mdata["persona"],
        "quote": random.choice(mdata["quotes"]),
        "progress": progress_out,
    }
