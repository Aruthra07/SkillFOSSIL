import json
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import get_optional_current_user
from app.integrations.ai_service import ai_service
from app.integrations.vector_store import vector_store
from app.models.atlas import CulturalPlace
from app.models.auth import User
from app.models.culture import CulturalRecord
from app.models.editorial import RSSArticle
from app.models.gi import GIProduct
from app.models.heritage_ar import HeritageSite
from app.models.knowledge import Bookmark, Collection
from app.models.memory_bridge import Interview, KnowledgeKeeper
from app.models.skill_fossil import Skill
from app.models.voyage import RegionalFood


router = APIRouter(prefix="/discovery", tags=["Discovery & Shared Intelligence"])

SUPPORTED_LANGUAGES = [
    {"code": "en", "name": "English", "native_name": "English"},
    {"code": "ta", "name": "Tamil", "native_name": "தமிழ்"},
    {"code": "hi", "name": "Hindi", "native_name": "हिन्दी"},
    {"code": "te", "name": "Telugu", "native_name": "తెలుగు"},
    {"code": "ml", "name": "Malayalam", "native_name": "മലയാളം"},
    {"code": "kn", "name": "Kannada", "native_name": "ಕನ್ನಡ"},
]


@router.get("/languages")
def list_languages():
    return {
        "languages": SUPPORTED_LANGUAGES,
        "translation_notice": "Original scripts and regional names are preserved. Automated translations are always explicitly labeled as machine-assisted.",
    }


@router.get("/hall")
def discovery_hall(
    category: Optional[str] = None,
    region: Optional[str] = None,
    language: Optional[str] = None,
    verification_status: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    cult_q = db.query(CulturalRecord).filter(CulturalRecord.visibility == "public", CulturalRecord.review_status == "Published")
    if category:
        cult_q = cult_q.filter(CulturalRecord.category == category)
    if region:
        cult_q = cult_q.filter(CulturalRecord.region.ilike(f"%{region}%"))
    if language:
        cult_q = cult_q.filter(CulturalRecord.language.ilike(f"%{language}%"))
    if verification_status:
        cult_q = cult_q.filter(CulturalRecord.verification_status == verification_status)
    cultural_records = cult_q.order_by(CulturalRecord.created_at.desc()).limit(6).all()

    skills = db.query(Skill).filter(Skill.visibility == "public").limit(4).all()
    sites = db.query(HeritageSite).filter(HeritageSite.visibility == "public").limit(4).all()
    keepers = db.query(KnowledgeKeeper).filter(KnowledgeKeeper.visibility == "public").limit(4).all()

    interests: List[str] = []
    if current_user and current_user.profile:
        interests = json.loads(current_user.profile.interests_json or "[]")

    recommendations = []
    for rec in cultural_records[:3]:
        reason = "Featured verified cultural tradition in the public archive."
        if interests:
            for intr in interests:
                if intr.lower() in rec.category.lower() or intr.lower() in rec.description.lower() or intr.lower() in rec.region.lower():
                    reason = f"Recommended because your orientation interests include '{intr}'."
                    break
        recommendations.append(
            {
                "module": "culture",
                "id": rec.id,
                "title": rec.name,
                "subtitle": f"{rec.category} · {rec.region}",
                "verification_status": rec.verification_status,
                "is_demonstration": rec.is_demonstration,
                "reason": reason,
                "href": f"/culture/{rec.id}",
            }
        )

    for sk in skills[:2]:
        reason = "Traditional craftsmanship record with documented materials and tools."
        if interests and any(intr.lower() in sk.category.lower() or intr.lower() in sk.description.lower() for intr in interests):
            reason = "Matches your selected traditional craft interests."
        recommendations.append(
            {
                "module": "skill",
                "id": sk.id,
                "title": sk.name,
                "subtitle": f"{sk.category} · {sk.region}",
                "verification_status": sk.verification_status,
                "is_demonstration": sk.is_demonstration,
                "reason": reason,
                "href": f"/skills/{sk.id}",
            }
        )

    my_collections = []
    saved_bookmarks = []
    if current_user:
        my_collections = [
            {"id": c.id, "title": c.title, "visibility": c.visibility, "is_exhibition": c.is_exhibition}
            for c in db.query(Collection).filter(Collection.owner_id == current_user.id).limit(5).all()
        ]
        saved_bookmarks = [
            {"id": b.id, "module": b.module, "item_id": b.item_id, "title": b.title}
            for b in db.query(Bookmark).filter(Bookmark.user_id == current_user.id).limit(6).all()
        ]

    return {
        "featured_discovery": (
            {
                "id": cultural_records[0].id,
                "name": cultural_records[0].name,
                "region": cultural_records[0].region,
                "category": cultural_records[0].category,
                "description": cultural_records[0].description,
                "period_label": cultural_records[0].period_label,
                "verification_status": cultural_records[0].verification_status,
                "is_demonstration": cultural_records[0].is_demonstration,
            }
            if cultural_records
            else None
        ),
        "recommendations": recommendations,
        "recent_cultural_records": [
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "region": r.region,
                "period_label": r.period_label,
                "verification_status": r.verification_status,
                "is_demonstration": r.is_demonstration,
            }
            for r in cultural_records
        ],
        "skills_showcase": [
            {"id": s.id, "name": s.name, "category": s.category, "region": s.region, "is_demonstration": s.is_demonstration}
            for s in skills
        ],
        "heritage_locations": [
            {
                "id": h.id,
                "name": h.name,
                "site_type": h.site_type,
                "region": h.region,
                "latitude": h.latitude,
                "longitude": h.longitude,
                "historical_period": h.historical_period,
                "is_demonstration": h.is_demonstration,
            }
            for h in sites
        ],
        "knowledge_keepers": [
            {
                "id": k.id,
                "display_name": k.display_name,
                "legacy_group": k.legacy_group,
                "knowledge_areas": json.loads(k.knowledge_areas_json or "[]"),
                "is_demonstration": k.is_demonstration,
            }
            for k in keepers
        ],
        "my_collections": my_collections,
        "saved_discoveries": saved_bookmarks,
    }


@router.get("/search")
def universal_search(
    q: str = Query(..., min_length=1),
    module: Optional[str] = None,
    include_private_memories: bool = True,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    q_clean = (q or "").strip()
    q_low = q_clean.lower()
    all_modules = ["culture", "skill", "heritage", "memory_bridge", "echo", "gi", "atlas", "food", "journal"]
    modules = [module] if module else all_modules
    if not current_user or not include_private_memories:
        modules = [m for m in modules if m != "echo"]

    vector_modules = [m for m in modules if m in ("culture", "skill", "heritage", "memory_bridge", "echo")]
    hits = (
        vector_store.search(
            db,
            query=q_clean,
            current_user_id=current_user.id if current_user else None,
            modules=vector_modules,
            include_private_owned=bool(current_user and include_private_memories),
            limit=24,
        )
        if vector_modules
        else []
    )

    href_map = {
        "culture": "/culture/{id}",
        "skill": "/skills/{id}",
        "heritage": "/heritage/{id}",
        "memory_bridge": "/memory-bridge",
        "echo": "/echo",
    }

    formatted = []
    seen_keys = set()
    for h in hits:
        key = (h["module"], h["ref_id"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        meta = h.get("metadata", {})
        formatted.append(
            {
                "module": h["module"],
                "ref_id": h["ref_id"],
                "title": meta.get("title") or meta.get("interview_title") or "Archival Entry",
                "excerpt": h["text"][:260],
                "score": h["score"],
                "visibility": h["visibility"],
                "timestamp_sec": h["timestamp_sec"],
                "href": href_map.get(h["module"], "/discover").format(id=h["ref_id"]),
                "metadata": meta,
            }
        )

    def _add_sql_hit(mod: str, ref_id: str, title: str, excerpt: str, href: str, score: float, meta: dict):
        key = (mod, ref_id)
        if key in seen_keys:
            return
        seen_keys.add(key)
        formatted.append(
            {
                "module": mod,
                "ref_id": ref_id,
                "title": title,
                "excerpt": (excerpt or "")[:260],
                "score": round(score, 3),
                "visibility": "public",
                "timestamp_sec": None,
                "href": href,
                "metadata": meta,
            }
        )

    like = f"%{q_clean}%"

    if "gi" in modules:
        gi_rows = (
            db.query(GIProduct)
            .filter(
                GIProduct.name.ilike(like)
                | GIProduct.tamil_name.ilike(like)
                | GIProduct.alternate_names_json.ilike(like)
                | GIProduct.district.ilike(like)
                | GIProduct.category.ilike(like)
                | GIProduct.description.ilike(like)
            )
            .limit(12)
            .all()
        )
        for gp in gi_rows:
            exact = q_low in (gp.name or "").lower() or q_low in (gp.district or "").lower()
            _add_sql_hit(
                "gi",
                gp.id,
                gp.name,
                f"{gp.district}, {gp.state} · {gp.category} — {gp.description}",
                f"/gi?slug={gp.slug}",
                0.96 if exact else 0.78,
                {"district": gp.district, "state": gp.state, "category": gp.category, "tamil_name": gp.tamil_name},
            )

    if "atlas" in modules:
        pl_rows = (
            db.query(CulturalPlace)
            .filter(
                CulturalPlace.name.ilike(like)
                | CulturalPlace.local_name.ilike(like)
                | CulturalPlace.district.ilike(like)
                | CulturalPlace.cultural_significance.ilike(like)
            )
            .limit(8)
            .all()
        )
        for pl in pl_rows:
            _add_sql_hit(
                "atlas",
                pl.id,
                pl.name,
                f"{pl.district}, {pl.state} · {pl.place_category} — {pl.cultural_significance or pl.historical_background}",
                f"/atlas?q={pl.name}",
                0.93 if q_low in pl.name.lower() else 0.76,
                {"district": pl.district, "state": pl.state},
            )

    if "food" in modules:
        fd_rows = (
            db.query(RegionalFood)
            .filter(
                RegionalFood.name.ilike(like)
                | RegionalFood.local_name.ilike(like)
                | RegionalFood.district.ilike(like)
                | RegionalFood.cuisine_subregion.ilike(like)
                | RegionalFood.short_description.ilike(like)
            )
            .limit(8)
            .all()
        )
        for fd in fd_rows:
            _add_sql_hit(
                "food",
                fd.id,
                fd.name,
                f"{fd.cuisine_subregion} ({fd.district}) · {fd.dish_category} — {fd.short_description}",
                f"/atlas?q={fd.district or fd.name}",
                0.91 if q_low in fd.name.lower() else 0.74,
                {"district": fd.district, "subregion": fd.cuisine_subregion},
            )

    if "journal" in modules:
        art_rows = (
            db.query(RSSArticle)
            .filter(RSSArticle.title.ilike(like) | RSSArticle.excerpt.ilike(like) | RSSArticle.region_tag.ilike(like))
            .limit(6)
            .all()
        )
        for art in art_rows:
            _add_sql_hit(
                "journal",
                art.id,
                art.title,
                f"{art.category} — {art.excerpt}",
                f"/dispatch?q={q_clean}",
                0.85 if q_low in art.title.lower() else 0.70,
                {"category": art.category, "canonical_url": art.canonical_url},
            )

    if "culture" in modules:
        for rec in (
            db.query(CulturalRecord)
            .filter(
                CulturalRecord.visibility == "public",
                CulturalRecord.name.ilike(like) | CulturalRecord.region.ilike(like) | CulturalRecord.description.ilike(like),
            )
            .limit(6)
            .all()
        ):
            _add_sql_hit("culture", rec.id, rec.name, f"{rec.region} — {rec.description}", f"/culture/{rec.id}", 0.88, {"region": rec.region})

    if "skill" in modules:
        for sk in (
            db.query(Skill)
            .filter(
                Skill.visibility == "public",
                Skill.name.ilike(like) | Skill.region.ilike(like) | Skill.description.ilike(like),
            )
            .limit(6)
            .all()
        ):
            _add_sql_hit("skill", sk.id, sk.name, f"{sk.region} — {sk.description}", f"/skills/{sk.id}", 0.87, {"region": sk.region})

    if "heritage" in modules:
        for st in (
            db.query(HeritageSite)
            .filter(
                HeritageSite.visibility == "public",
                HeritageSite.name.ilike(like) | HeritageSite.region.ilike(like) | HeritageSite.documented_history.ilike(like),
            )
            .limit(6)
            .all()
        ):
            _add_sql_hit("heritage", st.id, st.name, f"{st.region} — {st.documented_history}", f"/heritage/{st.id}", 0.87, {"region": st.region})

    formatted.sort(key=lambda x: x["score"], reverse=True)
    formatted = formatted[:30]

    return {
        "query": q_clean,
        "ai_status": ai_service.service_status(),
        "total": len(formatted),
        "results": formatted,
    }


@router.get("/timeline")
def unified_timeline(db: Session = Depends(get_db)):
    events = []
    for r in db.query(CulturalRecord).filter(CulturalRecord.visibility == "public").all():
        events.append(
            {
                "module": "culture",
                "id": r.id,
                "title": r.name,
                "region": r.region,
                "period_label": r.period_label,
                "date_precision": r.date_precision,
                "sort_year": r.start_year,
                "verification_status": r.verification_status,
            }
        )
    for h in db.query(HeritageSite).filter(HeritageSite.visibility == "public").all():
        for ev in json.loads(h.timeline_events_json or "[]"):
            events.append(
                {
                    "module": "heritage",
                    "id": h.id,
                    "title": f"{h.name}: {ev.get('title', 'Historical Event')}",
                    "region": h.region,
                    "period_label": ev.get("period", h.historical_period),
                    "date_precision": ev.get("precision", h.date_precision),
                    "sort_year": ev.get("year"),
                    "verification_status": h.verification_status,
                }
            )
    for iv in db.query(Interview).filter(Interview.visibility == "public").all():
        events.append(
            {
                "module": "memory_bridge",
                "id": iv.id,
                "title": f"Oral History: {iv.title}",
                "region": "Oral History Recording",
                "period_label": iv.created_at.strftime("%Y") if iv.created_at else "Contemporary",
                "date_precision": "exact",
                "sort_year": iv.created_at.year if iv.created_at else 2026,
                "verification_status": "Oral History",
            }
        )
    events.sort(key=lambda e: (e["sort_year"] is None, e["sort_year"] or 9999))
    return {"events": events}
