import json
import re
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import get_current_user
from app.integrations.media_commons import VERIFIED_HERITAGE_IMAGES
from app.integrations.vector_store import vector_store
from app.models.auth import User
from app.models.heritage_ar import HeritageSite, HeritageTrail, HeritageTrailStop, HistoricalObject
from app.models.provenance import Source


router = APIRouter(prefix="/heritage", tags=["HeritageAR"])


class HeritageSiteCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=220)
    site_type: str
    region: str
    latitude: float
    longitude: float
    historical_period: str
    date_precision: str = "approximate"
    architectural_details: str = ""
    documented_history: str = ""
    inscriptions: List[dict] = []
    related_traditions: List[str] = []
    timeline_events: List[dict] = []
    reconstruction_layers: List[dict] = []
    audio_narration_text: str = ""
    research_notes: str = ""
    source_id: Optional[str] = None


class TrailCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    region: str
    description: str = ""
    estimated_duration_hours: float = 2.0
    stops: List[dict] = []  # [{site_id, stop_order, audio_guide_script, stop_note}]


def _slugify(val: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", val.lower()).strip("-")[:140] or "site"


HERITAGE_SITE_IMAGES = {
    "brihadeeswarar-temple-thanjavur": VERIFIED_HERITAGE_IMAGES["brihadeeswarar"],
    "kanchipuram-weaver-quarters-and-temples": VERIFIED_HERITAGE_IMAGES["kanchipuram_temple"],
}


def _serialize_site(site: HeritageSite, db: Session) -> dict:
    source = db.query(Source).filter(Source.id == site.source_id).first() if site.source_id else None
    objects = db.query(HistoricalObject).filter(HistoricalObject.site_id == site.id).all()
    return {
        "id": site.id,
        "slug": site.slug,
        "name": site.name,
        "site_type": site.site_type,
        "region": site.region,
        "latitude": site.latitude,
        "longitude": site.longitude,
        "historical_period": site.historical_period,
        "date_precision": site.date_precision,
        "architectural_details": site.architectural_details,
        "documented_history": site.documented_history,
        "inscriptions": json.loads(site.inscriptions_json or "[]"),
        "related_traditions": json.loads(site.related_traditions_json or "[]"),
        "timeline_events": json.loads(site.timeline_events_json or "[]"),
        "reconstruction_layers": json.loads(site.reconstruction_layers_json or "[]"),
        "model_3d_config": json.loads(site.model_3d_config_json or "{}"),
        "audio_narration_text": site.audio_narration_text,
        "ar_architecture": {
            "status": site.ar_readiness_status,
            "supported_targets": ["WebXR / Three.js 3D Monument Preview (Active)", "Unity / ARCore Geospatial Anchor Spec (Integration Boundary)"],
            "camera_ar_live": False,
            "honest_notice": (
                "Interactive 3D architectural geometry inspection is active in-browser via Three.js. "
                "Native mobile camera AR (ARCore / Unity spatial tracking) is architected via geospatial coordinates and anchor metadata but requires a native mobile companion build."
            ),
        },
        "research_notes": site.research_notes,
        "verification_status": site.verification_status,
        "is_demonstration": site.is_demonstration,
        "image": HERITAGE_SITE_IMAGES.get(site.slug),
        "objects": [
            {
                "id": o.id,
                "name": o.name,
                "object_type": o.object_type,
                "period_label": o.period_label,
                "material": o.material,
                "description": o.description,
                "verification_status": o.verification_status,
            }
            for o in objects
        ],
        "source": (
            {"id": source.id, "title": source.title, "institution": source.institution, "url_or_identifier": source.url_or_identifier}
            if source
            else None
        ),
    }


@router.get("/sites")
def list_sites(
    site_type: Optional[str] = None,
    region: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(HeritageSite).filter(HeritageSite.visibility == "public")
    if site_type:
        query = query.filter(HeritageSite.site_type == site_type)
    if region:
        query = query.filter(HeritageSite.region.ilike(f"%{region}%"))
    if q:
        query = query.filter(
            HeritageSite.name.ilike(f"%{q}%")
            | HeritageSite.documented_history.ilike(f"%{q}%")
            | HeritageSite.architectural_details.ilike(f"%{q}%")
        )
    sites = query.order_by(HeritageSite.created_at.desc()).all()
    return {"items": [_serialize_site(s, db) for s in sites]}


@router.post("/sites", status_code=status.HTTP_201_CREATED)
def create_site(
    payload: HeritageSiteCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slug = _slugify(payload.name)
    if db.query(HeritageSite).filter(HeritageSite.slug == slug).first():
        slug = f"{slug}-{len(payload.name)}"
    site = HeritageSite(
        slug=slug,
        name=payload.name.strip(),
        site_type=payload.site_type,
        region=payload.region,
        latitude=payload.latitude,
        longitude=payload.longitude,
        historical_period=payload.historical_period,
        date_precision=payload.date_precision,
        architectural_details=payload.architectural_details,
        documented_history=payload.documented_history,
        inscriptions_json=json.dumps(payload.inscriptions),
        related_traditions_json=json.dumps(payload.related_traditions),
        timeline_events_json=json.dumps(payload.timeline_events),
        reconstruction_layers_json=json.dumps(payload.reconstruction_layers),
        model_3d_config_json=json.dumps({"preset": "stepped_sanctum", "annotations": []}),
        audio_narration_text=payload.audio_narration_text,
        research_notes=payload.research_notes,
        verification_status="Community Contribution",
        source_id=payload.source_id,
    )
    db.add(site)
    db.flush()
    vector_store.index_chunk(
        db,
        module="heritage",
        ref_id=site.id,
        text=f"{site.name}. {site.site_type}. {site.region}. {site.historical_period}. {site.documented_history}",
        visibility="public",
        owner_id=current_user.id,
        metadata={"title": site.name, "region": site.region, "site_type": site.site_type},
    )
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="heritage_site.created",
        entity_type="heritage_site",
        entity_id=site.id,
        summary=f"Added heritage site '{site.name}'",
    )
    db.commit()
    db.refresh(site)
    return _serialize_site(site, db)


@router.get("/trails")
def list_trails(db: Session = Depends(get_db)):
    trails = db.query(HeritageTrail).filter(HeritageTrail.visibility == "public").all()
    results = []
    for t in trails:
        stops = (
            db.query(HeritageTrailStop)
            .filter(HeritageTrailStop.trail_id == t.id)
            .order_by(HeritageTrailStop.stop_order.asc())
            .all()
        )
        stop_details = []
        for st in stops:
            site = db.query(HeritageSite).filter(HeritageSite.id == st.site_id).first()
            if site:
                stop_details.append(
                    {
                        "id": st.id,
                        "stop_order": st.stop_order,
                        "site_id": site.id,
                        "site_name": site.name,
                        "latitude": site.latitude,
                        "longitude": site.longitude,
                        "audio_guide_script": st.audio_guide_script,
                        "stop_note": st.stop_note,
                    }
                )
        results.append(
            {
                "id": t.id,
                "title": t.title,
                "region": t.region,
                "description": t.description,
                "estimated_duration_hours": t.estimated_duration_hours,
                "is_demonstration": t.is_demonstration,
                "stops": stop_details,
            }
        )
    return {"items": results}


@router.post("/trails", status_code=status.HTTP_201_CREATED)
def create_trail(
    payload: TrailCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    trail = HeritageTrail(
        title=payload.title.strip(),
        region=payload.region,
        description=payload.description,
        estimated_duration_hours=payload.estimated_duration_hours,
        creator_id=current_user.id,
        visibility="public",
    )
    db.add(trail)
    db.flush()
    for idx, s in enumerate(payload.stops, start=1):
        db.add(
            HeritageTrailStop(
                trail_id=trail.id,
                site_id=s["site_id"],
                stop_order=s.get("stop_order", idx),
                audio_guide_script=s.get("audio_guide_script", ""),
                stop_note=s.get("stop_note", ""),
            )
        )
    db.commit()
    return {"id": trail.id, "title": trail.title}


@router.get("/sites/{site_id}")
def get_site_detail(site_id: str, db: Session = Depends(get_db)):
    site = db.query(HeritageSite).filter(HeritageSite.id == site_id).first()
    if not site or site.visibility != "public":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Heritage site not found.")
    return _serialize_site(site, db)
