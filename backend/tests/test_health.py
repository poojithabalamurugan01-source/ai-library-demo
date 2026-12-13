from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_the_database_kind_and_counts():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "SQLite (local file)"
    assert body["items"] == 16
    assert body["users"] == 21  # 3 demo roles plus the made-up owners and reviewers


def test_health_never_exposes_connection_details():
    text = client.get("/api/health").text
    assert "://" not in text
    assert "password" not in text.lower()
