"""Idempotent Alembic migration runner safe for fresh and pre-created databases.

Usage:
    python -m app.core.migrate

Handles both:
1. Fresh empty databases (PostgreSQL or SQLite): runs `alembic upgrade head`.
2. Existing databases whose schema was previously created via
   `Base.metadata.create_all()` (such as commit 67a8b5b before Alembic was
   initialized): inspects existing tables/columns, stamps the matching base
   revision into `alembic_version`, and then runs `alembic upgrade head` so
   column alterations (e.g. widening `gi_products.verification_status` from
   VARCHAR(48) to VARCHAR(120)) execute cleanly without data loss.
"""

from __future__ import annotations

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.engine import Engine

from app.core.database import engine as default_engine

logger = logging.getLogger("skillfossil.migrate")

BACKEND_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI_PATH = BACKEND_DIR / "alembic.ini"


def _infer_pre_alembic_revision(db_engine: Engine) -> str:
    """Determine which Alembic revision matches an un-stamped existing schema."""
    inspector = sa_inspect(db_engine)
    tables = set(inspector.get_table_names())

    if "gi_products" in tables:
        gi_cols = {c["name"]: c for c in inspector.get_columns("gi_products")}
        food_cols = (
            {c["name"]: c for c in inspector.get_columns("regional_foods")}
            if "regional_foods" in tables
            else {}
        )
        if "tamil_name" in gi_cols and "translations_json" in food_cols:
            ver_col = gi_cols.get("verification_status", {})
            ver_len = getattr(ver_col.get("type"), "length", None)
            if ver_len is not None and ver_len >= 120:
                return "5d7c9e2a1b3f"
            return "403441fdf9cf"
        if "translations_json" in food_cols:
            return "84a7018d7a58"
        if "regional_foods" in tables:
            return "5e42d6ba52db"
        return "040be12d5fef"

    if "cultural_places" in tables:
        return "040be12d5fef"

    return "e0e2c5a52c14"


def run_migrations(db_engine: Engine | None = None) -> str:
    """Safely stamp pre-Alembic schemas if needed and upgrade to Alembic head."""
    target_engine = db_engine or default_engine
    cfg = Config(str(ALEMBIC_INI_PATH))
    cfg.attributes["engine"] = target_engine
    cfg.attributes["skip_logging_config"] = db_engine is not None

    inspector = sa_inspect(target_engine)
    tables = set(inspector.get_table_names())

    if "alembic_version" not in tables and ("gi_products" in tables or "users" in tables):
        inferred = _infer_pre_alembic_revision(target_engine)
        logger.info(
            "Detected existing schema without alembic_version; stamping base revision %s.",
            inferred,
        )
        command.stamp(cfg, inferred)

    command.upgrade(cfg, "head")

    with target_engine.connect() as conn:
        rev = sa_inspect(conn)
        if "alembic_version" in set(rev.get_table_names()):
            from sqlalchemy import text

            row = conn.execute(text("SELECT version_num FROM alembic_version")).first()
            return str(row[0]) if row else "head"
    return "head"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    final_rev = run_migrations()
    print(f"Alembic schema at revision: {final_rev}")
