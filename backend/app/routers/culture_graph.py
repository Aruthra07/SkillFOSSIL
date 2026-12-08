import json
import re
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import RoleName, get_current_user, get_optional_current_user, require_roles
from app.integrations.graph_store import graph_store
from app.integrations.vector_store import vector_store
from app.models.auth import User
from app.models.culture import CulturalRecord, Place
from app.models.knowledge import KnowledgeNode, KnowledgeRelationship
from app.models.provenance import Source


router = APIRouter(prefix="/culture", tags=["CultureGraph"])

CULTURAL_CATEGORIES = [
    "Traditional crafts",
    "Handloom and textiles",
    "Folk arts",
    "Traditional architecture",
    "Regional festivals",
    "Music and instruments",
    "Food traditions",
    "Agriculture",
    "Oral traditions",
    "Language and literature",
    "Traditional materials",
    "Community practices",
    "Historical objects",
    "Regional customs",
]


class CulturalRecordCreate(BaseModel):
    name: str = Field(min_length=2, max_length=220)
    category: str
    region: str
    language: str = "English"
    description: str = Field(min_length=10)
    historical_context: str = ""
    date_precision: str = "approximate"  # exact, approximate, range, unknown
    period_label: str = "Period uncertain / awaiting archival dating"
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    materials: List[str] = []
    techniques: List[str] = []
    communities: List[str] = []
    people: List[str] = []
    source_id: Optional[str] = None
    place_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class RelationshipCreate(BaseModel):
    source_node_id: str
    target_node_id: str
    relationship_type: str
    description: str = ""
    source_id: Optional[str] = None
    verification_label: str = "Community Contribution"


def _slugify(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return base[:140] or "cultural-record"


def _serialize_record(r: CulturalRecord, db: Session) -> dict:
    place = db.query(Place).filter(Place.id == r.place_id).first() if r.place_id else None
    source = db.query(Source).filter(Source.id == r.source_id).first() if r.source_id else None
    return {
        "id": r.id,
        "slug": r.slug,
        "name": r.name,
        "category": r.category,
        "region": r.region,
        "language": r.language,
        "description": r.description,
        "historical_context": r.historical_context,
        "date_precision": r.date_precision,
        "period_label": r.period_label,
        "start_year": r.start_year,
        "end_year": r.end_year,
        "materials": json.loads(r.materials_json or "[]"),
        "techniques": json.loads(r.techniques_json or "[]"),
        "communities": json.loads(r.communities_json or "[]"),
        "people": json.loads(r.people_json or "[]"),
        "media_urls": json.loads(r.media_urls_json or "[]"),
        "verification_status": r.verification_status,
        "review_status": r.review_status,
        "is_demonstration": r.is_demonstration,
        "place": (
            {
                "id": place.id,
                "name": place.name,
                "region": place.region,
                "latitude": place.latitude,
                "longitude": place.longitude,
                "is_approximate_location": place.is_approximate_location,
            }
            if place
            else None
        ),
        "source": (
            {
                "id": source.id,
                "title": source.title,
                "author": source.author,
                "institution": source.institution,
                "source_type": source.source_type,
                "verification_status": source.verification_status,
            }
            if source
            else None
        ),
        "created_at": r.created_at,
    }


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    records = db.query(CulturalRecord).filter(CulturalRecord.visibility == "public").all()
    counts = {cat: 0 for cat in CULTURAL_CATEGORIES}
    for r in records:
        counts[r.category] = counts.get(r.category, 0) + 1
    return {
        "categories": [{"name": k, "count": v} for k, v in counts.items()],
    }


@router.get("/records")
def list_records(
    category: Optional[str] = None,
    region: Optional[str] = None,
    language: Optional[str] = None,
    q: Optional[str] = None,
    verification_status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(CulturalRecord).filter(
        CulturalRecord.visibility == "public",
        CulturalRecord.review_status.in_(["Published", "Approved"]),
    )
    if category:
        query = query.filter(CulturalRecord.category == category)
    if region:
        query = query.filter(CulturalRecord.region.ilike(f"%{region}%"))
    if language:
        query = query.filter(CulturalRecord.language.ilike(f"%{language}%"))
    if verification_status:
        query = query.filter(CulturalRecord.verification_status == verification_status)
    if q:
        query = query.filter(
            CulturalRecord.name.ilike(f"%{q}%")
            | CulturalRecord.description.ilike(f"%{q}%")
            | CulturalRecord.materials_json.ilike(f"%{q}%")
            | CulturalRecord.techniques_json.ilike(f"%{q}%")
        )
    rows = query.order_by(CulturalRecord.created_at.desc()).all()
    return {"items": [_serialize_record(r, db) for r in rows]}


@router.get("/records/{record_id}")
def get_record(record_id: str, db: Session = Depends(get_db)):
    record = db.query(CulturalRecord).filter(CulturalRecord.id == record_id).first()
    if not record or record.visibility != "public":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cultural record not found.")
    node = db.query(KnowledgeNode).filter(KnowledgeNode.module == "culture", KnowledgeNode.ref_id == record.id).first()
    subgraph = graph_store.get_subgraph(db, center_node_id=node.id, depth=2) if node else {"nodes": [], "edges": []}
    return {
        "record": _serialize_record(record, db),
        "graph": subgraph,
    }


@router.post("/records", status_code=status.HTTP_201_CREATED)
def create_cultural_record(
    payload: CulturalRecordCreate,
    current_user: User = Depends(
        require_roles(
            RoleName.CONTRIBUTOR.value,
            RoleName.KNOWLEDGE_KEEPER.value,
            RoleName.RESEARCHER.value,
            RoleName.REVIEWER.value,
        )
    ),
    db: Session = Depends(get_db),
):
    place_id = None
    if payload.place_name:
        place = Place(
            name=payload.place_name,
            region=payload.region,
            latitude=payload.latitude,
            longitude=payload.longitude,
            is_approximate_location=True,
        )
        db.add(place)
        db.flush()
        place_id = place.id

    slug_base = _slugify(payload.name)
    slug = slug_base
    suffix = 1
    while db.query(CulturalRecord).filter(CulturalRecord.slug == slug).first():
        suffix += 1
        slug = f"{slug_base}-{suffix}"

    auto_publish = current_user.role in (RoleName.REVIEWER.value, RoleName.ADMIN.value)
    record = CulturalRecord(
        slug=slug,
        name=payload.name,
        category=payload.category,
        region=payload.region,
        language=payload.language,
        description=payload.description,
        historical_context=payload.historical_context,
        date_precision=payload.date_precision,
        period_label=payload.period_label,
        start_year=payload.start_year,
        end_year=payload.end_year,
        materials_json=json.dumps(payload.materials),
        techniques_json=json.dumps(payload.techniques),
        communities_json=json.dumps(payload.communities),
        people_json=json.dumps(payload.people),
        place_id=place_id,
        verification_status="Verified Record" if auto_publish else "Community Contribution",
        review_status="Published" if auto_publish else "Submitted",
        visibility="public",
        contributor_id=current_user.id,
        source_id=payload.source_id,
    )
    db.add(record)
    db.flush()

    node = KnowledgeNode(
        node_type="Tradition",
        module="culture",
        ref_id=record.id,
        label=record.name,
        region=record.region,
        summary=record.description[:280],
        visibility="public",
        owner_id=current_user.id,
    )
    db.add(node)
    vector_store.index_chunk(
        db,
        module="culture",
        ref_id=record.id,
        text=f"{record.name}. {record.category}. {record.region}. {record.description} {' '.join(payload.materials)} {' '.join(payload.techniques)}",
        visibility="public",
        owner_id=current_user.id,
        metadata={"title": record.name, "region": record.region, "category": record.category},
    )
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="cultural_record.created",
        entity_type="cultural_record",
        entity_id=record.id,
        summary=f"Created cultural record '{record.name}' ({record.review_status})",
        source_id=payload.source_id,
    )
    db.commit()
    db.refresh(record)
    return _serialize_record(record, db)


@router.get("/graph")
def explore_graph(
    center_node_id: Optional[str] = None,
    region: Optional[str] = None,
    node_type: Optional[str] = None,
    module: Optional[str] = None,
    q: Optional[str] = None,
    depth: int = Query(default=2, ge=1, le=3),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    return graph_store.get_subgraph(
        db,
        center_node_id=center_node_id,
        region=region,
        node_type=node_type,
        module=module,
        query=q,
        current_user_id=current_user.id if current_user else None,
        depth=depth,
    )


@router.post("/graph/relationships", status_code=status.HTTP_201_CREATED)
def add_relationship(
    payload: RelationshipCreate,
    current_user: User = Depends(
        require_roles(RoleName.CONTRIBUTOR.value, RoleName.RESEARCHER.value, RoleName.REVIEWER.value)
    ),
    db: Session = Depends(get_db),
):
    if not payload.source_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Every cultural relationship requires a provenance source reference (source_id).",
        )
    rel = KnowledgeRelationship(
        source_node_id=payload.source_node_id,
        target_node_id=payload.target_node_id,
        relationship_type=payload.relationship_type,
        description=payload.description,
        source_id=payload.source_id,
        verification_label=payload.verification_label,
        created_by=current_user.id,
    )
    db.add(rel)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="knowledge_relationship.created",
        entity_type="knowledge_relationship",
        entity_id=rel.id,
        summary=f"Added relationship '{payload.relationship_type}' with provenance",
        source_id=payload.source_id,
    )
    db.commit()
    return {"id": rel.id, "relationship_type": rel.relationship_type, "source_id": rel.source_id}


@router.get("/map")
def cultural_map(region: Optional[str] = None, category: Optional[str] = None, db: Session = Depends(get_db)):
    records = db.query(CulturalRecord).filter(
        CulturalRecord.visibility == "public",
        CulturalRecord.review_status.in_(["Published", "Approved"]),
    )
    if region:
        records = records.filter(CulturalRecord.region.ilike(f"%{region}%"))
    if category:
        records = records.filter(CulturalRecord.category == category)

    markers = []
    for rec in records.all():
        if not rec.place_id:
            continue
        place = db.query(Place).filter(Place.id == rec.place_id).first()
        if place and place.latitude is not None and place.longitude is not None:
            markers.append(
                {
                    "record_id": rec.id,
                    "name": rec.name,
                    "category": rec.category,
                    "region": rec.region,
                    "place_name": place.name,
                    "latitude": place.latitude,
                    "longitude": place.longitude,
                    "is_approximate_location": place.is_approximate_location,
                    "verification_status": rec.verification_status,
                }
            )
    return {"markers": markers}


@router.get("/timeline")
def cultural_timeline(db: Session = Depends(get_db)):
    records = (
        db.query(CulturalRecord)
        .filter(CulturalRecord.visibility == "public", CulturalRecord.review_status.in_(["Published", "Approved"]))
        .all()
    )
    items = []
    for r in records:
        items.append(
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "region": r.region,
                "date_precision": r.date_precision,
                "period_label": r.period_label,
                "start_year": r.start_year,
                "end_year": r.end_year,
                "verification_status": r.verification_status,
                "is_demonstration": r.is_demonstration,
            }
        )
    items.sort(key=lambda x: (x["start_year"] is None, x["start_year"] or 9999))
    return {"timeline": items}


@router.get("/compare")
def compare_records(ids: str = Query(..., description="Comma-separated CulturalRecord IDs"), db: Session = Depends(get_db)):
    id_list = [i.strip() for i in ids.split(",") if i.strip()][:4]
    if len(id_list) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Select at least two cultural records to compare.")
    records = db.query(CulturalRecord).filter(CulturalRecord.id.in_(id_list), CulturalRecord.visibility == "public").all()
    if len(records) < 2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Records not found for comparison.")

    serialized = [_serialize_record(r, db) for r in records]
    mat_sets = [set(s["materials"]) for s in serialized]
    tech_sets = [set(s["techniques"]) for s in serialized]
    shared_materials = sorted(set.intersection(*mat_sets)) if mat_sets else []
    shared_techniques = sorted(set.intersection(*tech_sets)) if tech_sets else []

    return {
        "records": serialized,
        "comparison": {
            "shared_materials": shared_materials,
            "shared_techniques": shared_techniques,
            "regions_represented": sorted({s["region"] for s in serialized}),
            "epistemic_note": (
                "Shared materials or techniques shown here reflect documented attributes in the archive "
                "and do not imply shared historical origin or diffusion without independent cited evidence."
            ),
        },
    }
