import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.rbac import get_current_user
from app.integrations.discovery_catalog import localize_food, localize_highlight
from app.integrations.geo_service import geo_service, haversine_km
from app.integrations.media_commons import media_commons_service
from app.models.atlas import (
    AccommodationRecord,
    CulturalPlace,
    CulturalPractice,
    HistoricalRecord,
    NearbyPlace,
    PlaceAlias,
    SavedPlace,
)
from app.models.culture import CulturalRecord
from app.models.gi import GIProduct, GIRegistration
from app.models.heritage_ar import HeritageSite
from app.models.memory_bridge import KnowledgeKeeper
from app.models.skill_fossil import Practitioner, Skill
from app.models.voyage import DestinationHighlight, RegionalFood


router = APIRouter(prefix="/atlas", tags=["Cultural Atlas & Nearby Discovery"])


class SavePlaceRequest(BaseModel):
    place_id: str
    personal_note: str = ""


@router.get("/commons-images")
def search_commons_and_met_images(q: str = Query(..., min_length=2), kind: str = Query(default="heritage")):
    items = media_commons_service.search_subject_images(q, kind=kind, limit=8)
    return {
        "query": q,
        "kind": kind,
        "smithsonian_configured": bool(settings.SMITHSONIAN_API_KEY.strip()),
        "items": items,
    }


@router.get("/autocomplete")
def autocomplete_places(
    q: str = Query(..., min_length=2),
    limit: int = Query(default=8, ge=1, le=15),
    db: Session = Depends(get_db),
):
    return {"query": q, "items": geo_service.autocomplete_places(db, query=q, limit=limit)}


@router.get("/search")
def search_places(
    q: str = Query(..., min_length=2),
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
):
    return geo_service.search_places(db, query=q, limit=limit)


@router.get("/reverse")
def reverse_geocode(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    db: Session = Depends(get_db),
):
    return {"place": geo_service.reverse_geocode(db, lat=lat, lng=lng)}


@router.get("/places")
def list_places(
    state: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(CulturalPlace)
    if state:
        q = q.filter(CulturalPlace.state.ilike(f"%{state}%"))
    if category:
        q = q.filter(CulturalPlace.place_category.ilike(f"%{category}%"))
    rows = q.order_by(CulturalPlace.updated_at.desc()).limit(100).all()
    return {"items": [geo_service.serialize_place(p) for p in rows]}


@router.get("/places/{place_id}")
def get_place_dossier(
    place_id: str,
    radius_km: float = Query(default=10.0, ge=1.0, le=25.0),
    refresh_nearby: bool = False,
    lang: str = Query(default="en"),
    db: Session = Depends(get_db),
):
    place = db.query(CulturalPlace).filter((CulturalPlace.id == place_id) | (CulturalPlace.slug == place_id)).first()
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cultural place not found.")

    aliases = db.query(PlaceAlias).filter(PlaceAlias.place_id == place.id).all()
    hist_records = db.query(HistoricalRecord).filter(HistoricalRecord.place_id == place.id).all()
    practices = db.query(CulturalPractice).filter(CulturalPractice.place_id == place.id).all()

    # Cross-link existing 5 modules matching region/name
    match_tokens = [t for t in [place.name, place.district, place.state] if t]
    cultural_records = []
    skills = []
    practitioners = []
    keepers = []
    heritage_sites = []
    gi_items = []

    if match_tokens:
        primary_tok = match_tokens[0]
        state_tok = place.state or primary_tok
        cultural_records = (
            db.query(CulturalRecord)
            .filter(
                CulturalRecord.visibility == "public",
                CulturalRecord.region.ilike(f"%{primary_tok}%") | CulturalRecord.region.ilike(f"%{state_tok}%"),
            )
            .limit(8)
            .all()
        )
        skills = (
            db.query(Skill)
            .filter(
                Skill.visibility == "public",
                Skill.region.ilike(f"%{primary_tok}%") | Skill.region.ilike(f"%{state_tok}%"),
            )
            .limit(8)
            .all()
        )
        practitioners = (
            db.query(Practitioner)
            .filter(
                Practitioner.visibility == "public",
                Practitioner.region.ilike(f"%{primary_tok}%") | Practitioner.region.ilike(f"%{state_tok}%"),
            )
            .limit(8)
            .all()
        )
        keepers = (
            db.query(KnowledgeKeeper)
            .filter(
                KnowledgeKeeper.visibility == "public",
                KnowledgeKeeper.region.ilike(f"%{primary_tok}%") | KnowledgeKeeper.region.ilike(f"%{state_tok}%"),
            )
            .limit(6)
            .all()
        )
        heritage_sites = (
            db.query(HeritageSite)
            .filter(
                HeritageSite.visibility == "public",
                HeritageSite.region.ilike(f"%{primary_tok}%") | HeritageSite.region.ilike(f"%{state_tok}%"),
            )
            .limit(6)
            .all()
        )
        gi_rows = (
            db.query(GIProduct)
            .filter(
                GIProduct.district.ilike(f"%{primary_tok}%")
                | GIProduct.state.ilike(f"%{state_tok}%")
                | GIProduct.geographical_region.ilike(f"%{primary_tok}%")
            )
            .all()
        )
        for g in gi_rows:
            reg = db.query(GIRegistration).filter(GIRegistration.gi_product_id == g.id).first()
            gi_items.append(
                {
                    "id": g.id,
                    "slug": g.slug,
                    "name": g.name,
                    "category": g.category,
                    "state": g.state,
                    "district": g.district,
                    "geographical_region": g.geographical_region,
                    "application_number": reg.application_number if reg else "",
                    "registration_date": reg.registration_date if reg else "",
                    "regional_association_note": (
                        "Associated with this district/state in GI registry records; "
                        "specific production clusters should be verified locally."
                    ),
                }
            )

    existing_nearby = db.query(NearbyPlace).filter(NearbyPlace.anchor_place_id == place.id).count()
    if refresh_nearby or existing_nearby == 0:
        nearby_bundle = geo_service.discover_nearby(db, place, radius_km=radius_km)
    else:
        n_rows = (
            db.query(NearbyPlace)
            .filter(NearbyPlace.anchor_place_id == place.id, NearbyPlace.distance_km <= radius_km)
            .order_by(NearbyPlace.distance_km.asc())
            .all()
        )
        a_rows = (
            db.query(AccommodationRecord)
            .filter(AccommodationRecord.anchor_place_id == place.id, AccommodationRecord.distance_km <= radius_km)
            .order_by(AccommodationRecord.distance_km.asc())
            .all()
        )
        nearby_bundle = {
            "status": "cached",
            "radius_km": radius_km,
            "nearby": [
                {
                    "id": n.id,
                    "name": n.name,
                    "category": n.category,
                    "distance_km": n.distance_km,
                    "address": n.address,
                    "latitude": n.latitude,
                    "longitude": n.longitude,
                    "opening_hours": n.opening_hours or "Opening hours unverified",
                    "website": n.website,
                    "phone": n.phone,
                    "data_source": n.data_source,
                    "retrieved_at": n.retrieved_at,
                }
                for n in n_rows
            ],
            "accommodations": [
                {
                    "id": a.id,
                    "name": a.name,
                    "stay_type": a.stay_type,
                    "distance_km": a.distance_km,
                    "address": a.address,
                    "latitude": a.latitude,
                    "longitude": a.longitude,
                    "website": a.website,
                    "phone": a.phone,
                    "accessibility_info": a.accessibility_info,
                    "price_note": a.price_note,
                    "availability_status": a.availability_status,
                    "data_source": a.data_source,
                }
                for a in a_rows
            ],
        }

    return {
        "place": geo_service.serialize_place(place),
        "aliases": [{"name": a.alias_name, "language": a.language_code, "type": a.alias_type} for a in aliases],
        "historical_records": [
            {
                "id": h.id,
                "title": h.title,
                "period_label": h.period_label,
                "date_precision": h.date_precision,
                "summary": h.summary,
                "epistemic_status": h.epistemic_status,
                "source_url": h.source_url,
            }
            for h in hist_records
        ],
        "cultural_practices": [
            {
                "id": cp.id,
                "name": cp.name,
                "practice_type": cp.practice_type,
                "description": cp.description,
                "season_or_timing": cp.season_or_timing,
            }
            for cp in practices
        ],
        "linked_modules": {
            "cultural_records": [{"id": r.id, "name": r.name, "category": r.category, "region": r.region} for r in cultural_records],
            "skills": [{"id": s.id, "name": s.name, "category": s.category, "region": s.region} for s in skills],
            "practitioners": [
                {
                    "id": p.id,
                    "display_name": p.display_name,
                    "primary_skill": p.primary_skill,
                    "training_available": p.training_available,
                    "contact_channel": p.contact_channel,
                }
                for p in practitioners
            ],
            "knowledge_keepers": [{"id": k.id, "display_name": k.display_name, "legacy_group": k.legacy_group} for k in keepers],
            "heritage_sites": [
                {
                    "id": hs.id,
                    "name": hs.name,
                    "site_type": hs.site_type,
                    "historical_period": hs.historical_period,
                    "distance_km": haversine_km(place.latitude, place.longitude, hs.latitude, hs.longitude),
                }
                for hs in heritage_sites
            ],
            "gi_products": gi_items,
        },
        "highlight": _serialize_highlight(db.query(DestinationHighlight).filter(DestinationHighlight.place_id == place.id).first(), lang),
        "regional_foods": [
            localize_food(f, lang)
            for f in db.query(RegionalFood)
            .filter(
                (RegionalFood.place_id == place.id)
                | RegionalFood.district.ilike(f"%{place.name}%")
                | RegionalFood.state.ilike(f"%{place.state}%")
            )
            .limit(8)
            .all()
        ],
        "nearby_discovery": nearby_bundle,
    }


def _serialize_highlight(hl: Optional[DestinationHighlight], lang: str = "en") -> Optional[dict]:
    if not hl:
        return None
    return localize_highlight(hl, lang)


@router.get("/places/{place_id}/nearby")
def nearby_for_place(
    place_id: str,
    radius_km: float = Query(default=10.0, ge=1.0, le=25.0),
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    place = db.query(CulturalPlace).filter((CulturalPlace.id == place_id) | (CulturalPlace.slug == place_id)).first()
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cultural place not found.")
    return geo_service.discover_nearby(db, place, radius_km=radius_km, category_filter=category)


@router.get("/saved")
def list_saved_places(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedPlace).filter(SavedPlace.user_id == current_user.id).order_by(SavedPlace.created_at.desc()).all()
    items = []
    for s in rows:
        p = db.query(CulturalPlace).filter(CulturalPlace.id == s.place_id).first()
        if p:
            items.append({"saved_id": s.id, "personal_note": s.personal_note, "created_at": s.created_at, "place": geo_service.serialize_place(p)})
    return {"items": items}


@router.post("/saved", status_code=status.HTTP_201_CREATED)
def save_place(payload: SavePlaceRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    place = db.query(CulturalPlace).filter(CulturalPlace.id == payload.place_id).first()
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Place not found.")
    existing = db.query(SavedPlace).filter(SavedPlace.user_id == current_user.id, SavedPlace.place_id == place.id).first()
    if existing:
        existing.personal_note = payload.personal_note
        db.commit()
        return {"saved_id": existing.id, "place_id": place.id}
    sp = SavedPlace(user_id=current_user.id, place_id=place.id, personal_note=payload.personal_note)
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return {"saved_id": sp.id, "place_id": place.id}


@router.delete("/saved/{saved_id}")
def delete_saved_place(saved_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    sp = db.query(SavedPlace).filter(SavedPlace.id == saved_id, SavedPlace.user_id == current_user.id).first()
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved place not found.")
    db.delete(sp)
    db.commit()
    return {"deleted": True}
