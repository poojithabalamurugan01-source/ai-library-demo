from fastapi.testclient import TestClient

from sqlalchemy import select

from app.models import Request
from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}


def access_requests_for(db, item_id):
    db.expire_all()
    return db.scalars(select(Request).where(Request.kind == "access", Request.item_id == item_id)).all()


def test_requesting_access_records_a_pending_request(db):
    response = client.post("/api/items/i11/access-requests")  # ChatGPT item
    assert response.status_code == 200
    body = response.json()
    assert body["has_access"] is False  # asking does not grant anything
    assert body["action"] == {"kind": "pending", "label": "Access requested"}

    (request,) = access_requests_for(db, "i11")
    assert request.user_id == "u1"
    assert request.user.name == "Maya Lindqvist"
    assert request.status == "pending"
    assert request.decided_by is None


def test_the_pending_state_shows_in_detail_and_in_the_list():
    client.post("/api/items/i11/access-requests")
    assert client.get("/api/items/i11").json()["action"]["kind"] == "pending"
    listing = client.get("/api/items", params={"only_mine": "false"}).json()
    tracker = next(i for i in listing["items"] if i["id"] == "i11")
    assert tracker["action"] == {"kind": "pending", "label": "Access requested"}


def test_asking_twice_keeps_one_request(db):
    client.post("/api/items/i11/access-requests")
    assert client.post("/api/items/i11/access-requests").status_code == 200
    assert len(access_requests_for(db, "i11")) == 1


def test_item_that_needs_its_own_group_can_be_requested(db):
    before = len(access_requests_for(db, "i6"))  # Jira plugin has one seeded request from someone else
    body = client.post("/api/items/i6/access-requests").json()
    assert body["action"]["kind"] == "pending"
    assert len(access_requests_for(db, "i6")) == before + 1


def test_someone_elses_request_does_not_make_mine_pending():
    client.post("/api/items/i11/access-requests")
    # A second library user would still see "Request Access"; here the seeded
    # Jira request from another person must not count as Maya's.
    assert client.get("/api/items/i6").json()["action"]["kind"] == "request"


def test_cannot_request_access_you_already_have(db):
    assert client.post("/api/items/i1/access-requests").status_code == 409
    assert client.post("/api/items/i11/access-requests", headers=CURATOR).status_code == 409
    assert access_requests_for(db, "i1") == []


def test_cannot_request_access_to_missing_or_unapproved_items():
    assert client.post("/api/items/nope/access-requests").status_code == 404
    assert client.post("/api/items/i8/access-requests").status_code == 404
    assert client.post("/api/items/i16/access-requests", headers=CURATOR).status_code == 404
