from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}
OWNER = {"X-Demo-User": "u3"}


def decide(request_id, decision, note="", headers=CURATOR):
    return client.post(f"/api/requests/{request_id}/decision", json={"decision": decision, "note": note}, headers=headers)


def test_library_users_cannot_decide():
    response = client.post("/api/requests/1/decision", json={"decision": "approve"})
    assert response.status_code == 403
    # Nothing changed: the listing is still hidden.
    assert client.get("/api/items/i8").status_code == 404


def test_approving_a_publish_request_publishes_the_listing():
    assert "Audit Evidence Collector" not in [i["name"] for i in client.get("/api/items").json()["items"]]

    response = decide("1", "approve", "Looks good")
    assert response.status_code == 200
    queue = response.json()
    assert [r["id"] for r in queue["waiting"]] == ["2"]
    decided = next(r for r in queue["decided"] if r["id"] == "1")
    assert decided["status_label"] == "Approved and published"
    assert decided["decided_by"] == "Tomas Reyes"
    assert decided["note"] == "Looks good"

    # The library user can now find and open it, and it is marked new.
    listing = client.get("/api/items").json()
    collector = next(i for i in listing["items"] if i["name"] == "Audit Evidence Collector")
    assert {"key": "new", "label": "New"} in collector["tags"]
    assert client.get("/api/items/i8").json()["status"] == "approved"


def test_sending_back_a_publish_request_keeps_the_listing_hidden():
    response = decide("1", "send_back", "Say which engagement files it reads")
    assert response.status_code == 200
    queue = response.json()
    assert queue["counts"] == {"waiting": 1, "waiting_for_grant": 0, "sent_back": 2}
    assert client.get("/api/items/i8").status_code == 404
    assert client.get("/api/items/i8", headers=CURATOR).json()["status"] == "sent_back"


def test_sending_back_needs_a_note():
    for note in ("", "   "):
        response = decide("1", "send_back", note)
        assert response.status_code == 422
    still = client.get("/api/requests", headers=CURATOR).json()
    assert "1" in [r["id"] for r in still["waiting"]]


def test_approving_an_access_request_waits_for_the_admin_grant():
    client.post("/api/items/i11/access-requests")  # the library user asks
    queue = client.get("/api/requests", headers=CURATOR).json()
    request_id = queue["waiting"][-1]["id"]

    after = decide(request_id, "approve").json()
    assert after["counts"]["waiting_for_grant"] == 1
    decided = next(r for r in after["decided"] if r["id"] == request_id)
    assert decided["status_label"] == "Approved, waiting for grant"

    # Approval is not access: the group has not been granted yet.
    item = client.get("/api/items/i11").json()
    assert item["has_access"] is False
    assert item["action"]["kind"] == "pending"


def test_sent_back_access_request_can_be_asked_again():
    client.post("/api/items/i11/access-requests")
    request_id = client.get("/api/requests", headers=CURATOR).json()["waiting"][-1]["id"]
    decide(request_id, "send_back", "Ask your manager first")
    assert client.get("/api/items/i11").json()["action"]["kind"] == "request"


def test_owner_can_decide_too():
    response = decide("1", "approve", headers=OWNER)
    assert response.status_code == 200
    assert response.json()["decided"][0]["decided_by"] == "Ingrid Okafor"


def test_a_request_can_only_be_decided_once():
    assert decide("1", "approve").status_code == 200
    assert decide("1", "send_back", "Changed my mind").status_code == 409
    assert decide("3", "approve").status_code == 409  # was already sent back
    assert client.get("/api/items/i8").json()["status"] == "approved"


def test_unknown_request_or_decision_is_rejected():
    assert decide("999", "approve").status_code == 404
    assert decide("nope", "approve").status_code == 422  # request ids are numbers
    assert decide("1", "maybe").status_code == 422
    assert client.post("/api/requests/1/decision", json={}, headers=CURATOR).status_code == 422


def test_the_requester_sees_why_an_access_request_was_sent_back():
    jira = next(i for i in client.get("/api/items").json()["items"] if i["name"] == "Jira Story Assistant")
    assert client.get(f"/api/items/{jira['id']}").json()["sent_back"] is None

    client.post(f"/api/items/{jira['id']}/access-requests")
    queue = client.get("/api/requests", headers=CURATOR).json()
    mine = next(r for r in queue["waiting"] if r["requested_by"] == "Maya Lindqvist")
    assert decide(mine["id"], "send_back", "Please specify your Jira project").status_code == 200

    detail = client.get(f"/api/items/{jira['id']}").json()
    assert detail["action"]["kind"] == "request"  # she can ask again
    assert detail["sent_back"] == {"note": "Please specify your Jira project", "decided_by": "Tomas Reyes"}
    # Nobody else sees her note.
    assert client.get(f"/api/items/{jira['id']}", headers=OWNER).json()["sent_back"] is None

    # Asking again clears it: the new request is the latest one.
    client.post(f"/api/items/{jira['id']}/access-requests")
    again = client.get(f"/api/items/{jira['id']}").json()
    assert again["action"]["kind"] == "pending"
    assert again["sent_back"] is None
