"""Safe one-time administrator bootstrap for production deployments.

Supports both:
1. One-time environment-variable bootstrap on startup (`BOOTSTRAP_ADMIN_EMAIL`
   and `BOOTSTRAP_ADMIN_PASSWORD`, plus optional `BOOTSTRAP_ADMIN_NAME`).
2. Secure interactive / explicit CLI provisioning:
   `python -m app.core.bootstrap --email admin@example.org`
"""

from __future__ import annotations

import argparse
import getpass
import json
import logging
import os
import secrets
import sys
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.audit import record_audit_event
from app.core.rbac import ROLE_PERMISSIONS, RoleName
from app.core.security import hash_password
from app.models.auth import Permission, Profile, Role, User

logger = logging.getLogger("skillfossil.bootstrap")

MIN_ADMIN_PASSWORD_LENGTH = 12
SYSTEM_CURATOR_EMAIL = "archival-curator@system.local"


def ensure_roles_and_permissions(db: Session) -> None:
    """Idempotently ensure RBAC role and permission reference rows exist."""
    existing_roles = {r.name for r in db.query(Role).all()}
    for role_enum in RoleName:
        if role_enum.value not in existing_roles:
            db.add(Role(name=role_enum.value, description=f"Archive role: {role_enum.value}"))

    existing_perms = {p.code for p in db.query(Permission).all()}
    all_perms = sorted({p for perms in ROLE_PERMISSIONS.values() for p in perms if p != "*"})
    for p_code in all_perms:
        if p_code not in existing_perms:
            db.add(Permission(code=p_code, description=f"Permission {p_code}"))

    db.flush()


def ensure_system_provenance_curator(db: Session) -> User:
    """Return a non-loginable system provenance account for public archive seed ownership.

    Seeded public reference records (Sources, CulturalRecords, Trails, Interviews,
    Collections) require contributor/created_by foreign keys. In production this
    system account owns public demonstration data without exposing any usable demo
    login credentials.
    """
    existing = db.query(User).filter(User.email == SYSTEM_CURATOR_EMAIL).first()
    if existing:
        if existing.is_active:
            existing.is_active = False
            db.flush()
        return existing

    # Prefer an existing real/dev user if one was already created in non-system setups
    unguesseable_pw = secrets.token_urlsafe(48)
    curator = User(
        email=SYSTEM_CURATOR_EMAIL,
        password_hash=hash_password(unguesseable_pw),
        role=RoleName.ADMIN.value,
        is_verified=True,
        is_active=False,
        auth_provider="system",
    )
    db.add(curator)
    db.flush()
    db.add(
        Profile(
            user_id=curator.id,
            display_name="Living Heritage Archival Curators",
            preferred_language="en",
            interests_json=json.dumps(["Handloom and textiles", "Traditional architecture", "Oral history"]),
            preferred_categories_json=json.dumps(["CultureGraph", "SkillFossil", "HeritageAR"]),
            onboarding_path="contribute",
            onboarding_completed=True,
            region="South India",
            attribution_preference="institutional",
        )
    )
    db.flush()
    return curator


def bootstrap_admin_user(
    db: Session,
    email: Optional[str] = None,
    password: Optional[str] = None,
    display_name: Optional[str] = None,
    *,
    allow_additional: bool = False,
) -> Dict[str, Any]:
    """Create the initial administrator once, without ever modifying existing admins.

    Returns a non-sensitive status dict describing whether creation succeeded or
    why it was skipped. Never logs or returns passwords or database URLs.
    """
    raw_email = (email if email is not None else settings.BOOTSTRAP_ADMIN_EMAIL).strip().lower()
    raw_password = password if password is not None else settings.BOOTSTRAP_ADMIN_PASSWORD
    raw_name = (
        (display_name if display_name is not None else settings.BOOTSTRAP_ADMIN_NAME).strip()
        or "Chief Archivist"
    )

    if not raw_email or not raw_password:
        return {"status": "skipped", "reason": "bootstrap_env_not_configured"}

    if "@" not in raw_email or "." not in raw_email.split("@", 1)[-1]:
        logger.warning("Admin bootstrap skipped: configured email is invalid.")
        return {"status": "skipped", "reason": "invalid_email"}

    if len(raw_password) < MIN_ADMIN_PASSWORD_LENGTH:
        logger.warning(
            "Admin bootstrap skipped: password must be at least %d characters.",
            MIN_ADMIN_PASSWORD_LENGTH,
        )
        return {"status": "skipped", "reason": "password_too_short"}

    ensure_roles_and_permissions(db)

    if not allow_additional:
        existing_active_admin = (
            db.query(User)
            .filter(User.role == RoleName.ADMIN.value, User.is_active.is_(True))
            .first()
        )
        if existing_active_admin:
            return {"status": "skipped", "reason": "active_admin_already_exists"}

    existing_email_user = db.query(User).filter(User.email == raw_email).first()
    if existing_email_user:
        logger.warning("Admin bootstrap skipped: account for configured email already exists.")
        return {"status": "skipped", "reason": "email_already_exists"}

    admin = User(
        email=raw_email,
        password_hash=hash_password(raw_password),
        role=RoleName.ADMIN.value,
        is_verified=True,
        is_active=True,
        auth_provider="local",
    )
    db.add(admin)
    db.flush()

    db.add(
        Profile(
            user_id=admin.id,
            display_name=raw_name,
            preferred_language="en",
            interests_json=json.dumps(["Cultural preservation", "Oral history", "Traditional skills"]),
            preferred_categories_json=json.dumps(["CultureGraph", "SkillFossil", "HeritageAR"]),
            onboarding_path="contribute",
            onboarding_completed=True,
            region="India",
        )
    )

    record_audit_event(
        db,
        actor_id=admin.id,
        action="admin.bootstrapped",
        entity_type="user",
        entity_id=admin.id,
        summary="Administrator provisioned via one-time secure bootstrap",
    )
    db.commit()
    logger.info("Bootstrapped administrator account successfully (user_id=%s).", admin.id)
    return {"status": "created", "user_id": admin.id, "role": admin.role}


def _main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Safely create the first Living Heritage Archive administrator."
    )
    parser.add_argument("--email", help="Administrator email address (defaults to BOOTSTRAP_ADMIN_EMAIL)")
    parser.add_argument(
        "--name",
        default=None,
        help="Administrator display name (defaults to BOOTSTRAP_ADMIN_NAME)",
    )
    parser.add_argument(
        "--from-env",
        action="store_true",
        help="Read email and password from BOOTSTRAP_ADMIN_EMAIL / BOOTSTRAP_ADMIN_PASSWORD",
    )
    parser.add_argument(
        "--allow-additional",
        action="store_true",
        help="Allow creating a new admin even if another active admin already exists",
    )
    args = parser.parse_args(argv)

    email = args.email or os.environ.get("BOOTSTRAP_ADMIN_EMAIL", "")
    password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "") if args.from_env else ""
    if not args.from_env:
        if not email:
            email = input("Administrator email: ").strip()
        pw1 = getpass.getpass("Administrator password (min 12 chars): ")
        pw2 = getpass.getpass("Confirm administrator password: ")
        if pw1 != pw2:
            print("Error: passwords do not match.", file=sys.stderr)
            return 1
        password = pw1

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        result = bootstrap_admin_user(
            db,
            email=email,
            password=password,
            display_name=args.name,
            allow_additional=args.allow_additional,
        )
    print(json.dumps(result))
    return 0 if result["status"] in ("created", "skipped") else 1


if __name__ == "__main__":
    raise SystemExit(_main())
