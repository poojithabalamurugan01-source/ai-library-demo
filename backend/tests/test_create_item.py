from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Item, Request

client = TestClient(app)

CURATOR = {"X-Demo-User": "u2"}
CARD = {
    "platform": "copilot",
    "type": "agent",
    "open_url": "https://example.com/copilot/agents/expense-helper",
    "name": "Expense Policy Helper",
    "description": "Answers questions about the travel and expense policy and points to the right form.",
    "department": "Finance",
    "data_sensitivity": "internal",
    "good_for": ["Checking a limit before booking travel", "  ", "Finding the right claim form"],
    "how_to": ["Open the agent in M365 Copilot", "Ask your question in plain words"],
    "search_tags": ["Expenses", "travel", "policy"],
    "instructions": "You answer questions about the travel and expense policy. Quote the policy section you used.",
    "connectors": "Policy library (read only)",
}


def create(headers=None, **changes):
    return client.post("/api/items", json={**CARD, **changes}, headers=headers or {})


def test_create_saves_the_card_as_submitted_and_owned_by_the_caller(db):
    response = create()
    assert response.status_code == 201
    listing = response.json()
    assert listing["status"] == "submitted"
    assert listing["status_label"] == "Waiting for review"
    assert listing["platform_label"] == "M365 Copilot"
    assert listing["needs_recheck"] is False

    item = db.get(Item, listing["id"])
    assert item.owner_id == "u1"
    assert item.feed_mode == "manual"
    assert item.version == "1.0"
    assert (item.rating_count, item.uses) == (0, 0)
    assert item.last_verified.isoformat() == "2026-12-12"
    # Blank lines are dropped and tags are stored in lower case.
    assert item.good_for == ["Checking a limit before booking travel", "Finding the right claim form"]
    assert item.search_tags == ["expenses", "travel", "policy"]


def test_create_stores_the_portable_parts_under_the_names_the_screens_read(db):
    item = db.get(Item, create().json()["id"])
    assert [(a.kind, a.content) for a in item.assets] == [
        ("Instructions", CARD["instructions"]),
        ("Connectors needed", "Policy library (read only)"),
    ]
    prompt = db.get(Item, create(type="prompt", connectors="").json()["id"])
    assert [a.kind for a in prompt.assets] == ["Prompt text"]


def test_create_adds_a_pending_publish_request_to_the_queue(db):
    item_id = create().json()["id"]
    request = db.scalars(select(Request).where(Request.item_id == item_id)).one()
    assert (request.kind, request.status, request.user_id) == ("publish", "pending", "u1")
    waiting = client.get("/api/requests", headers=CURATOR).json()["waiting"]
    assert "Expense Policy Helper" in [r["item"]["name"] for r in waiting]


def test_a_new_card_is_hidden_from_find_until_a_curator_approves_it():
    item_id = create().json()["id"]

    def names():
        return [i["name"] for i in client.get("/api/items?q=expense+policy").json()["items"]]

    assert "Expense Policy Helper" not in names()
    assert client.get(f"/api/items/{item_id}").status_code == 404

    queue = client.get("/api/requests", headers=CURATOR).json()["waiting"]
    request_id = next(r["id"] for r in queue if r["item"]["id"] == item_id)
    decision = client.post(f"/api/requests/{request_id}/decision", json={"decision": "approve"}, headers=CURATOR)
    assert decision.status_code == 200

    assert "Expense Policy Helper" in names()
    detail = client.get(f"/api/items/{item_id}").json()
    assert detail["owner"] == "Maya Lindqvist"
    assert detail["feed_label"] == "Manual listing"
    assert detail["action"]["label"] == "Open in Copilot"


def test_an_approved_card_opens_at_the_link_its_owner_pasted():
    item_id = create(headers=CURATOR).json()["id"]
    queue = client.get("/api/requests", headers=CURATOR).json()["waiting"]
    request_id = next(r["id"] for r in queue if r["item"]["id"] == item_id)
    client.post(f"/api/requests/{request_id}/decision", json={"decision": "approve"}, headers=CURATOR)
    assert client.post(f"/api/items/{item_id}/open").json()["url"] == CARD["open_url"]


def test_client_data_cards_are_accepted_and_flagged_for_owner_signoff():
    item_id = create(data_sensitivity="client").json()["id"]
    waiting = client.get("/api/requests", headers=CURATOR).json()["waiting"]
    assert next(r for r in waiting if r["item"]["id"] == item_id)["needs_owner_signoff"] is True


def test_create_refuses_a_platform_the_caller_cannot_use(db):
    before = len(db.scalars(select(Item)).all())
    assert create(platform="chatgpt").status_code == 403
    assert len(db.scalars(select(Item)).all()) == before
    assert create(platform="chatgpt", headers=CURATOR).status_code == 201


def test_create_rejects_bad_input():
    assert create(platform="notaplatform").status_code == 422
    assert create(type="robot").status_code == 422
    assert create(data_sensitivity="secret").status_code == 422
    assert create(open_url="http://example.com/not-secure").status_code == 422
    assert create(name="x" * 201).status_code == 422
    assert create(name="").status_code == 422
    assert create(instructions="short").status_code == 422
    missing = {k: v for k, v in CARD.items() if k != "data_sensitivity"}
    assert client.post("/api/items", json=missing).status_code == 422


def test_the_caller_cannot_set_owner_status_or_counts(db):
    response = create(status="approved", owner_id="u3", uses=9999, picked=True)
    item = db.get(Item, response.json()["id"])
    assert (item.status, item.owner_id, item.uses, item.picked) == ("submitted", "u1", 0, False)
