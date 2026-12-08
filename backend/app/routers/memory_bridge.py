import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import get_current_user, get_optional_current_user
from app.integrations.ai_service import ai_service, tokenize
from app.integrations.vector_store import vector_store
from app.models.auth import User
from app.models.memory_bridge import Interview, InterviewSegment, KnowledgeKeeper
from app.models.provenance import ConsentRecord


router = APIRouter(prefix="/memory-bridge", tags=["MemoryBridge"])

INTERVIEW_CATEGORIES = [
    "Childhood",
    "Family history",
    "Community history",
    "Education",
    "Traditional practices",
    "Work and craftsmanship",
    "Personal experiences",
    "Historical events witnessed",
    "Regional culture",
    "Life lessons",
    "Specialised expertise",
]

LEGACY_GROUPS = [
    "Grandparents",
    "Teachers",
    "Artisans",
    "Elders",
    "Community historians",
    "Retired professionals",
    "Traditional practitioners",
]


class KeeperCreateRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=160)
    biography: str = ""
    knowledge_areas: List[str] = []
    languages: List[str] = ["English"]
    region: str = ""
    region_consent: bool = False
    legacy_group: str = "Elders"
    visibility: str = "private"
    allow_recording: bool = True
    allow_transcription: bool = True
    allow_ai_processing: bool = True
    allow_public_publication: bool = False
    cultural_restriction_note: str = ""


class InterviewCreateRequest(BaseModel):
    keeper_id: str
    title: str = Field(min_length=3, max_length=220)
    category: str
    language: str = "English"
    interviewer_notes: str = ""
    visibility: str = "private"
    allow_recording: bool = True
    allow_transcription: bool = True
    allow_ai_processing: bool = False
    allow_public_publication: bool = False


class SegmentAddRequest(BaseModel):
    prompt_question: str
    response_text: str = Field(min_length=2)
    start_sec: float = 0.0
    end_sec: float = 30.0
    topics: List[str] = []


class AskKeeperRequest(BaseModel):
    question: str = Field(min_length=3)


def _serialize_keeper(k: KnowledgeKeeper, db: Session) -> dict:
    consent = db.query(ConsentRecord).filter(ConsentRecord.id == k.consent_id).first() if k.consent_id else None
    interviews = db.query(Interview).filter(Interview.keeper_id == k.id).all()
    return {
        "id": k.id,
        "display_name": k.display_name,
        "biography": k.biography,
        "knowledge_areas": json.loads(k.knowledge_areas_json or "[]"),
        "languages": json.loads(k.languages_json or '["English"]'),
        "region": k.region if k.region_consent else "Region withheld by contributor preference",
        "region_consent": k.region_consent,
        "legacy_group": k.legacy_group,
        "visibility": k.visibility,
        "is_demonstration": k.is_demonstration,
        "interview_count": len(interviews),
        "consent": (
            {
                "id": consent.id,
                "allow_recording": consent.allow_recording,
                "allow_transcription": consent.allow_transcription,
                "allow_ai_processing": consent.allow_ai_processing,
                "allow_public_publication": consent.allow_public_publication,
                "cultural_restriction_note": consent.cultural_restriction_note,
                "withdrawn_at": consent.withdrawn_at,
            }
            if consent
            else None
        ),
        "created_at": k.created_at,
    }


def _serialize_interview(iv: Interview, db: Session) -> dict:
    segments = (
        db.query(InterviewSegment)
        .filter(InterviewSegment.interview_id == iv.id)
        .order_by(InterviewSegment.segment_order.asc())
        .all()
    )
    consent = db.query(ConsentRecord).filter(ConsentRecord.id == iv.consent_id).first() if iv.consent_id else None
    return {
        "id": iv.id,
        "keeper_id": iv.keeper_id,
        "title": iv.title,
        "category": iv.category,
        "language": iv.language,
        "status": iv.status,
        "visibility": iv.visibility,
        "recorded_at": iv.recorded_at,
        "interviewer_notes": iv.interviewer_notes,
        "ai_summary": iv.ai_summary,
        "extracted_knowledge": json.loads(iv.extracted_knowledge_json or "{}"),
        "is_demonstration": iv.is_demonstration,
        "consent": (
            {
                "id": consent.id,
                "allow_recording": consent.allow_recording,
                "allow_transcription": consent.allow_transcription,
                "allow_ai_processing": consent.allow_ai_processing,
                "allow_public_publication": consent.allow_public_publication,
            }
            if consent
            else None
        ),
        "segments": [
            {
                "id": s.id,
                "segment_order": s.segment_order,
                "prompt_question": s.prompt_question,
                "response_text": s.response_text,
                "start_sec": s.start_sec,
                "end_sec": s.end_sec,
                "topics": json.loads(s.topics_json or "[]"),
            }
            for s in segments
        ],
        "created_at": iv.created_at,
    }


@router.get("/taxonomy")
def get_interview_taxonomy():
    return {"categories": INTERVIEW_CATEGORIES, "legacy_groups": LEGACY_GROUPS}


@router.get("/keepers")
def list_keepers(
    legacy_group: Optional[str] = None,
    q: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(KnowledgeKeeper)
    if current_user:
        query = query.filter((KnowledgeKeeper.visibility == "public") | (KnowledgeKeeper.user_id == current_user.id))
    else:
        query = query.filter(KnowledgeKeeper.visibility == "public")
    if legacy_group:
        query = query.filter(KnowledgeKeeper.legacy_group == legacy_group)
    if q:
        query = query.filter(KnowledgeKeeper.display_name.ilike(f"%{q}%") | KnowledgeKeeper.biography.ilike(f"%{q}%"))
    rows = query.order_by(KnowledgeKeeper.created_at.desc()).all()
    return {"items": [_serialize_keeper(k, db) for k in rows]}


@router.post("/keepers", status_code=status.HTTP_201_CREATED)
def create_keeper(
    payload: KeeperCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consent = ConsentRecord(
        user_id=current_user.id,
        subject_type="knowledge_keeper",
        subject_id="pending",
        allow_recording=payload.allow_recording,
        allow_transcription=payload.allow_transcription,
        allow_ai_processing=payload.allow_ai_processing,
        allow_public_publication=payload.allow_public_publication,
        allow_research_citation=payload.allow_public_publication,
        allow_model_training=False,
        cultural_restriction_note=payload.cultural_restriction_note,
    )
    db.add(consent)
    db.flush()

    effective_visibility = "public" if (payload.visibility == "public" and payload.allow_public_publication) else "private"
    keeper = KnowledgeKeeper(
        user_id=current_user.id,
        display_name=payload.display_name.strip(),
        biography=payload.biography,
        knowledge_areas_json=json.dumps(payload.knowledge_areas),
        languages_json=json.dumps(payload.languages),
        region=payload.region,
        region_consent=payload.region_consent,
        legacy_group=payload.legacy_group,
        visibility=effective_visibility,
        consent_id=consent.id,
    )
    db.add(keeper)
    db.flush()
    consent.subject_id = keeper.id
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="knowledge_keeper.created",
        entity_type="knowledge_keeper",
        entity_id=keeper.id,
        summary=f"Created Knowledge Keeper profile '{keeper.display_name}'",
        consent_changed=True,
    )
    db.commit()
    db.refresh(keeper)
    return _serialize_keeper(keeper, db)


@router.get("/keepers/{keeper_id}")
def get_keeper_detail(
    keeper_id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    keeper = db.query(KnowledgeKeeper).filter(KnowledgeKeeper.id == keeper_id).first()
    if not keeper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge Keeper not found.")
    if keeper.visibility != "public" and (not current_user or keeper.user_id != current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access restricted by contributor consent.")

    iv_q = db.query(Interview).filter(Interview.keeper_id == keeper.id)
    if not current_user or keeper.user_id != current_user.id:
        iv_q = iv_q.filter(Interview.visibility == "public", Interview.status.in_(["Approved", "Published"]))
    interviews = iv_q.order_by(Interview.created_at.desc()).all()
    return {
        "keeper": _serialize_keeper(keeper, db),
        "interviews": [_serialize_interview(iv, db) for iv in interviews],
    }


@router.post("/interviews", status_code=status.HTTP_201_CREATED)
def create_interview(
    payload: InterviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    keeper = db.query(KnowledgeKeeper).filter(KnowledgeKeeper.id == payload.keeper_id).first()
    if not keeper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge Keeper not found.")
    if keeper.user_id and keeper.user_id != current_user.id and current_user.role not in ("reviewer", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to create interviews for this keeper.")

    consent = ConsentRecord(
        user_id=current_user.id,
        subject_type="interview",
        subject_id="pending",
        allow_recording=payload.allow_recording,
        allow_transcription=payload.allow_transcription,
        allow_ai_processing=payload.allow_ai_processing,
        allow_public_publication=payload.allow_public_publication,
        allow_research_citation=payload.allow_public_publication,
        allow_model_training=False,
    )
    db.add(consent)
    db.flush()

    iv = Interview(
        keeper_id=keeper.id,
        interviewer_id=current_user.id,
        title=payload.title.strip(),
        category=payload.category,
        language=payload.language,
        status="Draft",
        visibility="public" if (payload.visibility == "public" and payload.allow_public_publication) else "private",
        interviewer_notes=payload.interviewer_notes,
        consent_id=consent.id,
    )
    db.add(iv)
    db.flush()
    consent.subject_id = iv.id
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="interview.created",
        entity_type="interview",
        entity_id=iv.id,
        summary=f"Started guided interview '{iv.title}'",
        consent_changed=True,
    )
    db.commit()
    db.refresh(iv)
    return _serialize_interview(iv, db)


@router.post("/interviews/{interview_id}/segments")
def add_interview_segment(
    interview_id: str,
    payload: SegmentAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    iv = db.query(Interview).filter(Interview.id == interview_id).first()
    if not iv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    if iv.interviewer_id != current_user.id and current_user.role not in ("reviewer", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to modify this interview.")

    existing_count = db.query(InterviewSegment).filter(InterviewSegment.interview_id == iv.id).count()
    seg = InterviewSegment(
        interview_id=iv.id,
        segment_order=existing_count + 1,
        prompt_question=payload.prompt_question,
        response_text=payload.response_text,
        start_sec=payload.start_sec,
        end_sec=payload.end_sec,
        topics_json=json.dumps(payload.topics),
    )
    db.add(seg)
    iv.status = "Recorded"
    vector_store.index_chunk(
        db,
        module="memory_bridge",
        ref_id=iv.id,
        text=f"{payload.prompt_question} {payload.response_text}",
        visibility=iv.visibility,
        owner_id=current_user.id,
        timestamp_sec=payload.start_sec,
        metadata={"keeper_id": iv.keeper_id, "interview_title": iv.title},
    )
    db.commit()

    recent = [
        s.response_text
        for s in db.query(InterviewSegment).filter(InterviewSegment.interview_id == iv.id).all()
    ]
    return {
        "interview": _serialize_interview(iv, db),
        "suggested_followups": ai_service.suggest_followup_questions(iv.category, recent),
    }


@router.post("/interviews/{interview_id}/extract")
def extract_interview_knowledge(
    interview_id: str,
    publish: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    iv = db.query(Interview).filter(Interview.id == interview_id).first()
    if not iv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    if iv.interviewer_id != current_user.id and current_user.role not in ("reviewer", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    consent = db.query(ConsentRecord).filter(ConsentRecord.id == iv.consent_id).first() if iv.consent_id else None
    if consent and not consent.allow_ai_processing:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="AI processing is disabled by the contributor's consent settings for this interview.",
        )

    keeper = db.query(KnowledgeKeeper).filter(KnowledgeKeeper.id == iv.keeper_id).first()
    segments = (
        db.query(InterviewSegment)
        .filter(InterviewSegment.interview_id == iv.id)
        .order_by(InterviewSegment.segment_order.asc())
        .all()
    )
    extracted = ai_service.extract_interview_knowledge(
        [{"prompt_question": s.prompt_question, "response_text": s.response_text} for s in segments],
        keeper.display_name if keeper else "Knowledge Keeper",
    )
    iv.ai_summary = extracted.get("summary", "")
    iv.extracted_knowledge_json = json.dumps(extracted)
    if publish:
        if consent and not consent.allow_public_publication:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Public publication consent has not been granted for this interview.",
            )
        iv.status = "Published"
        iv.visibility = "public"
        if keeper and keeper.consent_id:
            k_consent = db.query(ConsentRecord).filter(ConsentRecord.id == keeper.consent_id).first()
            if k_consent and k_consent.allow_public_publication:
                keeper.visibility = "public"
    else:
        iv.status = "Transcribed"

    record_audit_event(
        db,
        actor_id=current_user.id,
        action="interview.knowledge_extracted",
        entity_type="interview",
        entity_id=iv.id,
        summary=f"Extracted structured oral-history summary (status={iv.status})",
    )
    db.commit()
    db.refresh(iv)
    return _serialize_interview(iv, db)


@router.post("/keepers/{keeper_id}/ask")
def ask_knowledge_keeper(
    keeper_id: str,
    payload: AskKeeperRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    keeper = db.query(KnowledgeKeeper).filter(KnowledgeKeeper.id == keeper_id).first()
    if not keeper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge Keeper not found.")
    if keeper.visibility != "public" and (not current_user or keeper.user_id != current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Private Knowledge Keeper archive.")

    iv_q = db.query(Interview).filter(Interview.keeper_id == keeper.id)
    if not current_user or keeper.user_id != current_user.id:
        iv_q = iv_q.filter(Interview.visibility == "public", Interview.status.in_(["Approved", "Published"]))
    interviews = iv_q.all()

    q_tokens = set(tokenize(payload.question))
    matched_passages = []
    for iv in interviews:
        segments = db.query(InterviewSegment).filter(InterviewSegment.interview_id == iv.id).all()
        for seg in segments:
            seg_tokens = set(tokenize(f"{seg.prompt_question} {seg.response_text}"))
            overlap = len(q_tokens & seg_tokens)
            if overlap > 0 or payload.question.lower() in seg.response_text.lower():
                matched_passages.append(
                    {
                        "interview_id": iv.id,
                        "interview_title": iv.title,
                        "segment_id": seg.id,
                        "start_sec": seg.start_sec,
                        "end_sec": seg.end_sec,
                        "prompt_question": seg.prompt_question,
                        "text": seg.response_text,
                        "score": overlap,
                    }
                )
    matched_passages.sort(key=lambda p: p["score"], reverse=True)
    return ai_service.answer_from_passages(payload.question, keeper.display_name, matched_passages[:4])
