import json
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.provenance import AuditLog


def record_audit_event(
    db: Session,
    actor_id: Optional[str],
    action: str,
    entity_type: str,
    entity_id: str,
    summary: str,
    before_state: Optional[Dict[str, Any]] = None,
    after_state: Optional[Dict[str, Any]] = None,
    source_id: Optional[str] = None,
    consent_changed: bool = False,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        before_json=json.dumps(before_state, default=str) if before_state is not None else None,
        after_json=json.dumps(after_state, default=str) if after_state is not None else None,
        source_id=source_id,
        consent_changed=consent_changed,
    )
    db.add(entry)
    return entry
