from fastapi.testclient import TestClient

from app.main import app
from tests.test_create_item import CARD

client = TestClient(app)

CURATOR = {"X-Demo-User": "u2"}


def test_my_items_lists_only_the_callers_own_cards():
    mine = client.get("/api/my/items").json()
    assert [m["name"] for m in mine] == ["SharePoint Policy Finder"]  # the one card Maya owns in the demo data
    assert client.get("/api/my/items", headers=CURATOR).json() == []


def test_my_items_flags_a_published_card_that_needs_a_recheck():
    card = client.get("/api/my/items").json()[0]
    assert card["status_label"] == "Published"
    assert card["last_verified"] == "2026-07-20"
    assert card["needs_recheck"] is True


def test_a_newly_submitted_card_appears_first_and_is_waiting():
    client.post("/api/items", json=CARD)
    mine = client.get("/api/my/items").json()
    assert [m["name"] for m in mine] == ["Expense Policy Helper", "SharePoint Policy Finder"]
    assert mine[0]["status_label"] == "Waiting for review"
    assert mine[0]["curator_note"] == ""


def test_my_items_shows_the_curators_note_when_a_card_is_sent_back():
    item_id = client.post("/api/items", json=CARD).json()["id"]
    queue = client.get("/api/requests", headers=CURATOR).json()["waiting"]
    request_id = next(r["id"] for r in queue if r["item"]["id"] == item_id)
    client.post(
        f"/api/requests/{request_id}/decision",
        json={"decision": "send_back", "note": "Say which policy version this uses."},
        headers=CURATOR,
    )
    card = client.get("/api/my/items").json()[0]
    assert card["status_label"] == "Sent back"
    assert card["curator_note"] == "Say which policy version this uses."


def test_my_items_refuses_an_unknown_user():
    assert client.get("/api/my/items", headers={"X-Demo-User": "nobody"}).status_code == 401
