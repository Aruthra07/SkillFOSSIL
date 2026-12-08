import base64
import hashlib
import hmac
import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
import pyotp
from fastapi import HTTPException, Request, status

from app.core.config import settings


PBKDF2_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${base64.b64encode(dk).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iter_s, salt, b64_hash = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_s)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        expected = base64.b64encode(dk).decode("ascii")
        return hmac.compare_digest(expected, b64_hash)
    except Exception:
        return False


def create_jwt_token(
    subject: str,
    token_type: str,
    session_id: str,
    role: str,
    expires_delta: timedelta,
) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "sid": session_id,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": secrets.token_hex(12),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def decode_jwt_token(token: str) -> Dict[str, Any]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def verify_totp_code(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code.strip(), valid_window=1)


def get_totp_provisioning_uri(secret: str, email: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="The Living Heritage Archive")


def sign_media_token(asset_id: str, owner_id: str, ttl_seconds: int = 900) -> str:
    exp = int(time.time()) + ttl_seconds
    payload = f"{asset_id}:{owner_id}:{exp}"
    sig = hmac.new(
        settings.MEDIA_SIGNING_SECRET.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    raw = f"{payload}:{sig}".encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def verify_media_token(token: str, expected_asset_id: str) -> Optional[str]:
    try:
        decoded = base64.urlsafe_b64decode(token.encode("ascii")).decode("ascii")
        asset_id, owner_id, exp_s, sig = decoded.split(":", 3)
        if asset_id != expected_asset_id:
            return None
        if int(exp_s) < int(time.time()):
            return None
        payload = f"{asset_id}:{owner_id}:{exp_s}"
        expected_sig = hmac.new(
            settings.MEDIA_SIGNING_SECRET.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        return owner_id
    except Exception:
        return None


class InMemoryRateLimiter:
    """Lightweight sliding-window rate limiter for sensitive endpoints."""

    def __init__(self) -> None:
        self._hits: Dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, limit: int = 60, window_seconds: int = 60) -> None:
        now = time.time()
        cutoff = now - window_seconds
        recent = [t for t in self._hits[key] if t > cutoff]
        if len(recent) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait briefly before retrying.",
            )
        recent.append(now)
        self._hits[key] = recent


rate_limiter = InMemoryRateLimiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
