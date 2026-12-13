from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}
OWNER = {"X-Demo-User": "u3"}


def test_library_users_cannot_see_the_queue():
    response = client.get("/api/requests")
    assert response.status_code == 403
    assert "waiting" not in response.json()


def test_curator_and_owner_can_see_the_queue():
    assert client.get("/api/requests", headers=CURATOR).status_code == 200
    assert client.get("/api/requests", headers=OWNER).status_code == 200


def test_queue_splits_waiting_and_decided_and_counts_them():
    body = client.get("/api/requests", headers=CURATOR).json()
    assert [r["id"] for r in body["waiting"]] == ["1", "2"]
    assert [r["id"] for r in body["decided"]] == ["3"]
    assert body["counts"] == {"waiting": 2, "waiting_for_grant": 0, "sent_back": 1}


def test_publish_request_shows_what_a_curator_needs_to_decide():
    body = client.get("/api/requests", headers=CURATOR).json()
    publish = body["waiting"][0]
    assert publish["kind_label"] == "Publish request"
    assert publish["status_label"] == "Waiting"
    assert publish["requested_by"] == "Rafael Dunmore"
    assert publish["needs_owner_signoff"] is True  # uses client data
    assert publish["access_group"] is None
    assert publish["item"]["name"] == "Audit Evidence Collector"
    assert publish["item"]["data_label"] == "Client or personal data"
    assert publish["item"]["connectors"] == "Engagement files library (read only)"


def test_access_request_shows_the_group_to_grant():
    body = client.get("/api/requests", headers=CURATOR).json()
    access = body["waiting"][1]
    assert access["kind_label"] == "Access request"
    assert access["requested_by"] == "Hugo Marchetti"
    assert access["access_group"] == "SG-AI-Copilot-Jira-Plugin"
    assert access["needs_owner_signoff"] is False


def test_decided_request_keeps_who_decided_and_the_note():
    body = client.get("/api/requests", headers=CURATOR).json()
    sent_back = body["decided"][0]
    assert sent_back["status_label"] == "Sent back"
    assert sent_back["decided_by"] == "Tomas Reyes"
    assert sent_back["note"].startswith("Please say where")
    assert sent_back["needs_owner_signoff"] is False  # confidential, not client data


def test_a_new_access_request_joins_the_queue():
    client.post("/api/items/i11/access-requests")  # as the library user
    body = client.get("/api/requests", headers=CURATOR).json()
    assert body["counts"]["waiting"] == 3
    newest = body["waiting"][-1]
    assert newest["requested_by"] == "Maya Lindqvist"
    assert newest["item"]["name"] == "Tax Rule Change Tracker"
    assert newest["access_group"] == "SG-AI-ChatGPT-Users"
