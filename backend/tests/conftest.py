import os
import secrets
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-32bytes!"
os.environ["SEED_DEMO_DATA"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role  # noqa: E402
from app.services.core import create_user  # noqa: E402

PASSWORD = f"Aa1!{secrets.token_urlsafe(12)}"


@pytest.fixture(autouse=True)
def _db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        create_user(db, "admin@example.com", "Admin", PASSWORD, Role.admin)
        create_user(db, "doc@example.com", "Doc", PASSWORD, Role.provider)
        create_user(db, "user@example.com", "User", PASSWORD, Role.user)
        db.commit()
    yield


@pytest.fixture
def client():
    return TestClient(app)


def login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client):
    return login(client, "admin@example.com")


@pytest.fixture
def doc(client):
    return login(client, "doc@example.com")


@pytest.fixture
def user(client):
    return login(client, "user@example.com")


PATIENT = {
    "first_name": "Test",
    "last_name": "Synthetic",
    "date_of_birth": "1985-04-12",
    "gender": "female",
    "phone": "555-0100",
    "email": "t@example.com",
    "address": "1 Synthetic St",
    "medical_history": "None",
}


@pytest.fixture
def patient(client, doc):
    r = client.post("/api/patients", json=PATIENT, headers=doc)
    assert r.status_code == 201, r.text
    return r.json()
