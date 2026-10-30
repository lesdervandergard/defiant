from conftest import PATIENT

from app.services.reports import _safe


def _populate(client, doc):
    p = client.post("/api/patients", json=PATIENT, headers=doc).json()
    for cat, pr in [("diagnosis", "routine"), ("allergy", "critical"), ("diagnosis", "important")]:
        client.post(
            f"/api/patients/{p['id']}/records",
            json={"category": cat, "priority": pr, "title": f"{cat} title"},
            headers=doc,
        )
    return p


def test_dashboard_metrics(client, doc, user):
    _populate(client, doc)
    d = client.get("/api/dashboard", headers=user).json()
    assert d["metrics"]["total_patients"] == 1
    assert d["metrics"]["total_records"] == 3
    assert d["metrics"]["critical_records"] == 1
    assert d["metrics"]["active_providers"] == 1
    assert len(d["trend"]) == 6 and d["trend"][-1]["count"] == 3
    assert len(d["recent_activity"]) == 3


def test_admin_dashboard_shows_audit_activity(client, admin, doc):
    _populate(client, doc)
    d = client.get("/api/dashboard", headers=admin).json()
    assert any("patient.create" in a["text"] for a in d["recent_activity"])


def test_analytics(client, doc):
    _populate(client, doc)
    a = client.get("/api/reports/analytics?months=3", headers=doc).json()
    assert a["records_by_category"] == {"diagnosis": 2, "allergy": 1}
    assert a["patients_by_gender"] == {"female": 1}
    assert sum(x["count"] for x in a["patients_by_age"]) == 1
    assert len(a["records_trend"]) == 3


def test_csv_exports(client, doc):
    _populate(client, doc)
    r = client.get("/api/reports/export/records?category=diagnosis", headers=doc)
    assert r.headers["content-type"].startswith("text/csv")
    lines = r.text.strip().splitlines()
    assert len(lines) == 3 and lines[0].startswith("id,patient_mrn")
    r = client.get("/api/reports/export/patients?status=active", headers=doc)
    assert "Synthetic" in r.text
    assert client.get("/api/reports/export/records?start=2999-01-01", headers=doc).text.count("\n") == 1


def test_csv_formula_injection_neutralized():
    assert _safe("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert _safe("@cmd") == "'@cmd"
    assert _safe("normal") == "normal"


def test_audit_log_records_sensitive_operations(client, admin, doc, patient):
    client.get(f"/api/patients/{patient['id']}", headers=doc)
    logs = client.get("/api/audit-logs", headers=admin).json()
    actions = {l["action"] for l in logs}
    assert {"auth.login", "patient.create", "patient.view"} <= actions
    only = client.get("/api/audit-logs?action=patient.view", headers=admin).json()
    assert all(l["action"] == "patient.view" for l in only)


def test_security_headers_and_health(client):
    r = client.get("/api/health")
    assert r.json() == {"status": "ok"}
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
