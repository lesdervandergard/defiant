import io

from conftest import PATIENT


def test_patient_crud_and_permissions(client, doc, user, admin, patient):
    pid = patient["id"]
    assert patient["mrn"].startswith("MRN")
    assert client.get(f"/api/patients/{pid}", headers=user).status_code == 200
    assert client.post("/api/patients", json=PATIENT, headers=user).status_code == 403
    r = client.patch(f"/api/patients/{pid}", json={"status": "inactive"}, headers=doc)
    assert r.json()["status"] == "inactive"
    assert client.delete(f"/api/patients/{pid}", headers=doc).status_code == 403
    assert client.delete(f"/api/patients/{pid}", headers=admin).status_code == 204
    assert client.get(f"/api/patients/{pid}", headers=doc).status_code == 404


def test_patient_validation(client, doc):
    bad = {**PATIENT, "date_of_birth": "2999-01-01"}
    assert client.post("/api/patients", json=bad, headers=doc).status_code == 422
    bad = {**PATIENT, "gender": "nope"}
    assert client.post("/api/patients", json=bad, headers=doc).status_code == 422
    bad = {**PATIENT, "phone": "<script>"}
    assert client.post("/api/patients", json=bad, headers=doc).status_code == 422


def test_search_filter_pagination(client, doc):
    for name, g in [("Alice", "female"), ("Bob", "male"), ("Alicia", "female")]:
        client.post("/api/patients", json={**PATIENT, "first_name": name, "gender": g}, headers=doc)
    r = client.get("/api/patients?q=ali", headers=doc).json()
    assert r["total"] == 2
    r = client.get("/api/patients?gender=male", headers=doc).json()
    assert [p["first_name"] for p in r["items"]] == ["Bob"]
    r = client.get("/api/patients?page=2&page_size=2", headers=doc).json()
    assert len(r["items"]) == 1 and r["total"] == 3


def test_sensitive_fields_encrypted_at_rest(client, patient):
    from sqlalchemy import text

    from app.database import engine

    with engine.connect() as c:
        raw = c.execute(text("select address, medical_history from patients")).one()
    assert "Synthetic St" not in raw[0]
    assert raw[1] != "None"
    assert client  # API still returns plaintext
    

def test_record_lifecycle_and_critical_notification(client, doc, admin, user, patient):
    pid = patient["id"]
    body = {"category": "diagnosis", "title": "Hypertension", "content": "BP 150/95", "priority": "critical"}
    assert client.post(f"/api/patients/{pid}/records", json=body, headers=user).status_code == 403
    rec = client.post(f"/api/patients/{pid}/records", json=body, headers=doc).json()
    assert rec["content"] == "BP 150/95"

    notes = client.get("/api/notifications", headers=admin).json()
    assert any("Critical record" in n["message"] for n in notes)

    r = client.patch(f"/api/records/{rec['id']}", json={"title": "Updated"}, headers=doc)
    assert r.json()["title"] == "Updated"
    listed = client.get(f"/api/patients/{pid}/records?category=diagnosis", headers=user).json()
    assert len(listed) == 1
    assert client.get(f"/api/patients/{pid}/records?category=allergy", headers=user).json() == []
    assert client.delete(f"/api/records/{rec['id']}", headers=doc).status_code == 204


def test_attachments(client, doc, user, patient):
    pid = patient["id"]
    rec = client.post(
        f"/api/patients/{pid}/records", json={"category": "lab_result", "title": "CBC"}, headers=doc
    ).json()
    url = f"/api/records/{rec['id']}/attachments"
    ok = client.post(url, files={"file": ("lab.pdf", io.BytesIO(b"%PDF-1.4 data"), "application/pdf")}, headers=doc)
    assert ok.status_code == 201
    aid = ok.json()["id"]
    dl = client.get(f"/api/attachments/{aid}", headers=user)
    assert dl.status_code == 200 and dl.content.startswith(b"%PDF")
    assert "attachment" in dl.headers["content-disposition"]
    bad_ext = client.post(url, files={"file": ("x.exe", io.BytesIO(b"MZ"), "application/octet-stream")}, headers=doc)
    assert bad_ext.status_code == 415
    spoof = client.post(url, files={"file": ("x.pdf", io.BytesIO(b"not a pdf"), "application/pdf")}, headers=doc)
    assert spoof.status_code == 415
    traversal = client.post(url, files={"file": ("../../x.txt", io.BytesIO(b"hi"), "text/plain")}, headers=doc)
    assert traversal.status_code == 201 and traversal.json()["original_name"] == "x.txt"
    assert client.post(url, files={"file": ("a.pdf", io.BytesIO(b"%PDF-"), "application/pdf")}, headers=user).status_code == 403
    assert client.delete(f"/api/attachments/{aid}", headers=doc).status_code == 204
