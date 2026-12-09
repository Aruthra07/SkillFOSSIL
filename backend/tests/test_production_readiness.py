import os
import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect as sa_inspect, text
from sqlalchemy.orm import sessionmaker

from app.core.bootstrap import SYSTEM_CURATOR_EMAIL, bootstrap_admin_user
from app.core.config import (
    _STRING_DEFAULTS,
    Settings,
    _sanitize_database_url,
    enforce_production_secrets,
)
from app.core.database import Base
from app.core.migrate import ALEMBIC_INI_PATH, run_migrations
from app.core.security import verify_password
from app.integrations.ai_service import ai_service
from app.integrations.media_commons import (
    VERIFIED_HERITAGE_IMAGES,
    normalize_image_record,
    normalize_image_url,
)
from app.integrations.vector_store import vector_store
from app.main import app
from app.models.auth import User
from app.models.culture import CulturalRecord
from app.models.gi import GIProduct
from app.models.voyage import RegionalFood
from app.seed.seed_data import seed_archive


def _make_isolated_session():
    tmp = Path(tempfile.mkdtemp(prefix="lha_prod_audit_"))
    url = f"sqlite:///{(tmp / 'audit.db').as_posix()}"
    eng = create_engine(url, connect_args={"check_same_thread": False}, future=True)
    Base.metadata.create_all(bind=eng)
    LocalSession = sessionmaker(autocommit=False, autoflush=False, bind=eng, future=True)
    return eng, LocalSession


def test_postgres_url_normalization():
    assert (
        _sanitize_database_url("postgres://user:pass@dpg-123.oregon-postgres.render.com/skillfossil")
        == "postgresql+psycopg://user:pass@dpg-123.oregon-postgres.render.com/skillfossil"
    )
    assert (
        _sanitize_database_url("postgresql://user:pass@host:5432/db?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/db?sslmode=require"
    )
    assert _sanitize_database_url("") .startswith("sqlite:///")


def test_production_secrets_never_use_hardcoded_defaults():
    cfg = Settings(
        APP_ENV="production",
        SECRET_KEY=_STRING_DEFAULTS["SECRET_KEY"],
        MEDIA_SIGNING_SECRET="change-this-to-another-long-random-hex-secret",
        DATABASE_URL="sqlite:///:memory:",
    )
    enforce_production_secrets(cfg)
    assert cfg.is_production is True
    assert cfg.SECRET_KEY != _STRING_DEFAULTS["SECRET_KEY"]
    assert cfg.MEDIA_SIGNING_SECRET != "change-this-to-another-long-random-hex-secret"
    assert len(cfg.SECRET_KEY) >= 64
    assert len(cfg.MEDIA_SIGNING_SECRET) >= 64


def test_production_seeding_omits_demo_accounts_and_seeds_public_archive():
    eng, LocalSession = _make_isolated_session()
    with LocalSession() as db:
        seed_archive(db, is_production=True)

        demo_emails = [
            "admin@heritage.example.org",
            "reviewer@heritage.example.org",
            "keeper@heritage.example.org",
            "explorer@heritage.example.org",
        ]
        found_demos = db.query(User).filter(User.email.in_(demo_emails)).all()
        assert found_demos == []

        curator = db.query(User).filter(User.email == SYSTEM_CURATOR_EMAIL).first()
        assert curator is not None
        assert curator.is_active is False

        # Public demonstration archive data and GI catalog still seed cleanly
        assert db.query(CulturalRecord).count() >= 4
        assert db.query(GIProduct).count() >= 70
        assert db.query(RegionalFood).count() >= 15

        # Ensure every seeded GI verification_status fits schema length for PostgreSQL
        max_len = sa_inspect(eng).get_columns("gi_products")
        ver_col = next(c for c in max_len if c["name"] == "verification_status")
        schema_len = getattr(ver_col["type"], "length", 120) or 120
        for gp in db.query(GIProduct).all():
            assert len(gp.verification_status) <= schema_len
    eng.dispose()


def test_development_seeding_preserves_demo_accounts(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@heritage.example.org", "password": "ArchiveAdmin!2026"},
    )
    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "admin"


def test_bootstrap_admin_is_safe_and_one_time():
    eng, LocalSession = _make_isolated_session()
    with LocalSession() as db:
        seed_archive(db, is_production=True)

        # Weak passwords (<12 chars) are rejected safely
        weak = bootstrap_admin_user(db, email="chief@example.org", password="short")
        assert weak["status"] == "skipped"
        assert weak["reason"] == "password_too_short"

        # Valid first bootstrap succeeds
        created = bootstrap_admin_user(
            db,
            email="chief@example.org",
            password="InitialProdPassword!2026",
            display_name="Archive Director",
        )
        assert created["status"] == "created"
        admin = db.query(User).filter(User.email == "chief@example.org").first()
        assert admin is not None
        assert admin.role == "admin"
        assert admin.is_active is True
        assert verify_password("InitialProdPassword!2026", admin.password_hash)

        # Subsequent bootstrap attempt MUST NEVER overwrite existing admin password or add another
        second = bootstrap_admin_user(
            db,
            email="chief@example.org",
            password="AttemptedResetPassword!999",
        )
        assert second["status"] == "skipped"
        assert second["reason"] == "active_admin_already_exists"
        db.refresh(admin)
        assert verify_password("InitialProdPassword!2026", admin.password_hash)
        assert not verify_password("AttemptedResetPassword!999", admin.password_hash)
    eng.dispose()


def test_repeated_seeding_idempotent_and_preserves_curator_edits():
    eng, LocalSession = _make_isolated_session()
    with LocalSession() as db:
        seed_archive(db, is_production=True)
        c1 = db.query(CulturalRecord).count()
        g1 = db.query(GIProduct).count()
        f1 = db.query(RegionalFood).count()

        gp = db.query(GIProduct).filter(GIProduct.slug == "kancheepuram-silk").first()
        gp.description = "Curator edited GI heritage description."
        db.commit()

        # Re-run seeding repeatedly
        seed_archive(db, is_production=True)
        seed_archive(db, is_production=True)

        assert db.query(CulturalRecord).count() == c1
        assert db.query(GIProduct).count() == g1
        assert db.query(RegionalFood).count() == f1

        db.refresh(gp)
        assert gp.description == "Curator edited GI heritage description."
    eng.dispose()


def test_missing_optional_ai_and_vector_services_graceful_fallback():
    status = vector_store.status_info()
    assert status["provider"] in ("qdrant", "sqlalchemy_semantic_index")
    ai_st = ai_service.service_status()
    assert "model" in ai_st
    emb = ai_service.generate_embedding("Thanjavur Chola bronze sculpture")
    assert isinstance(emb, list) and len(emb) > 0


def test_cors_allows_vercel_frontend_origin_and_rbac_enforced(client):
    pre = client.options(
        "/api/v1/discovery/hall",
        headers={
            "Origin": "https://skill-fossil.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert pre.status_code in (200, 204)
    assert pre.headers.get("access-control-allow-origin") == "https://skill-fossil.vercel.app"

    # Explorer must not access admin overview; admin can
    exp = client.post(
        "/api/v1/auth/login",
        json={"email": "explorer@heritage.example.org", "password": "ArchiveExplorer!2026"},
    ).json()
    denied = client.get(
        "/api/v1/admin/overview",
        headers={"Authorization": f"Bearer {exp['access_token']}"},
    )
    assert denied.status_code == 403

    adm = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@heritage.example.org", "password": "ArchiveAdmin!2026"},
    ).json()
    allowed = client.get(
        "/api/v1/admin/overview",
        headers={"Authorization": f"Bearer {adm['access_token']}"},
    )
    assert allowed.status_code == 200


def test_alembic_upgrades_pre_alembic_67a8b5b_schema_and_uthukuli_vennai():
    tmp = Path(tempfile.mkdtemp(prefix="lha_migrate_audit_"))
    eng = create_engine(
        f"sqlite:///{(tmp / 'legacy67a8b5b.db').as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    cfg = Config(str(ALEMBIC_INI_PATH))
    cfg.attributes["engine"] = eng
    cfg.attributes["skip_logging_config"] = True

    # Simulate commit 67a8b5b: schema at 403441fdf9cf (verification_status VARCHAR(48)),
    # partial GI record present, and alembic_version absent (from Base.metadata.create_all).
    command.upgrade(cfg, "403441fdf9cf")
    LegacySession = sessionmaker(autocommit=False, autoflush=False, bind=eng, future=True)
    with LegacySession() as db:
        db.add(
            GIProduct(
                slug="kancheepuram-silk",
                name="Kancheepuram Silk",
                category="Handloom and textiles",
                state="Tamil Nadu",
                district="Kanchipuram",
                geographical_region="Kanchipuram, Tamil Nadu",
                description="Pre-existing registry row before migration.",
                verification_status="Verified Official Registry Record",
            )
        )
        db.commit()

    with eng.begin() as conn:
        conn.execute(text("DROP TABLE alembic_version"))

    # Running our idempotent migration runner must stamp 403441fdf9cf, alter to VARCHAR(120),
    # preserve existing rows, and allow uthukuli-vennai (56 chars) to seed cleanly.
    rev = run_migrations(db_engine=eng)
    assert rev == "5d7c9e2a1b3f"

    cols = {c["name"]: c for c in sa_inspect(eng).get_columns("gi_products")}
    assert cols["verification_status"]["type"].length == 120

    with LegacySession() as db:
        seed_archive(db, is_production=True)
        existing_kanchi = db.query(GIProduct).filter(GIProduct.slug == "kancheepuram-silk").all()
        assert len(existing_kanchi) == 1
        assert existing_kanchi[0].description == "Pre-existing registry row before migration."

        uthukuli = db.query(GIProduct).filter(GIProduct.slug == "uthukuli-vennai").first()
        assert uthukuli is not None
        assert uthukuli.name == "Uthukuli Vennai (Uthukuli Butter & Ghee)"
        assert uthukuli.verification_status == "Application Filed — Pending Examination (Not Registered)"
    eng.dispose()


def test_public_image_urls_use_upload_wikimedia_and_no_local_paths():
    for key, rec in VERIFIED_HERITAGE_IMAGES.items():
        url = rec.get("image_url", "")
        assert url.startswith("https://"), f"{key} must use https: {url}"
        assert "thumb.wikimedia.org" not in url, f"{key} must not use thumb.wikimedia.org"
        assert "localhost" not in url and "127.0.0.1" not in url
        assert "file://" not in url and "blob:" not in url
        assert rec.get("license"), f"{key} missing license"
        assert rec.get("source_page_url"), f"{key} missing source_page_url"

    upgraded = normalize_image_url(
        "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/13/Original_pattu_saree_trademark.jpg/960px-Original_pattu_saree_trademark.jpg"
    )
    assert upgraded.startswith("https://upload.wikimedia.org/")

    norm_rec = normalize_image_record(
        {
            "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/b/Test.jpg",
            "creator": "Archivist",
            "license": "CC BY-SA 4.0",
        }
    )
    assert norm_rec["image_url"] == "https://upload.wikimedia.org/wikipedia/commons/thumb/a/b/Test.jpg"
    assert norm_rec["creator"] == "Archivist"
    assert norm_rec["license"] == "CC BY-SA 4.0"


def test_rss_sync_skips_duplicate_canonical_urls_without_degrading_source(monkeypatch):
    from app.integrations import rss_service as rss_mod
    from app.models.editorial import RSSArticle, RSSSource

    eng, LocalSession = _make_isolated_session()
    sample_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>Test Heritage Feed</title>
      <item><title>Duplicate Story A</title><link>https://example.org/story-1</link><description>First summary</description></item>
      <item><title>Duplicate Story B</title><link>https://example.org/story-1</link><description>Same canonical URL</description></item>
      <item><title>Fresh Story C</title><link>https://example.org/story-2</link><description>Second unique story</description></item>
    </channel></rss>"""

    monkeypatch.setattr(
        rss_mod,
        "_fetch_single_feed",
        lambda sid, url: (sid, sample_xml, None),
    )

    with LocalSession() as db:
        src = RSSSource(
            name="Test Archive Journal",
            category="Archaeology",
            feed_url="https://example.org/rss.xml",
            site_url="https://example.org/",
            is_active=True,
        )
        db.add(src)
        db.commit()

        # Pre-seed duplicate canonical_url with different fingerprint to exercise IntegrityError SAVEPOINT
        db.add(
            RSSArticle(
                rss_source_id=src.id,
                canonical_url="https://example.org/story-1",
                content_fingerprint="different-fingerprint-001",
                title="Duplicate Story A",
                excerpt="Existing summary",
                category="Archaeology",
            )
        )
        db.commit()

        res = rss_mod.rss_service.sync_all_sources(db)
        assert res["added_total"] == 1
        assert res["sources"][0]["status"] == "success"
        db.refresh(src)
        assert src.reliability_status == "Active"
        assert src.last_error == ""
        assert db.query(RSSArticle).count() == 2
    eng.dispose()
