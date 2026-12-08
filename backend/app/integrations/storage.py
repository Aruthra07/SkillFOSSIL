import hashlib
import shutil
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import MEDIA_VAULT_DIR, settings
from app.core.security import sign_media_token


ALLOWED_EXTENSIONS = {
    ".jpg": ("image/jpeg", "image"),
    ".jpeg": ("image/jpeg", "image"),
    ".png": ("image/png", "image"),
    ".webp": ("image/webp", "image"),
    ".mp4": ("video/mp4", "video"),
    ".mov": ("video/quicktime", "video"),
    ".mp3": ("audio/mpeg", "audio"),
    ".wav": ("audio/wav", "audio"),
    ".webm": ("audio/webm", "audio"),
    ".pdf": ("application/pdf", "document"),
    ".docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "document"),
    ".txt": ("text/plain", "document"),
    ".md": ("text/markdown", "document"),
}


class StorageService:
    """Private-by-default local media vault with HMAC-signed expiring URLs (S3-ready boundary)."""

    def validate_and_save(self, file: UploadFile, owner_id: str) -> Tuple[str, str, str, int, str]:
        filename = Path(file.filename or "upload.bin").name
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{ext}'. Supported: {', '.join(sorted(ALLOWED_EXTENSIONS.keys()))}",
            )
        expected_mime, media_kind = ALLOWED_EXTENSIONS[ext]
        owner_dir = MEDIA_VAULT_DIR / owner_id
        owner_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{ext}"
        dest_path = owner_dir / stored_name

        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        sha256 = hashlib.sha256()
        total_bytes = 0
        with dest_path.open("wb") as out:
            while True:
                chunk = file.file.read(1024 * 256)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    out.close()
                    dest_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.",
                    )
                sha256.update(chunk)
                out.write(chunk)

        return str(dest_path), expected_mime, media_kind, total_bytes, sha256.hexdigest()

    def build_signed_url(self, asset_id: str, owner_id: str, ttl_seconds: int = 900) -> str:
        token = sign_media_token(asset_id=asset_id, owner_id=owner_id, ttl_seconds=ttl_seconds)
        return f"/api/v1/echo/media/{asset_id}?token={token}"

    def delete_file(self, stored_path: str) -> None:
        path = Path(stored_path)
        if path.exists() and path.is_file():
            path.unlink()

    def status_info(self) -> dict:
        return {
            "provider": "s3" if settings.S3_BUCKET else "local_private_vault",
            "private_by_default": True,
            "signed_urls_enabled": True,
            "s3_configured": bool(settings.S3_BUCKET),
        }


storage_service = StorageService()
