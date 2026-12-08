import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure isolated temporary SQLite DB and vault before importing app
TMP_DIR = Path(tempfile.mkdtemp(prefix="heritage_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'test.db').as_posix()}"
os.environ["APP_ENV"] = "development"

from app.core import config  # noqa: E402
config.MEDIA_VAULT_DIR = TMP_DIR / "vault"
config.MEDIA_VAULT_DIR.mkdir(parents=True, exist_ok=True)

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed.seed_data import seed_archive  # noqa: E402

TEST_ENGINE = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False}, future=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE, future=True)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestingSessionLocal()
    try:
        seed_archive(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture()
def client():
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()
