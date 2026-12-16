import os

# Tests run against a real Postgres (row locking matters for seat holds). The test DB is
# dropped and reseeded: use TEST_DATABASE_URL, or DATABASE_URL only if it names a *test* DB.
_db_url = os.environ.get("TEST_DATABASE_URL")
if not _db_url and "test" in os.environ.get("DATABASE_URL", ""):
    _db_url = os.environ["DATABASE_URL"]  # CI points DATABASE_URL at a throwaway *_test DB
os.environ["DATABASE_URL"] = _db_url or "postgresql+psycopg://app:app@localhost:5432/moviebooking_test"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.seed import seed


@pytest.fixture(scope="session", autouse=True)
def _db():
    seed(reset=True)


@pytest.fixture(autouse=True)
def _mail_outbox(tmp_path, monkeypatch):
    """Ticket emails go to a temp folder in tests, never to a real SMTP server."""
    from app.config import get_settings

    cfg = get_settings()
    monkeypatch.setattr(cfg, "smtp_host", "")
    monkeypatch.setattr(cfg, "mail_outbox_dir", str(tmp_path / "outbox"))
    return tmp_path / "outbox"


@pytest.fixture
def client():
    return TestClient(app)


def headers(uid: str) -> dict:
    return {"X-User-Id": uid}
