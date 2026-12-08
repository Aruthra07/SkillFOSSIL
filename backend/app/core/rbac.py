from enum import Enum
from typing import Iterable, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_jwt_token


class RoleName(str, Enum):
    VISITOR = "visitor"
    EXPLORER = "explorer"
    CONTRIBUTOR = "contributor"
    KNOWLEDGE_KEEPER = "knowledge_keeper"
    RESEARCHER = "researcher"
    REVIEWER = "reviewer"
    ADMIN = "admin"


ROLE_HIERARCHY = {
    RoleName.VISITOR.value: 0,
    RoleName.EXPLORER.value: 1,
    RoleName.CONTRIBUTOR.value: 2,
    RoleName.KNOWLEDGE_KEEPER.value: 3,
    RoleName.RESEARCHER.value: 4,
    RoleName.REVIEWER.value: 5,
    RoleName.ADMIN.value: 6,
}

ROLE_PERMISSIONS = {
    RoleName.VISITOR.value: {"read:public"},
    RoleName.EXPLORER.value: {"read:public", "manage:own_echo", "manage:own_collections", "bookmark"},
    RoleName.CONTRIBUTOR.value: {
        "read:public",
        "manage:own_echo",
        "manage:own_collections",
        "bookmark",
        "submit:contribution",
        "submit:correction",
    },
    RoleName.KNOWLEDGE_KEEPER.value: {
        "read:public",
        "manage:own_echo",
        "manage:own_collections",
        "bookmark",
        "submit:contribution",
        "submit:correction",
        "manage:interviews",
        "manage:practitioner_profile",
    },
    RoleName.RESEARCHER.value: {
        "read:public",
        "manage:own_echo",
        "manage:own_collections",
        "bookmark",
        "submit:contribution",
        "submit:correction",
        "curate:exhibitions",
        "verify:citations",
    },
    RoleName.REVIEWER.value: {
        "read:public",
        "manage:own_echo",
        "manage:own_collections",
        "bookmark",
        "submit:contribution",
        "submit:correction",
        "curate:exhibitions",
        "verify:citations",
        "review:submissions",
        "moderate:records",
    },
    RoleName.ADMIN.value: {"*"},
}


bearer_scheme = HTTPBearer(auto_error=False)


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from app.models.auth import User, UserSession

    if not credentials or not credentials.credentials:
        return None
    payload = decode_jwt_token(credentials.credentials)
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
    session = (
        db.query(UserSession)
        .filter(UserSession.id == payload.get("sid"), UserSession.is_revoked.is_(False))
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been revoked")
    user = db.query(User).filter(User.id == payload.get("sub"), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive or missing")
    return user


def get_current_user(user=Depends(get_optional_current_user)):
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user


def require_roles(*allowed_roles: str):
    allowed = set(allowed_roles)

    def dependency(user=Depends(get_current_user)):
        if user.role == RoleName.ADMIN.value or user.role in allowed:
            return user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient archive permissions for this action.",
        )

    return dependency


def has_permission(role: str, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role, set())
    return "*" in perms or permission in perms
