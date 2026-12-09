import csv
import difflib
import io
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import RoleName, require_roles
from app.integrations.geo_service import haversine_km
from app.integrations.media_commons import VERIFIED_HERITAGE_IMAGES, normalize_image_list, normalize_image_record
from app.models.atlas import AccommodationRecord, CulturalPlace, NearbyPlace
from app.models.auth import User
from app.models.editorial import DataSyncLog
from app.models.gi import GIProduct, GIRegistration, GISource
from app.models.skill_fossil import Practitioner, Skill
from app.models.voyage import DestinationHighlight, RegionalFood

router = APIRouter(prefix="/gi", tags=["Geographical Indications (GI Explorer)"])

GI_CATEGORIES = [
    "Handicrafts",
    "Fabrics and Textiles",
    "Agricultural Products",
    "Food Stuff",
    "Manufactured Products",
]

_CATEGORY_ALIASES: Dict[str, List[str]] = {
    "handicrafts": ["handicrafts", "art forms"],
    "fabrics and textiles": ["fabrics and textiles", "handloom and textiles"],
    "agricultural products": ["agricultural products", "natural products"],
    "food stuff": ["food stuff", "food products", "foodstuffs"],
    "manufactured products": ["manufactured products", "traditional manufacturing"],
    "handloom and textiles": ["fabrics and textiles", "handloom and textiles"],
    "art forms": ["handicrafts", "art forms"],
    "food products": ["food stuff", "food products"],
}

_DISTRICT_EQUIV: Dict[str, List[str]] = {
    "tuticorin": ["tuticorin", "thoothukudi"],
    "thoothukudi": ["tuticorin", "thoothukudi"],
    "the nilgiris": ["the nilgiris", "nilgiris", "ooty", "udhagamandalam"],
    "nilgiris": ["the nilgiris", "nilgiris", "ooty", "udhagamandalam"],
    "kanniyakumari": ["kanniyakumari", "kanyakumari"],
    "kanyakumari": ["kanniyakumari", "kanyakumari"],
    "tiruchirappalli": ["tiruchirappalli", "trichy", "tiruchirapalli"],
    "trichy": ["tiruchirappalli", "trichy", "tiruchirapalli"],
    "sivaganga": ["sivaganga", "sivagangai", "karaikudi"],
    "sivagangai": ["sivaganga", "sivagangai", "karaikudi"],
    "kanchipuram": ["kanchipuram", "kancheepuram"],
    "kancheepuram": ["kanchipuram", "kancheepuram"],
    "thiruvallur": ["thiruvallur", "tiruvallur"],
    "tiruvallur": ["thiruvallur", "tiruvallur"],
}

_SLUG_IMAGE_FALLBACK = {
    "kancheepuram-silk": "kanchipuram_silk",
    "thanjavur-paintings": "thanjavur_painting",
    "thanjavur-art-plate": "thanjavur_art_plate",
    "madurai-sungudi": "madurai_sungudi",
    "chettinad-kottan": "chettinad_kottan",
    "aranmula-kannadi": "aranmula_kannadi",
    "kondapalli-bommallu": "kondapalli_toys",
}


def _slugify(v: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (v or "").lower()).strip("-")


def _safe_json(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _normalize_category(cat: str) -> str:
    low = (cat or "").strip().lower()
    if low in ("handloom and textiles", "fabrics and textiles"):
        return "Fabrics and Textiles"
    if low in ("art forms", "handicrafts"):
        return "Handicrafts"
    if low in ("natural products", "agricultural products"):
        return "Agricultural Products"
    if low in ("food products", "food stuff", "foodstuffs"):
        return "Food Stuff"
    if low in ("traditional manufacturing", "manufactured products"):
        return "Manufactured Products"
    return cat


def _is_registered(g: GIProduct, reg: Optional[GIRegistration]) -> bool:
    status_str = f"{g.verification_status or ''} {reg.registration_status if reg else ''}".lower()
    if "pending" in status_str or "opposed" in status_str or "not registered" in status_str or "examination" in status_str:
        return False
    if reg and (reg.registration_date or "").strip():
        return True
    return "registered" in status_str or "verified" in status_str


def _resolve_primary_image(g: GIProduct) -> Dict[str, Any]:
    primary = _safe_json(g.primary_image_json, {})
    if isinstance(primary, dict) and primary.get("image_url"):
        return normalize_image_record(primary)
    fb_key = _SLUG_IMAGE_FALLBACK.get(g.slug, "")
    if fb_key and fb_key in VERIFIED_HERITAGE_IMAGES:
        return normalize_image_record(VERIFIED_HERITAGE_IMAGES[fb_key])
    return {}


def _serialize_gi(g: GIProduct, db: Session, lang: str = "en") -> dict:
    reg = db.query(GIRegistration).filter(GIRegistration.gi_product_id == g.id).first()
    primary_img = _resolve_primary_image(g)
    gallery = normalize_image_list(_safe_json(g.image_gallery_json, []))
    if not gallery and primary_img.get("image_url"):
        gallery = [primary_img]

    translations = _safe_json(g.translations_json, {})
    lang_code = (lang or "en").lower()[:2]
    loc = translations.get(lang_code, {}) if isinstance(translations, dict) and lang_code in ("ta", "hi") else {}

    alt_names = _safe_json(g.alternate_names_json, [])
    sec_sources = _safe_json(g.secondary_sources_json, [])
    boundary = _safe_json(g.boundary_geojson, None)
    is_reg = _is_registered(g, reg)

    reg_status_label = "Registered"
    if not is_reg:
        if reg and reg.registration_status:
            reg_status_label = reg.registration_status
        elif "opposed" in (g.verification_status or "").lower():
            reg_status_label = "Opposed / Under Review"
        else:
            reg_status_label = "Pending / Under Examination"

    canonical_category = _normalize_category(g.category)

    return {
        "id": g.id,
        "slug": g.slug,
        "name": g.name,
        "official_name": g.name,
        "display_name": loc.get("name") or g.name,
        "tamil_name": g.tamil_name or "",
        "alternate_names": alt_names if isinstance(alt_names, list) else [],
        "category": canonical_category,
        "raw_category": g.category,
        "state": g.state,
        "district": g.district,
        "geographical_region": g.geographical_region,
        "geographical_area": g.geographical_area or g.geographical_region,
        "latitude": g.latitude,
        "longitude": g.longitude,
        "boundary_geojson": boundary,
        "description": loc.get("desc") or g.description,
        "english_description": g.description,
        "detailed_description": g.detailed_description or g.description,
        "traditional_method": g.traditional_method,
        "geographical_characteristics": g.geographical_characteristics,
        "historical_evolution": g.historical_evolution,
        "communities_involved": g.communities_involved,
        "materials": _safe_json(g.materials_json, []),
        "current_challenges": g.current_challenges,
        "linked_skill_id": g.linked_skill_id,
        "verification_status": g.verification_status,
        "is_registered": is_reg,
        "primary_image": primary_img,
        "image_gallery": gallery if isinstance(gallery, list) else [],
        "secondary_sources": sec_sources if isinstance(sec_sources, list) else [],
        "translations": translations if isinstance(translations, dict) else {},
        "registration": {
            "application_number": reg.application_number if reg else "",
            "certificate_number": reg.certificate_number if reg else "",
            "filing_date": reg.filing_date if reg else "",
            "registration_date": (reg.registration_date if (reg and is_reg) else ""),
            "registration_status": reg_status_label,
            "is_registered": is_reg,
            "applicant_name": reg.applicant_name if reg else "",
            "official_reference_url": (
                reg.official_registry_url
                if reg and reg.official_registry_url
                else "https://search.ipindia.gov.in/GIRPublicSearch/"
            ),
        },
    }


def _match_score(g: GIProduct, reg: Optional[GIRegistration], query: str) -> float:
    q = (query or "").strip().lower()
    if not q:
        return 1.0

    name_l = (g.name or "").lower()
    tamil_l = (g.tamil_name or "").lower()
    district_l = (g.district or "").lower()
    region_l = (g.geographical_region or "").lower()
    cat_l = _normalize_category(g.category or "").lower()
    app_no = (reg.application_number if reg else "").lower()
    alts = [str(a).lower() for a in (_safe_json(g.alternate_names_json, []) or [])]

    # Exact / Application number match
    if q.lstrip("#") == app_no and app_no:
        return 1.0
    if q == name_l or q == tamil_l or q in alts:
        return 0.99
    if name_l.startswith(q) or tamil_l.startswith(q) or any(a.startswith(q) for a in alts):
        return 0.96
    if q in name_l or q in tamil_l or any(q in a for a in alts):
        return 0.92
    if q in district_l or q in region_l or q in cat_l:
        return 0.86

    # Multi-word token matching across combined searchable text
    q_tokens = [t for t in re.split(r"\s+", q) if len(t) >= 2]
    haystack = " ".join([name_l, tamil_l, " ".join(alts), district_l, region_l, g.description.lower()])
    if len(q_tokens) >= 2 and all(t in haystack for t in q_tokens):
        return 0.89

    # Fuzzy / typo tolerance (difflib against product name, words, alternates & district)
    best_ratio = difflib.SequenceMatcher(None, q, name_l).ratio()
    for candidate in alts + [district_l] + re.split(r"[\s()/-]+", name_l):
        cand = candidate.strip()
        if len(cand) >= 3:
            r = difflib.SequenceMatcher(None, q, cand).ratio()
            if r > best_ratio:
                best_ratio = r

    # Token-by-token typo tolerance for multi-word typos e.g. "Tanjavor Paintng"
    if len(q_tokens) >= 2:
        name_words = [w for w in re.split(r"[\s()/-]+", " ".join([name_l] + alts + [district_l])) if len(w) >= 3]
        if name_words:
            avg_best = sum(
                max((difflib.SequenceMatcher(None, qt, nw).ratio() for nw in name_words), default=0.0)
                for qt in q_tokens
            ) / len(q_tokens)
            best_ratio = max(best_ratio, avg_best)

    return best_ratio if best_ratio >= 0.71 else 0.0


def _app_no_sort_key(g: GIProduct, reg: Optional[GIRegistration]) -> Tuple[int, str]:
    app_str = (reg.application_number if reg else "") or ""
    digits = re.sub(r"\D+", "", app_str)
    return (int(digits) if digits else 99999, (g.name or "").lower())


def _expand_district_terms(district: str) -> List[str]:
    low = (district or "").strip().lower()
    if not low:
        return []
    return _DISTRICT_EQUIV.get(low, [low])


@router.get("/categories")
def gi_categories(db: Session = Depends(get_db)):
    all_rows = db.query(GIProduct).all()
    counts: Dict[str, int] = {c: 0 for c in GI_CATEGORIES}
    districts_set = set()
    tn_count = 0
    for row in all_rows:
        norm = _normalize_category(row.category)
        counts[norm] = counts.get(norm, 0) + 1
        if row.state == "Tamil Nadu":
            tn_count += 1
        if row.district:
            districts_set.add(row.district)
    return {
        "categories": GI_CATEGORIES,
        "counts": counts,
        "districts": sorted(districts_set),
        "total_tamil_nadu": tn_count,
        "total_all": len(all_rows),
    }


@router.get("/autocomplete")
def autocomplete_gi_products(
    q: str = Query(..., min_length=1),
    lang: str = Query("en"),
    limit: int = Query(10, ge=1, le=20),
    db: Session = Depends(get_db),
):
    rows = db.query(GIProduct).all()
    regs = {r.gi_product_id: r for r in db.query(GIRegistration).all()}

    scored: List[Tuple[float, GIProduct, Optional[GIRegistration]]] = []
    for g in rows:
        reg = regs.get(g.id)
        sc = _match_score(g, reg, q)
        if sc > 0:
            scored.append((sc, g, reg))

    scored.sort(key=lambda item: (-item[0], _app_no_sort_key(item[1], item[2])))
    suggestions = []
    for sc, g, reg in scored[:limit]:
        ser = _serialize_gi(g, db, lang=lang)
        suggestions.append(
            {
                "id": ser["id"],
                "slug": ser["slug"],
                "name": ser["name"],
                "display_name": ser["display_name"],
                "tamil_name": ser["tamil_name"],
                "district": ser["district"],
                "state": ser["state"],
                "category": ser["category"],
                "application_number": ser["registration"]["application_number"],
                "is_registered": ser["is_registered"],
                "registration_status": ser["registration"]["registration_status"],
                "image_url": ser["primary_image"].get("image_url", ""),
                "score": round(sc, 3),
            }
        )
    return {"suggestions": suggestions, "query": q}


@router.get("/products")
def list_gi_products(
    state: Optional[str] = None,
    district: Optional[str] = None,
    category: Optional[str] = None,
    q: Optional[str] = None,
    year: Optional[str] = None,
    status_filter: Optional[str] = Query(None, description="all | registered | pending"),
    lang: str = Query("en"),
    limit: int = Query(24, ge=1, le=120),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(GIProduct)
    if state:
        query = query.filter(GIProduct.state.ilike(f"%{state}%"))

    rows = query.all()
    regs = {r.gi_product_id: r for r in db.query(GIRegistration).all()}

    allowed_cats: Optional[List[str]] = None
    if category and category.strip().lower() not in ("all", ""):
        low_cat = category.strip().lower()
        allowed_cats = _CATEGORY_ALIASES.get(low_cat, [low_cat])

    dist_terms = _expand_district_terms(district) if district else []
    year_q = (year or "").strip()
    stat_q = (status_filter or "all").strip().lower()

    matched: List[Tuple[float, GIProduct, Optional[GIRegistration]]] = []
    districts_found = set()
    for g in rows:
        reg = regs.get(g.id)
        if g.district:
            districts_found.add(g.district)

        if allowed_cats is not None:
            g_cat_l = (g.category or "").strip().lower()
            norm_l = _normalize_category(g.category or "").lower()
            if g_cat_l not in allowed_cats and norm_l not in allowed_cats:
                continue

        if dist_terms:
            dist_hay = f"{g.district or ''} {g.geographical_region or ''}".lower()
            if not any(t in dist_hay for t in dist_terms):
                continue

        is_reg = _is_registered(g, reg)
        if stat_q == "registered" and not is_reg:
            continue
        if stat_q in ("pending", "unregistered", "opposed") and is_reg:
            continue

        if year_q:
            date_hay = f"{reg.registration_date if reg else ''} {reg.filing_date if reg else ''}"
            if year_q not in date_hay:
                continue

        sc = _match_score(g, reg, q or "")
        if sc <= 0:
            continue
        matched.append((sc, g, reg))

    if (q or "").strip():
        matched.sort(key=lambda item: (-item[0], _app_no_sort_key(item[1], item[2])))
    else:
        matched.sort(key=lambda item: _app_no_sort_key(item[1], item[2]))

    total = len(matched)
    page_slice = matched[offset : offset + limit]
    items = [_serialize_gi(g, db, lang=lang) for _, g, _ in page_slice]

    return {
        "items": items,
        "total": total,
        "count": len(items),
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(items)) < total,
        "next_offset": (offset + len(items)) if (offset + len(items)) < total else None,
        "districts": sorted(districts_found),
    }


@router.get("/map")
def gi_map_markers(
    category: Optional[str] = None,
    status_filter: Optional[str] = None,
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    items = db.query(GIProduct).filter(GIProduct.latitude.isnot(None), GIProduct.longitude.isnot(None)).all()
    regs = {r.gi_product_id: r for r in db.query(GIRegistration).all()}

    allowed_cats: Optional[List[str]] = None
    if category and category.strip().lower() not in ("all", ""):
        low_cat = category.strip().lower()
        allowed_cats = _CATEGORY_ALIASES.get(low_cat, [low_cat])
    stat_q = (status_filter or "all").strip().lower()

    markers = []
    district_counts: Dict[str, int] = {}
    for g in items:
        reg = regs.get(g.id)
        if allowed_cats is not None:
            if (g.category or "").lower() not in allowed_cats and _normalize_category(g.category or "").lower() not in allowed_cats:
                continue
        is_reg = _is_registered(g, reg)
        if stat_q == "registered" and not is_reg:
            continue
        if stat_q == "pending" and is_reg:
            continue

        if g.state == "Tamil Nadu" and g.district:
            district_counts[g.district] = district_counts.get(g.district, 0) + 1

        ser = _serialize_gi(g, db, lang=lang)
        markers.append(
            {
                "id": ser["id"],
                "slug": ser["slug"],
                "name": ser["name"],
                "display_name": ser["display_name"],
                "tamil_name": ser["tamil_name"],
                "category": ser["category"],
                "state": ser["state"],
                "district": ser["district"],
                "latitude": g.latitude,
                "longitude": g.longitude,
                "application_number": ser["registration"]["application_number"],
                "is_registered": ser["is_registered"],
                "registration_status": ser["registration"]["registration_status"],
                "image_url": ser["primary_image"].get("image_url", ""),
            }
        )

    markers.sort(key=lambda m: int(re.sub(r"\D+", "", m["application_number"]) or 99999))
    return {"items": markers, "total": len(markers), "district_counts": district_counts}


@router.get("/districts/{district_name}")
def get_district_gi_dossier(
    district_name: str,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    """Return every GI product, special heritage place, regional dish, and craft skill for a Tamil Nadu district."""
    terms = _expand_district_terms(district_name)
    all_gis = db.query(GIProduct).filter(GIProduct.state == "Tamil Nadu").all()
    regs = {r.gi_product_id: r for r in db.query(GIRegistration).all()}

    direct_gis = []
    for g in all_gis:
        hay = f"{g.district or ''} {g.geographical_region or ''}".lower()
        if any(t in hay for t in terms):
            direct_gis.append(g)

    direct_gis.sort(key=lambda g: _app_no_sort_key(g, regs.get(g.id)))

    # If reference coordinates are provided (from GeoJSON district centroid) or first GI exists, find nearby GIs too
    ref_lat = lat
    ref_lng = lng
    if ref_lat is None and direct_gis:
        ref_lat = direct_gis[0].latitude
        ref_lng = direct_gis[0].longitude

    direct_ids = {g.id for g in direct_gis}
    nearby_gis: List[Tuple[float, GIProduct]] = []
    if ref_lat is not None and ref_lng is not None:
        for g in all_gis:
            if g.id in direct_ids or g.latitude is None or g.longitude is None:
                continue
            dist_km = haversine_km(ref_lat, ref_lng, g.latitude, g.longitude)
            if dist_km <= 85.0:
                nearby_gis.append((dist_km, g))
        nearby_gis.sort(key=lambda pair: pair[0])

    # Cultural places, foods, and skills in this district or within 80 km
    all_places = db.query(CulturalPlace).all()
    places_out = []
    for p in all_places:
        phay = f"{p.district or ''} {p.name or ''}".lower()
        dist_p = haversine_km(ref_lat, ref_lng, p.latitude, p.longitude) if (ref_lat is not None and ref_lng is not None) else None
        if any(t in phay for t in terms) or (dist_p is not None and dist_p <= 75.0):
            places_out.append(
                {
                    "id": p.id,
                    "slug": p.slug,
                    "name": p.name,
                    "district": p.district,
                    "category": p.place_category,
                    "summary": p.cultural_significance or p.historical_background,
                    "latitude": p.latitude,
                    "longitude": p.longitude,
                    "distance_km": round(dist_p, 1) if dist_p is not None else None,
                }
            )
    places_out.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 999)

    all_foods = db.query(RegionalFood).all()
    foods_out = []
    for f in all_foods:
        fhay = f"{f.district or ''} {f.cuisine_subregion or ''}".lower()
        dist_f = (
            haversine_km(ref_lat, ref_lng, f.latitude, f.longitude)
            if (ref_lat is not None and ref_lng is not None and f.latitude and f.longitude)
            else None
        )
        if any(t in fhay for t in terms) or (dist_f is not None and dist_f <= 75.0):
            img_d = _safe_json(f.image_json, {})
            foods_out.append(
                {
                    "id": f.id,
                    "slug": f.slug,
                    "name": f.name,
                    "district": f.district,
                    "dish_category": f.dish_category,
                    "short_description": f.short_description,
                    "image_url": img_d.get("image_url", "") if isinstance(img_d, dict) else "",
                    "distance_km": round(dist_f, 1) if dist_f is not None else None,
                }
            )
    foods_out.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 999)

    all_skills = db.query(Skill).filter(Skill.visibility == "public").all()
    skills_out = []
    for s in all_skills:
        shay = f"{s.region or ''} {s.name or ''}".lower()
        dist_s = (
            haversine_km(ref_lat, ref_lng, s.latitude, s.longitude)
            if (ref_lat is not None and ref_lng is not None and s.latitude and s.longitude)
            else None
        )
        if any(t in shay for t in terms) or (dist_s is not None and dist_s <= 75.0):
            skills_out.append(
                {
                    "id": s.id,
                    "slug": s.slug,
                    "name": s.name,
                    "region": s.region,
                    "category": s.category,
                    "documentation_status": s.documentation_status,
                }
            )

    return {
        "district": district_name,
        "center": {"latitude": ref_lat, "longitude": ref_lng},
        "gi_count": len(direct_gis),
        "gi_products": [_serialize_gi(g, db, lang=lang) for g in direct_gis],
        "nearby_gi_products": [
            {**_serialize_gi(g, db, lang=lang), "distance_km": round(dkm, 1)}
            for dkm, g in nearby_gis[:8]
        ],
        "heritage_places": places_out[:6],
        "regional_foods": foods_out[:6],
        "traditional_skills": skills_out[:6],
    }


def _build_while_you_are_here(g: GIProduct, db: Session, lang: str = "en") -> dict:
    """Regional discovery cross-links: monuments, local dishes, nearby GIs, artisan workshops & stays."""
    lat = g.latitude
    lng = g.longitude
    terms = _expand_district_terms(g.district or "")

    # 1. Heritage places & monuments
    places_list = []
    all_places = db.query(CulturalPlace).all()
    for p in all_places:
        dist = haversine_km(lat, lng, p.latitude, p.longitude) if (lat is not None and lng is not None) else 999.0
        same_dist = any(t in f"{p.district} {p.name}".lower() for t in terms)
        if same_dist or dist <= 75.0:
            places_list.append(
                {
                    "id": p.id,
                    "slug": p.slug,
                    "name": p.name,
                    "district": p.district,
                    "category": p.place_category,
                    "summary": p.cultural_significance or p.historical_background,
                    "latitude": p.latitude,
                    "longitude": p.longitude,
                    "distance_km": round(dist, 1) if dist < 999 else None,
                }
            )
    places_list.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 999)

    # Also grab specific OSM/curated NearbyPlaces near the closest CulturalPlace
    attractions_list = []
    if lat is not None and lng is not None:
        for np in db.query(NearbyPlace).limit(200).all():
            d = haversine_km(lat, lng, np.latitude, np.longitude)
            if d <= 45.0:
                attractions_list.append(
                    {
                        "name": np.name,
                        "category": np.category,
                        "address": np.address,
                        "distance_km": round(d, 1),
                    }
                )
        attractions_list.sort(key=lambda x: x["distance_km"])

    # 2. Traditional foods
    foods_list = []
    for f in db.query(RegionalFood).all():
        d = haversine_km(lat, lng, f.latitude, f.longitude) if (lat is not None and lng is not None and f.latitude and f.longitude) else 999.0
        same_dist = any(t in f"{f.district} {f.cuisine_subregion}".lower() for t in terms)
        if same_dist or d <= 75.0:
            img_d = _safe_json(f.image_json, {})
            foods_list.append(
                {
                    "id": f.id,
                    "slug": f.slug,
                    "name": f.name,
                    "district": f.district,
                    "dish_category": f.dish_category,
                    "short_description": f.short_description,
                    "image_url": img_d.get("image_url", "") if isinstance(img_d, dict) else "",
                    "distance_km": round(d, 1) if d < 999 else None,
                }
            )
    foods_list.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 999)

    # 3. Other GI products in the same district or nearby 75km
    other_gis = []
    for og in db.query(GIProduct).filter(GIProduct.id != g.id).all():
        if og.latitude is None or og.longitude is None:
            continue
        d = haversine_km(lat, lng, og.latitude, og.longitude) if (lat is not None and lng is not None) else 999.0
        same_dist = any(t in f"{og.district}".lower() for t in terms)
        if same_dist or d <= 75.0:
            ser_o = _serialize_gi(og, db, lang=lang)
            other_gis.append(
                {
                    "id": ser_o["id"],
                    "slug": ser_o["slug"],
                    "name": ser_o["name"],
                    "display_name": ser_o["display_name"],
                    "tamil_name": ser_o["tamil_name"],
                    "category": ser_o["category"],
                    "district": ser_o["district"],
                    "application_number": ser_o["registration"]["application_number"],
                    "is_registered": ser_o["is_registered"],
                    "image_url": ser_o["primary_image"].get("image_url", ""),
                    "distance_km": round(d, 1) if d < 999 else None,
                }
            )
    other_gis.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 999)

    # 4. Artisan workshops & living skills
    skills_list = []
    if g.linked_skill_id:
        sk = db.query(Skill).filter(Skill.id == g.linked_skill_id).first()
        if sk:
            skills_list.append(
                {"id": sk.id, "slug": sk.slug, "name": sk.name, "region": sk.region, "category": sk.category}
            )
    for sk in db.query(Skill).filter(Skill.visibility == "public").all():
        if any(x["id"] == sk.id for x in skills_list):
            continue
        d = haversine_km(lat, lng, sk.latitude, sk.longitude) if (lat is not None and lng is not None and sk.latitude and sk.longitude) else 999.0
        if any(t in (sk.region or "").lower() for t in terms) or d <= 65.0:
            skills_list.append(
                {"id": sk.id, "slug": sk.slug, "name": sk.name, "region": sk.region, "category": sk.category}
            )

    # 5. Nearby stays
    stays_list = []
    if lat is not None and lng is not None:
        for st in db.query(AccommodationRecord).limit(200).all():
            d = haversine_km(lat, lng, st.latitude, st.longitude)
            if d <= 65.0:
                stays_list.append(
                    {
                        "name": st.name,
                        "stay_type": st.stay_type,
                        "address": st.address,
                        "distance_km": round(d, 1),
                    }
                )
        stays_list.sort(key=lambda x: x["distance_km"])

    return {
        "heritage_places": places_list[:4],
        "nearby_attractions": attractions_list[:4],
        "traditional_foods": foods_list[:4],
        "other_gi_products": other_gis[:6],
        "artisan_skills": skills_list[:4],
        "nearby_stays": stays_list[:3],
    }


@router.get("/products/{id_or_slug}")
def get_gi_product(id_or_slug: str, lang: str = Query("en"), db: Session = Depends(get_db)):
    g = db.query(GIProduct).filter((GIProduct.id == id_or_slug) | (GIProduct.slug == id_or_slug)).first()
    if not g:
        raise HTTPException(status_code=404, detail="GI product not found")
    data = _serialize_gi(g, db, lang=lang)
    data["while_you_are_here"] = _build_while_you_are_here(g, db, lang=lang)
    return data


@router.post("/import", status_code=status.HTTP_201_CREATED)
def import_official_gi_csv(
    file: UploadFile = File(...),
    reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    """
    Documented official GI dataset ingestion endpoint.
    Accepts CSV exported from official IP India / DPIIT GI registers without aggressive web scraping.
    Required columns: name, application_number, state, category, description
    """
    raw = file.file.read().decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    src = GISource(
        name=f"Imported GI Register CSV ({file.filename})",
        publisher="Intellectual Property India / Official Dataset Import",
        official_url="https://www.ipindia.gov.in/geographical-indications-track-application-list-of-registered-geographical-indications-and-authorised-users-part-a-register-list-of-registered-gi-of-india",
        document_reference=file.filename or "gi_import.csv",
    )
    db.add(src)
    db.flush()

    imported = 0
    for row in reader:
        name = (row.get("name") or "").strip()
        app_no = (row.get("application_number") or "").strip()
        if not name or not app_no:
            continue
        slug = _slugify(name)
        if db.query(GIProduct).filter(GIProduct.slug == slug).first():
            continue
        reg_status = (row.get("registration_status") or "Registered").strip()
        g = GIProduct(
            slug=slug,
            name=name,
            tamil_name=(row.get("tamil_name") or "").strip(),
            category=(row.get("category") or "Handicrafts").strip(),
            state=(row.get("state") or "India").strip(),
            district=(row.get("district") or "").strip(),
            geographical_region=(row.get("geographical_region") or row.get("state") or "India").strip(),
            geographical_area=(row.get("geographical_area") or row.get("geographical_region") or "").strip(),
            description=(row.get("description") or f"Registered GI product: {name}").strip(),
            verification_status="Verified Official Registry Record" if reg_status.lower() == "registered" else reg_status,
        )
        db.add(g)
        db.flush()
        db.add(
            GIRegistration(
                gi_product_id=g.id,
                gi_source_id=src.id,
                application_number=app_no,
                certificate_number=(row.get("certificate_number") or "").strip(),
                filing_date=(row.get("filing_date") or "").strip(),
                registration_date=(row.get("registration_date") or "").strip(),
                registration_status=reg_status,
                applicant_name=(row.get("applicant_name") or "").strip(),
            )
        )
        imported += 1

    db.add(
        DataSyncLog(
            source_name=src.name,
            sync_type="gi",
            status="success",
            records_processed=imported,
            message=f"Imported {imported} GI records",
        )
    )
    record_audit_event(
        db,
        actor_id=reviewer.id,
        action="gi.imported",
        entity_type="gi_source",
        entity_id=src.id,
        summary=f"Imported {imported} GI records from CSV",
    )
    db.commit()
    return {"imported": imported, "source_id": src.id}
