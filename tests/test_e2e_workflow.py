"""End-to-end workflow against a running DEFIANT API.

Run the API with SEED_DEMO_DATA=true, then:
    DEMO_PASSWORD=<seed password> BASE_URL=http://localhost:8000 pytest tests/
"""
import io
import os

import httpx
import pytest

BASE = os.getenv("BASE_URL", "http://localhost:8000") + "/api"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "")


def _reachable() -> bool:
    try:
        return httpx.get(f"{BASE}/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


pytestmark = pytest.mark.skipif(not _reachable(), reason="DEFIANT API not running")


def _login(email: str) -> dict:
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": DEMO_PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_clinical_workflow_end_to_end():
    provider = _login("provider@example.com")
    admin = _login("admin@example.com")

    patient = httpx.post(
        f"{BASE}/patients",
        headers=provider,
        json={"first_name": "E2E", "last_name": "Synthetic", "date_of_birth": "1975-03-02", "gender": "other"},
    )
    assert patient.status_code == 201
    pid = patient.json()["id"]

    found = httpx.get(f"{BASE}/patients", headers=provider, params={"q": "E2E"}).json()
    assert any(p["id"] == pid for p in found["items"])

    rec = httpx.post(
        f"{BASE}/patients/{pid}/records",
        headers=provider,
        json={"category": "lab_result", "priority": "critical", "title": "Critical potassium", "content": "K 6.8"},
    ).json()
    up = httpx.post(
        f"{BASE}/records/{rec['id']}/attachments",
        headers=provider,
        files={"file": ("result.pdf", io.BytesIO(b"%PDF-1.4 synthetic"), "application/pdf")},
    )
    assert up.status_code == 201

    dash = httpx.get(f"{BASE}/dashboard", headers=admin).json()
    assert dash["metrics"]["critical_records"] >= 1
    assert any("Critical record" in n["message"] for n in dash["notifications"])

    export = httpx.get(f"{BASE}/reports/export/records", headers=provider, params={"category": "lab_result"})
    assert "Critical potassium" in export.text

    audit = httpx.get(f"{BASE}/audit-logs", headers=admin, params={"action": "report.export"}).json()
    assert audit

    assert httpx.delete(f"{BASE}/patients/{pid}", headers=provider).status_code == 403
    assert httpx.delete(f"{BASE}/patients/{pid}", headers=admin).status_code == 204
    assert httpx.post(f"{BASE}/auth/logout", headers=provider).status_code == 204
    assert httpx.get(f"{BASE}/auth/me", headers=provider).status_code == 401
