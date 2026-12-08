import json
import re
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import RoleName, get_current_user, get_optional_current_user, require_roles
from app.integrations.graph_store import graph_store
from app.integrations.vector_store import vector_store
from app.models.auth import User
from app.models.knowledge import KnowledgeNode, Notification
from app.models.provenance import Source
from app.models.skill_fossil import Practitioner, Skill, SkillDocumentation, TrainingRequest


router = APIRouter(prefix="/skills", tags=["SkillFossil"])

SKILL_CATEGORIES = [
    "Pottery",
    "Handloom weaving",
    "Textile crafts",
    "Woodworking",
    "Metalworking",
    "Traditional architecture",
    "Agricultural practices",
    "Traditional food preparation",
    "Instrument making",
    "Folk arts",
    "Natural material processing",
    "Regional craftsmanship",
    "Industrial maintenance",
    "Manual manufacturing",
    "Specialised practical techniques",
]


class PractitionerCreateRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=160)
    region: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    primary_skill: str
    expertise_summary: str = ""
    years_experience: Optional[int] = None
    tools: List[str] = []
    materials: List[str] = []
    techniques: List[str] = []
    languages: List[str] = ["English"]
    training_available: bool = False
    portfolio_notes: str = ""
    contact_consent: bool = False
    contact_channel: str = "Through Archive Request"


class SkillCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    category: str
    region: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: str = Field(min_length=10)
    tools: List[str] = []
    materials: List[str] = []
    techniques: List[str] = []
    external_decline_evidence: str = ""
    source_id: Optional[str] = None


class DocumentationCreateRequest(BaseModel):
    skill_id: str
    practitioner_id: Optional[str] = None
    title: str = Field(min_length=3, max_length=220)
    preparation_notes: str = ""
    steps: List[dict] = []  # [{step_number, title, instruction}]
    common_mistakes: str = ""
    safety_considerations: str = ""
    regional_variations: str = ""
    learning_requirements: str = ""


class TrainingRequestCreate(BaseModel):
    skill_id: str
    practitioner_id: str
    request_type: str = "apprenticeship_inquiry"
    message: str = Field(min_length=10)


class TrainingRequestDecision(BaseModel):
    status: str  # Accepted, Declined
    practitioner_reply: str = ""


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:140] or "skill"


def _serialize_practitioner(p: Practitioner) -> dict:
    return {
        "id": p.id,
        "display_name": p.display_name,
        "region": p.region,
        "latitude": p.latitude,
        "longitude": p.longitude,
        "primary_skill": p.primary_skill,
        "expertise_summary": p.expertise_summary,
        "years_experience": p.years_experience,
        "tools": json.loads(p.tools_json or "[]"),
        "materials": json.loads(p.materials_json or "[]"),
        "techniques": json.loads(p.techniques_json or "[]"),
        "languages": json.loads(p.languages_json or '["English"]'),
        "training_available": p.training_available,
        "portfolio_notes": p.portfolio_notes,
        "contact_consent": p.contact_consent,
        "contact_channel": p.contact_channel if p.contact_consent else "Mediated via Archive Training Request",
        "is_demonstration": p.is_demonstration,
    }


def _serialize_skill(s: Skill, db: Session) -> dict:
    docs = db.query(SkillDocumentation).filter(SkillDocumentation.skill_id == s.id).all()
    practitioners = (
        db.query(Practitioner)
        .filter(Practitioner.primary_skill.ilike(f"%{s.name.split()[0]}%"), Practitioner.visibility == "public")
        .all()
    )
    source = db.query(Source).filter(Source.id == s.source_id).first() if s.source_id else None
    return {
        "id": s.id,
        "slug": s.slug,
        "name": s.name,
        "category": s.category,
        "region": s.region,
        "latitude": s.latitude,
        "longitude": s.longitude,
        "description": s.description,
        "tools": json.loads(s.tools_json or "[]"),
        "materials": json.loads(s.materials_json or "[]"),
        "techniques": json.loads(s.techniques_json or "[]"),
        "documentation_status": s.documentation_status,
        "documentation_count": len(docs),
        "practitioner_count": len(practitioners),
        "external_decline_evidence": s.external_decline_evidence,
        "verification_status": s.verification_status,
        "is_demonstration": s.is_demonstration,
        "source": (
            {"id": source.id, "title": source.title, "institution": source.institution}
            if source
            else None
        ),
    }


@router.get("/categories")
def skill_categories(db: Session = Depends(get_db)):
    rows = db.query(Skill).filter(Skill.visibility == "public").all()
    counts = {c: 0 for c in SKILL_CATEGORIES}
    for r in rows:
        counts[r.category] = counts.get(r.category, 0) + 1
    return {"categories": [{"name": k, "count": v} for k, v in counts.items()]}


@router.get("")
def list_skills(
    category: Optional[str] = None,
    region: Optional[str] = None,
    material: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Skill).filter(Skill.visibility == "public")
    if category:
        query = query.filter(Skill.category == category)
    if region:
        query = query.filter(Skill.region.ilike(f"%{region}%"))
    if material:
        query = query.filter(Skill.materials_json.ilike(f"%{material}%"))
    if q:
        query = query.filter(
            Skill.name.ilike(f"%{q}%")
            | Skill.description.ilike(f"%{q}%")
            | Skill.techniques_json.ilike(f"%{q}%")
        )
    skills = query.order_by(Skill.created_at.desc()).all()
    return {"items": [_serialize_skill(s, db) for s in skills]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_skill(
    payload: SkillCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slug_base = _slugify(payload.name)
    slug = slug_base
    idx = 1
    while db.query(Skill).filter(Skill.slug == slug).first():
        idx += 1
        slug = f"{slug_base}-{idx}"
    skill = Skill(
        slug=slug,
        name=payload.name.strip(),
        category=payload.category,
        region=payload.region,
        latitude=payload.latitude,
        longitude=payload.longitude,
        description=payload.description,
        tools_json=json.dumps(payload.tools),
        materials_json=json.dumps(payload.materials),
        techniques_json=json.dumps(payload.techniques),
        external_decline_evidence=payload.external_decline_evidence,
        documentation_status="Community Draft",
        verification_status="Community Contribution",
        source_id=payload.source_id,
    )
    db.add(skill)
    db.flush()
    db.add(
        KnowledgeNode(
            node_type="Skill",
            module="skill",
            ref_id=skill.id,
            label=skill.name,
            region=skill.region,
            summary=skill.description[:250],
            visibility="public",
            owner_id=current_user.id,
        )
    )
    vector_store.index_chunk(
        db,
        module="skill",
        ref_id=skill.id,
        text=f"{skill.name}. {skill.category}. {skill.region}. {skill.description} {' '.join(payload.tools)} {' '.join(payload.materials)}",
        visibility="public",
        owner_id=current_user.id,
        metadata={"title": skill.name, "region": skill.region, "category": skill.category},
    )
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="skill.created",
        entity_type="skill",
        entity_id=skill.id,
        summary=f"Created skill '{skill.name}'",
    )
    db.commit()
    db.refresh(skill)
    return _serialize_skill(skill, db)


@router.get("/practitioners")
def list_practitioners(
    region: Optional[str] = None,
    training_only: bool = False,
    db: Session = Depends(get_db),
):
    q = db.query(Practitioner).filter(Practitioner.visibility == "public")
    if region:
        q = q.filter(Practitioner.region.ilike(f"%{region}%"))
    if training_only:
        q = q.filter(Practitioner.training_available.is_(True))
    return {"items": [_serialize_practitioner(p) for p in q.all()]}


@router.post("/practitioners", status_code=status.HTTP_201_CREATED)
def create_practitioner(
    payload: PractitionerCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = Practitioner(
        user_id=current_user.id,
        display_name=payload.display_name.strip(),
        region=payload.region,
        latitude=payload.latitude,
        longitude=payload.longitude,
        primary_skill=payload.primary_skill,
        expertise_summary=payload.expertise_summary,
        years_experience=payload.years_experience,
        tools_json=json.dumps(payload.tools),
        materials_json=json.dumps(payload.materials),
        techniques_json=json.dumps(payload.techniques),
        languages_json=json.dumps(payload.languages),
        training_available=payload.training_available,
        portfolio_notes=payload.portfolio_notes,
        contact_consent=payload.contact_consent,
        contact_channel=payload.contact_channel,
        visibility="public",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return _serialize_practitioner(p)


@router.get("/radar")
def skill_disappearance_radar(db: Session = Depends(get_db)):
    """
    Reports archive coverage indicators separately from independently documented evidence of decline.
    Never claims a craft is disappearing solely from low platform entries.
    """
    skills = db.query(Skill).filter(Skill.visibility == "public").all()
    indicators = []
    for s in skills:
        doc_count = db.query(SkillDocumentation).filter(SkillDocumentation.skill_id == s.id).count()
        practitioners = (
            db.query(Practitioner)
            .filter(Practitioner.primary_skill.ilike(f"%{s.name.split()[0]}%"), Practitioner.visibility == "public")
            .all()
        )
        training_open = sum(1 for p in practitioners if p.training_available)
        archive_flags = []
        if doc_count == 0:
            archive_flags.append("Limited archive documentation")
        if len(practitioners) <= 1:
            archive_flags.append("Few listed practitioners in archive")
        if training_open == 0:
            archive_flags.append("No active training opportunities listed here")

        indicators.append(
            {
                "skill_id": s.id,
                "name": s.name,
                "category": s.category,
                "region": s.region,
                "archive_coverage": {
                    "documentation_entries": doc_count,
                    "listed_practitioners": len(practitioners),
                    "open_training_listings": training_open,
                    "coverage_flags": archive_flags,
                },
                "independent_decline_evidence": (
                    s.external_decline_evidence
                    if s.external_decline_evidence.strip()
                    else "No independent external vitality study linked yet; archive coverage reflects platform records only."
                ),
                "has_external_evidence": bool(s.external_decline_evidence.strip()),
            }
        )
    return {
        "methodology_note": (
            "Archive coverage indicators reflect only records currently deposited in The Living Heritage Archive "
            "and are presented separately from independently published vitality or endangerment evidence."
        ),
        "items": indicators,
    }


@router.get("/map")
def skill_map(db: Session = Depends(get_db)):
    skills = db.query(Skill).filter(Skill.visibility == "public").all()
    markers = [
        {
            "skill_id": s.id,
            "name": s.name,
            "category": s.category,
            "region": s.region,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "documentation_status": s.documentation_status,
        }
        for s in skills
        if s.latitude is not None and s.longitude is not None
    ]
    return {"markers": markers}


@router.get("/training/requests")
def list_training_requests(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    my_practitioners = [p.id for p in db.query(Practitioner).filter(Practitioner.user_id == current_user.id).all()]
    rows = (
        db.query(TrainingRequest)
        .filter(
            (TrainingRequest.learner_id == current_user.id)
            | (TrainingRequest.practitioner_id.in_(my_practitioners) if my_practitioners else False)
        )
        .order_by(TrainingRequest.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "skill_id": r.skill_id,
                "practitioner_id": r.practitioner_id,
                "learner_id": r.learner_id,
                "request_type": r.request_type,
                "message": r.message,
                "status": r.status,
                "practitioner_reply": r.practitioner_reply,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


@router.post("/training/requests", status_code=status.HTTP_201_CREATED)
def create_training_request(
    payload: TrainingRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    practitioner = db.query(Practitioner).filter(Practitioner.id == payload.practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Practitioner not found.")
    req = TrainingRequest(
        skill_id=payload.skill_id,
        practitioner_id=payload.practitioner_id,
        learner_id=current_user.id,
        request_type=payload.request_type,
        message=payload.message,
        status="Pending",
    )
    db.add(req)
    if practitioner.user_id:
        db.add(
            Notification(
                user_id=practitioner.user_id,
                category="skill_transfer",
                title="New Skill Transfer Request",
                message=f"A learner requested guidance ({payload.request_type}) for {practitioner.primary_skill}.",
                link_path="/skills",
            )
        )
    db.commit()
    db.refresh(req)
    return {"id": req.id, "status": req.status}


@router.put("/training/requests/{request_id}")
def decide_training_request(
    request_id: str,
    payload: TrainingRequestDecision,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(TrainingRequest).filter(TrainingRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training request not found.")
    practitioner = db.query(Practitioner).filter(Practitioner.id == req.practitioner_id).first()
    if (not practitioner or practitioner.user_id != current_user.id) and current_user.role != RoleName.ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the listed practitioner can respond.")
    if payload.status not in ("Accepted", "Declined"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be Accepted or Declined.")
    req.status = payload.status
    req.practitioner_reply = payload.practitioner_reply
    db.add(
        Notification(
            user_id=req.learner_id,
            category="skill_transfer",
            title=f"Training Request {payload.status}",
            message=payload.practitioner_reply or f"Your skill-transfer request was {payload.status.lower()}.",
            link_path="/skills",
        )
    )
    db.commit()
    return {"id": req.id, "status": req.status, "practitioner_reply": req.practitioner_reply}


@router.get("/{skill_id}")
def get_skill_detail(skill_id: str, db: Session = Depends(get_db)):
    skill = db.query(Skill).filter(Skill.id == skill_id).first()
    if not skill or skill.visibility != "public":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")
    docs = db.query(SkillDocumentation).filter(SkillDocumentation.skill_id == skill.id).all()
    practitioners = (
        db.query(Practitioner)
        .filter(Practitioner.primary_skill.ilike(f"%{skill.name.split()[0]}%"), Practitioner.visibility == "public")
        .all()
    )
    node = db.query(KnowledgeNode).filter(KnowledgeNode.module == "skill", KnowledgeNode.ref_id == skill.id).first()
    graph = graph_store.get_subgraph(db, center_node_id=node.id, depth=2) if node else {"nodes": [], "edges": []}
    return {
        "skill": _serialize_skill(skill, db),
        "documentations": [
            {
                "id": d.id,
                "title": d.title,
                "preparation_notes": d.preparation_notes,
                "steps": json.loads(d.steps_json or "[]"),
                "common_mistakes": d.common_mistakes,
                "safety_considerations": d.safety_considerations,
                "regional_variations": d.regional_variations,
                "learning_requirements": d.learning_requirements,
                "review_status": d.review_status,
            }
            for d in docs
        ],
        "practitioners": [_serialize_practitioner(p) for p in practitioners],
        "graph": graph,
    }


@router.post("/{skill_id}/documentation", status_code=status.HTTP_201_CREATED)
def add_skill_documentation(
    skill_id: str,
    payload: DocumentationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    skill = db.query(Skill).filter(Skill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")
    doc = SkillDocumentation(
        skill_id=skill.id,
        practitioner_id=payload.practitioner_id,
        author_id=current_user.id,
        title=payload.title,
        preparation_notes=payload.preparation_notes,
        steps_json=json.dumps(payload.steps),
        common_mistakes=payload.common_mistakes,
        safety_considerations=payload.safety_considerations,
        regional_variations=payload.regional_variations,
        learning_requirements=payload.learning_requirements,
        review_status="Published" if current_user.role in ("reviewer", "admin") else "Submitted",
    )
    db.add(doc)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="skill_documentation.created",
        entity_type="skill_documentation",
        entity_id=doc.id,
        summary=f"Documented technique guide '{doc.title}'",
    )
    db.commit()
    return {"id": doc.id, "title": doc.title, "review_status": doc.review_status}
