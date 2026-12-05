from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pyotp
import pytest
from fastapi.testclient import TestClient

# Configure isolated test environment before importing app modules
_TEST_DIR = Path(tempfile.mkdtemp(prefix="safevoice_test_"))
os.environ["APP_ENV"] = "local"
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{_TEST_DIR / 'test.db'}"
os.environ["LOCAL_STORAGE_DIR"] = str(_TEST_DIR / "storage")
os.environ["COOKIE_SECURE"] = "false"

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seed.seed_data import (  # noqa: E402
    DEMO_ADMIN_TOTP_SECRET,
    DEMO_INVESTIGATOR_TOTP_SECRET,
    seed_public_content,
    seed_rbac_and_users,
)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_rbac_and_users(db)
        seed_public_content(db)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c


def login_staff(client: TestClient, email: str, password: str, totp_secret: str) -> dict[str, str]:
    with SessionLocal() as db:
        from sqlalchemy import select
        from app.models.identity import User

        u = db.scalar(select(User).where(User.email_norm == email.lower()))
        if u is not None:
            u.last_totp_step = None
            u.failed_login_count = 0
            u.locked_until = None
            db.commit()
    r1 = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r1.status_code == 200, r1.text
    challenge = r1.json()["challenge_token"]
    code = pyotp.TOTP(totp_secret).now()
    r2 = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": challenge, "code": code})
    assert r2.status_code == 200, r2.text
    csrf = r2.json()["csrf_token"]
    return {"X-CSRF-Token": csrf}
