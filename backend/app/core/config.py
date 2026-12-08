from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


import os

BASE_DIR = Path(__file__).resolve().parents[2]

# Vercel allows temporary writes inside /tmp.
if os.environ.get("VERCEL") == "1":
    DATA_DIR = Path("/tmp/skillfossil-data")
else:
    DATA_DIR = BASE_DIR / "data"

MEDIA_VAULT_DIR = DATA_DIR / "media_vault"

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
        for default_origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
            if default_origin not in origins:
                origins.append(default_origin)
        return origins


settings = Settings()
DATA_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_VAULT_DIR.mkdir(parents=True, exist_ok=True)
