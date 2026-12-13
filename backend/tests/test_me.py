from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def test_me_defaults_to_the_library_user():
    response = client.get("/api/me")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Maya Lindqvist"
    assert body["first_name"] == "Maya"
    assert body["role"] == "user"
    assert body["role_label"] == "Library User"
    assert body["can_review"] is False


def test_me_reports_platform_access_from_groups():
    body = client.get("/api/me").json()
    access = {p["key"]: p["has_access"] for p in body["platforms"]}
    assert access == {"copilot": True, "claude": True, "chatgpt": False}
    assert [p["label"] for p in body["platforms"]] == ["M365 Copilot", "Claude", "ChatGPT"]


def test_me_for_curator_and_owner_can_review():
    for user_id, role in [("u2", "curator"), ("u3", "owner")]:
        body = client.get("/api/me", headers={"X-Demo-User": user_id}).json()
        assert body["role"] == role
        assert body["can_review"] is True
        assert all(p["has_access"] for p in body["platforms"])


def test_me_rejects_unknown_user():
    response = client.get("/api/me", headers={"X-Demo-User": "nobody"})
    assert response.status_code == 401


def test_me_refuses_demo_header_when_demo_mode_is_off(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", False)
    response = client.get("/api/me", headers={"X-Demo-User": "u3"})
    assert response.status_code == 401


def test_me_says_only_the_library_owner_can_reset_the_demo():
    assert client.get("/api/me").json()["can_reset_demo"] is False
    assert client.get("/api/me", headers={"X-Demo-User": "u2"}).json()["can_reset_demo"] is False
    assert client.get("/api/me", headers={"X-Demo-User": "u3"}).json()["can_reset_demo"] is True
