from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import RoleName, require_roles
from app.integrations.ai_service import ai_service
from app.integrations.graph_store import graph_store
from app.integrations.media_processor import media_processor
from app.integrations.storage import storage_service
from app.integrations.vector_store import vector_store
from app.models.auth import User
from app.models.culture import CulturalRecord
from app.models.heritage_ar import HeritageSite
from app.models.knowledge import Contribution, Correction, Notification, Review
from app.models.memory_bridge import Interview
from app.models.provenance import AuditLog, ConsentRecord, Source
from app.models.editorial import DataSyncLog, RSSSource, SourceProvenance
from app.models.skill_fossil import Skill
from app.models.travel import TransportAgency


router = APIRouter(prefix="/admin", tags=["Administration & Governance"])

REVIEW_STATUSES = {
    "Draft",
    "Submitted",
    "Under Review",
    "Needs Correction",
    "Approved",
    "Published",
    "Archived",
}


class RoleUpdateRequest(BaseModel):
    role: str
    is_active: Optional[bool] = None


class ReviewDecisionRequest(BaseModel):
    status: str
    verification_label: str = "Community Contribution"
    notes: str = ""
    source_verified: bool = False
    consent_verified: bool = False


class CorrectionDecisionRequest(BaseModel):
    status: str  # Accepted, Rejected, Under Review
    reviewer_notes: str = ""


class SourceVerifyRequest(BaseModel):
    verification_status: str
    reviewer_notes: str = ""


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    return {
        "counts": {
            "users": db.query(User).count(),
            "cultural_records": db.query(CulturalRecord).count(),
            "skills": db.query(Skill).count(),
            "heritage_sites": db.query(HeritageSite).count(),
            "interviews": db.query(Interview).count(),
            "pending_contributions": db.query(Contribution)
            .filter(Contribution.status.in_(["Submitted", "Under Review"]))
            .count(),
            "open_corrections": db.query(Correction).filter(Correction.status == "Open").count(),
            "sources": db.query(Source).count(),
            "audit_events": db.query(AuditLog).count(),
        },
        "integrations": {
            "ai": ai_service.service_status(),
            "storage": storage_service.status_info(),
            "media": media_processor.capabilities(),
            "graph": graph_store.status_info(),
            "vector": vector_store.status_info(),
        },
    }


@router.get("/users")
def list_users(
    _admin: User = Depends(require_roles(RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {
        "items": [
            {
                "id": u.id,
                "email": u.email,
                "role": u.role,
                "is_active": u.is_active,
                "is_verified": u.is_verified,
                "mfa_enabled": u.mfa_enabled,
                "display_name": u.profile.display_name if u.profile else "",
                "created_at": u.created_at,
            }
            for u in users
        ]
    }


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    admin_user: User = Depends(require_roles(RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    valid_roles = {r.value for r in RoleName}
    if payload.role not in valid_roles:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role name.")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    before = {"role": target.role, "is_active": target.is_active}
    target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active
    record_audit_event(
        db,
        actor_id=admin_user.id,
        action="admin.user_role_updated",
        entity_type="user",
        entity_id=target.id,
        summary=f"Updated user role from {before['role']} to {target.role}",
        before_state=before,
        after_state={"role": target.role, "is_active": target.is_active},
    )
    db.commit()
    return {"id": target.id, "role": target.role, "is_active": target.is_active}


@router.get("/contributions")
def list_all_contributions(
    status_filter: Optional[str] = None,
    _reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    q = db.query(Contribution)
    if status_filter:
        q = q.filter(Contribution.status == status_filter)
    rows = q.order_by(Contribution.created_at.desc()).all()
    return {
        "items": [
            {
                "id": c.id,
                "contributor_id": c.contributor_id,
                "module": c.module,
                "title": c.title,
                "summary": c.summary,
                "payload_json": c.payload_json,
                "status": c.status,
                "verification_label": c.verification_label,
                "attribution_name": c.attribution_name,
                "source_id": c.source_id,
                "consent_id": c.consent_id,
                "created_at": c.created_at,
            }
            for c in rows
        ]
    }


@router.post("/contributions/{contribution_id}/review")
def review_contribution(
    contribution_id: str,
    payload: ReviewDecisionRequest,
    reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    if payload.status not in REVIEW_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported review status.")
    c = db.query(Contribution).filter(Contribution.id == contribution_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contribution not found.")

    before = {"status": c.status, "verification_label": c.verification_label}
    c.status = payload.status
    c.verification_label = payload.verification_label

    rev = Review(
        contribution_id=c.id,
        reviewer_id=reviewer.id,
        decision=payload.status,
        notes=payload.notes,
        source_verified=payload.source_verified,
        consent_verified=payload.consent_verified,
    )
    db.add(rev)
    db.add(
        Notification(
            user_id=c.contributor_id,
            category="review",
            title=f"Contribution Status: {payload.status}",
            message=payload.notes or f"Your contribution '{c.title}' is now {payload.status}.",
            link_path="/contributions",
        )
    )
    record_audit_event(
        db,
        actor_id=reviewer.id,
        action="contribution.reviewed",
        entity_type="contribution",
        entity_id=c.id,
        summary=f"Reviewed '{c.title}' -> {payload.status}",
        before_state=before,
        after_state={"status": c.status, "verification_label": c.verification_label},
        source_id=c.source_id,
    )
    db.commit()
    return {"id": c.id, "status": c.status, "verification_label": c.verification_label}


@router.put("/sources/{source_id}/verify")
def verify_source(
    source_id: str,
    payload: SourceVerifyRequest,
    reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    src = db.query(Source).filter(Source.id == source_id).first()
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    src.verification_status = payload.verification_status
    src.reviewer_notes = payload.reviewer_notes
    record_audit_event(
        db,
        actor_id=reviewer.id,
        action="source.verified",
        entity_type="source",
        entity_id=src.id,
        summary=f"Source '{src.title}' marked {payload.verification_status}",
        source_id=src.id,
    )
    db.commit()
    return {"id": src.id, "verification_status": src.verification_status}


@router.get("/corrections")
def list_corrections(
    _reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    rows = db.query(Correction).order_by(Correction.created_at.desc()).all()
    return {
        "items": [
            {
                "id": r.id,
                "module": r.module,
                "entity_id": r.entity_id,
                "field_name": r.field_name,
                "proposed_value": r.proposed_value,
                "reason": r.reason,
                "source_reference": r.source_reference,
                "status": r.status,
                "reviewer_notes": r.reviewer_notes,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


@router.put("/corrections/{correction_id}")
def resolve_correction(
    correction_id: str,
    payload: CorrectionDecisionRequest,
    reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    corr = db.query(Correction).filter(Correction.id == correction_id).first()
    if not corr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Correction request not found.")
    corr.status = payload.status
    corr.reviewer_notes = payload.reviewer_notes
    corr.reviewed_by = reviewer.id
    record_audit_event(
        db,
        actor_id=reviewer.id,
        action="correction.resolved",
        entity_type=corr.module,
        entity_id=corr.entity_id,
        summary=f"Correction for '{corr.field_name}' marked {payload.status}",
    )
    db.commit()
    return {"id": corr.id, "status": corr.status}


@router.get("/consents")
def list_consents(
    _admin: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    rows = db.query(ConsentRecord).order_by(ConsentRecord.updated_at.desc()).all()
    return {
        "items": [
            {
                "id": c.id,
                "user_id": c.user_id,
                "subject_type": c.subject_type,
                "subject_id": c.subject_id,
                "allow_recording": c.allow_recording,
                "allow_transcription": c.allow_transcription,
                "allow_ai_processing": c.allow_ai_processing,
                "allow_public_publication": c.allow_public_publication,
                "allow_model_training": c.allow_model_training,
                "cultural_restriction_note": c.cultural_restriction_note,
                "withdrawn_at": c.withdrawn_at,
            }
            for c in rows
        ]
    }


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 80,
    _admin: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 200)).all()
    return {
        "items": [
            {
                "id": a.id,
                "actor_id": a.actor_id,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "summary": a.summary,
                "consent_changed": a.consent_changed,
                "source_id": a.source_id,
                "created_at": a.created_at,
            }
            for a in rows
        ]
    }


@router.get("/sources-monitor")
def sources_monitoring_dashboard(
    _admin: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    prov_rows = db.query(SourceProvenance).order_by(SourceProvenance.source_name.asc()).all()
    rss_rows = db.query(RSSSource).order_by(RSSSource.name.asc()).all()
    transit_rows = db.query(TransportAgency).order_by(TransportAgency.city.asc()).all()
    sync_logs = db.query(DataSyncLog).order_by(DataSyncLog.synced_at.desc()).limit(30).all()

    return {
        "provenance_registry": [
            {
                "id": p.id,
                "source_name": p.source_name,
                "source_category": p.source_category,
                "official_url": p.official_url,
                "license_name": p.license_name,
                "reliability_status": p.reliability_status,
                "last_successful_at": p.last_successful_at,
                "last_failed_at": p.last_failed_at,
                "last_error": p.last_error,
            }
            for p in prov_rows
        ],
        "rss_feeds": [
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "reliability_status": r.reliability_status,
                "last_fetched_at": r.last_fetched_at,
                "last_failed_at": r.last_failed_at,
                "last_error": r.last_error,
            }
            for r in rss_rows
        ],
        "transport_feeds": [
            {
                "id": t.id,
                "name": t.name,
                "city": t.city,
                "feed_status": t.feed_status,
                "feed_valid_until": t.feed_valid_until,
                "last_synced_at": t.last_synced_at,
            }
            for t in transit_rows
        ],
        "recent_sync_logs": [
            {
                "id": l.id,
                "source_name": l.source_name,
                "sync_type": l.sync_type,
                "status": l.status,
                "records_processed": l.records_processed,
                "message": l.message,
                "synced_at": l.synced_at,
            }
            for l in sync_logs
        ],
    }
