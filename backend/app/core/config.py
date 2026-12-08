import os
import tempfile
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


def _is_writable_dir(path: Path) -> bool:
    """Verify whether a directory can actually be created and written to (handles read-only /var/task on Vercel)."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _is_serverless_env() -> bool:
    return bool(
        os.environ.get("VERCEL")
        or os.environ.get("VERCEL_ENV")
        or os.environ.get("VERCEL_URL")
        or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
        or str(BASE_DIR).startswith("/var/task")
    )


def _resolve_data_dir() -> Path:
    local_data = BASE_DIR / "data"
    if not _is_serverless_env() and _is_writable_dir(local_data):
        return local_data
    tmp_data = Path(tempfile.gettempdir()) / "skillfossil-data"
    tmp_data.mkdir(parents=True, exist_ok=True)
    return tmp_data


DATA_DIR = _resolve_data_dir()
MEDIA_VAULT_DIR = DATA_DIR / "media_vault"
MEDIA_VAULT_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_NAME: str = "The Living Heritage Archive"
    SECRET_KEY: str = "dev-living-heritage-secret-key-change-in-production-92f8a1"
    MEDIA_SIGNING_SECRET: str = "dev-media-signing-secret-change-in-production-4c19d7"
    FRONTEND_ORIGIN: str = "http://localhost:3000"

    DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'heritage_archive.db').as_posix()}"

    # Optional external integrations
    NEO4J_URI: str = ""
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = ""
    QDRANT_URL: str = ""
    QDRANT_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"
    WHISPER_MODEL: str = "base"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    S3_BUCKET: str = ""
    S3_REGION: str = ""
    S3_ENDPOINT_URL: str = ""

    # Phase 2: Real-world Geo, Travel, Transport & Editorial Integrations
    NOMINATIM_USER_AGENT: str = "TheLivingHeritageArchive/1.0 (https://github.com/living-heritage-archive)"
    OPENROUTESERVICE_API_KEY: str = ""
    MAPTILER_API_KEY: str = ""
    GEOAPIFY_API_KEY: str = ""
    OLA_UTM_SOURCE: str = ""
    OLA_PARTNER_TOKEN: str = ""
    CUMTA_GTFS_URL: str = ""
    SMITHSONIAN_API_KEY: str = ""

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    MAX_UPLOAD_MB: int = 100

    @property
    def cors_origins(self) -> List[str]:
        origins = [o.strip() for o in self.FRONTEND_ORIGIN.split(",") if o.strip()]
        for env_key in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            host = os.environ.get(env_key, "").strip()
            if host:
                origin = host if host.startswith("http") else f"https://{host}"
                if origin not in origins:
                    origins.append(origin)
        for default_origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
            if default_origin not in origins:
                origins.append(default_origin)
        return origins


def _sanitize_database_url(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    if url.startswith("sqlite") and ":memory:" not in url:
        # Guard against env overrides like sqlite:///./data/heritage_archive.db on read-only serverless hosts
        raw_path = url.split("sqlite:///", 1)[-1] if "sqlite:///" in url else ""
        if raw_path:
            target = Path(raw_path)
            if not target.is_absolute():
                target = BASE_DIR / target
            if _is_serverless_env() and not str(target).startswith(tempfile.gettempdir()):
                return f"sqlite:///{(DATA_DIR / 'heritage_archive.db').as_posix()}"
            if not _is_writable_dir(target.parent):
                return f"sqlite:///{(DATA_DIR / 'heritage_archive.db').as_posix()}"
    return url


settings = Settings()
settings.DATABASE_URL = _sanitize_database_url(settings.DATABASE_URL)
