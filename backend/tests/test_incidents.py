import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.repositories import store


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "storage_mode", "memory")
    monkeypatch.setattr(store, "_MEMORY", {"incidents": [], "audit": []})
    return TestClient(app)


def test_assessment_history(client):
    result = client.post("/api/incidents", json={
        "title": "Winter shelter", "latitude": 30.32, "longitude": 78.03,
    })
    assert result.status_code == 201
    incident = result.json()
    path = "/api/incidents/" + incident["id"]
    payload = {"assessment_status": "under_review", "note": "Inspect access", "revision": 0}
    assert client.post(path + "/assessments", json=payload).status_code == 201
    assert client.post(path + "/assessments", json=payload).status_code == 409
    payload.update(assessment_status="verified", note="Inspection completed", revision=1)
    assert client.post(path + "/assessments", json=payload).status_code == 201
    record = client.get(path).json()
    assert record["assessment_status"] == "verified"
    assert [event["assessment_status"] for event in record["history"]] == [
        "unassessed", "under_review", "verified"
    ]
    assert len(client.get("/api/audit").json()) == 3
    assert client.get("/api/incidents").json() == [record]


def test_missing_and_invalid(client):
    payload = {"assessment_status": "verified", "note": "Checked", "revision": 0}
    path = "/api/incidents/missing/assessments"
    assert client.post(path, json=payload).status_code == 404
    assert client.post(path, json={**payload, "note": "  "}).status_code == 422
    assert client.post("/api/incidents", json={
        "title": "Outside range", "latitude": 91, "longitude": 78
    }).status_code == 422
