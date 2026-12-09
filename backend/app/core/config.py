
import logging
import os
import secrets
import tempfile
from pathlib import Path
from typing import Any, List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("skillfossil.config")


BASE_DIR = Path(__file__).resolve().parents[2]


def _is_writable_dir(path: Path) -> bool:
    """Check whether a directory can be created and written to."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _is_serverless_env() -> bool:
    """Detect serverless environments such as Vercel."""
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

DEFAULT_SQLITE_URL = (
    f"sqlite:///{(DATA_DIR / 'heritage_archive.db').as_posix()}"
)

_STRING_DEFAULTS = {
    "APP_ENV": "development",
    "APP_NAME": "The Living Heritage Archive",
    "SECRET_KEY": "dev-living-heritage-secret-key-change-in-production-92f8a1",
    "MEDIA_SIGNING_SECRET": "dev-media-signing-secret-change-in-production-4c19d7",
    "FRONTEND_ORIGIN": "http://localhost:3000",
    "DATABASE_URL": DEFAULT_SQLITE_URL,
    "GEMINI_MODEL": "gemini-2.5-flash",
    "GEMINI_EMBEDDING_MODEL": "text-embedding-004",
    "WHISPER_MODEL": "base",
    "NOMINATIM_USER_AGENT": (
        "TheLivingHeritageArchive/1.0 "
        "(https://github.com/Aruthra07/SkillFOSSIL)"
    ),
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = _STRING_DEFAULTS["APP_ENV"]
    APP_NAME: str = _STRING_DEFAULTS["APP_NAME"]
    SECRET_KEY: str = _STRING_DEFAULTS["SECRET_KEY"]
    MEDIA_SIGNING_SECRET: str = _STRING_DEFAULTS["MEDIA_SIGNING_SECRET"]
    FRONTEND_ORIGIN: str = _STRING_DEFAULTS["FRONTEND_ORIGIN"]

    DATABASE_URL: str = DEFAULT_SQLITE_URL

    # Optional external integrations
    NEO4J_URI: str = ""
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = ""
    QDRANT_URL: str = ""
    QDRANT_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = _STRING_DEFAULTS["GEMINI_MODEL"]
    GEMINI_EMBEDDING_MODEL: str = _STRING_DEFAULTS["GEMINI_EMBEDDING_MODEL"]
    WHISPER_MODEL: str = _STRING_DEFAULTS["WHISPER_MODEL"]
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    S3_BUCKET: str = ""
    S3_REGION: str = ""
    S3_ENDPOINT_URL: str = ""

    # Phase 2: Geo, Travel, Transport and Editorial Integrations
    NOMINATIM_USER_AGENT: str = _STRING_DEFAULTS["NOMINATIM_USER_AGENT"]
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

    # Optional one-time production administrator bootstrap
    BOOTSTRAP_ADMIN_EMAIL: str = ""
    BOOTSTRAP_ADMIN_PASSWORD: str = ""
    BOOTSTRAP_ADMIN_NAME: str = "Chief Archivist"

    @field_validator(
        "APP_ENV",
        "APP_NAME",
        "SECRET_KEY",
        "MEDIA_SIGNING_SECRET",
        "FRONTEND_ORIGIN",
        "DATABASE_URL",
        "GEMINI_MODEL",
        "GEMINI_EMBEDDING_MODEL",
        "WHISPER_MODEL",
        "NOMINATIM_USER_AGENT",
        mode="before",
    )
    @classmethod
    def _fallback_empty_strings(cls, v: Any, info: Any) -> str:
        if v is None or (isinstance(v, str) and not v.strip()):
            return _STRING_DEFAULTS.get(info.field_name, "")
        return str(v).strip()

    @field_validator(
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "REFRESH_TOKEN_EXPIRE_DAYS",
        "MAX_UPLOAD_MB",
        mode="before",
    )
    @classmethod
    def _fallback_empty_ints(cls, v: Any, info: Any) -> int:
        defaults = {
            "ACCESS_TOKEN_EXPIRE_MINUTES": 60,
            "REFRESH_TOKEN_EXPIRE_DAYS": 14,
            "MAX_UPLOAD_MB": 100,
        }

        if v is None or (isinstance(v, str) and not v.strip()):
            return defaults[info.field_name]

        try:
            return int(v)
        except (TypeError, ValueError):
            return defaults[info.field_name]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in {"production", "prod"}

    @property
    def cors_origins(self) -> List[str]:
        origins: List[str] = []

        for raw in self.FRONTEND_ORIGIN.split(","):
            cleaned = raw.strip().rstrip("/")
            if cleaned and cleaned not in origins:
                origins.append(cleaned)

        for env_key in (
            "VERCEL_URL",
            "VERCEL_BRANCH_URL",
            "VERCEL_PROJECT_PRODUCTION_URL",
        ):
            host = os.environ.get(env_key, "").strip().rstrip("/")
            if host:
                origin = (
                    host if host.startswith("http")
                    else f"https://{host}"
                )
                if origin not in origins:
                    origins.append(origin)

        for default_origin in (
            "https://skill-fossil-q5i9.vercel.app",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ):
            if default_origin not in origins:
                origins.append(default_origin)

        return origins


def _sanitize_database_url(raw_url: str) -> str:
    url = (raw_url or "").strip()

    if not url:
        return DEFAULT_SQLITE_URL

    # Convert PostgreSQL URLs to the psycopg v3 SQLAlchemy dialect.
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]

    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]

    # Preserve local SQLite support and Vercel's temporary storage handling.
    if url.startswith("sqlite") and ":memory:" not in url:
        raw_path = (
            url.split("sqlite:///", 1)[-1]
            if "sqlite:///" in url
            else ""
        )

        if raw_path:
            target = Path(raw_path)

            if not target.is_absolute():
                target = BASE_DIR / target

            if (
                _is_serverless_env()
                and not str(target).startswith(tempfile.gettempdir())
            ):
                return DEFAULT_SQLITE_URL

            if not _is_writable_dir(target.parent):
                return DEFAULT_SQLITE_URL

    return url


_INSECURE_SECRET_VALUES = {
    _STRING_DEFAULTS["SECRET_KEY"],
    _STRING_DEFAULTS["MEDIA_SIGNING_SECRET"],
    "change-this-to-a-long-random-hex-secret-in-production",
    "change-this-to-another-long-random-hex-secret",
}


def enforce_production_secrets(cfg: Settings) -> None:
    """Prevent hardcoded repository secrets from ever being used in production."""
    if not cfg.is_production:
        return

    if cfg.SECRET_KEY in _INSECURE_SECRET_VALUES or len(cfg.SECRET_KEY.strip()) < 16:
        cfg.SECRET_KEY = secrets.token_hex(32)
        logger.warning(
            "SECRET_KEY was unset or matched a default placeholder in production; "
            "generated an ephemeral runtime key. Set a persistent SECRET_KEY env var on Render."
        )

    if cfg.MEDIA_SIGNING_SECRET in _INSECURE_SECRET_VALUES or len(cfg.MEDIA_SIGNING_SECRET.strip()) < 16:
        cfg.MEDIA_SIGNING_SECRET = secrets.token_hex(32)
        logger.warning(
            "MEDIA_SIGNING_SECRET was unset or matched a default placeholder in production; "
            "generated an ephemeral runtime key. Set a persistent MEDIA_SIGNING_SECRET env var on Render."
        )


settings = Settings()
settings.DATABASE_URL = _sanitize_database_url(settings.DATABASE_URL)
enforce_production_secrets(settings)
