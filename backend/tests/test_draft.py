from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Item, Request

client = TestClient(app)

CURATOR = {"X-Demo-User": "u2"}
CASH_FLOW = {
    "platform": "copilot",
    "type": "agent",
    "open_url": "https://example.com/copilot/agents/new-cash-flow",
    "instructions": (
        "You are a cash flow analyst that explains variances. Compare this month's cash flow "
        "forecast with actuals and explain the three largest variances in plain language."
    ),
    "connectors": "Finance data warehouse (read only)",
}


def draft(**changes):
    return client.post("/api/items/draft", json={**CASH_FLOW, **changes})


def test_draft_returns_the_five_card_fields():
    response = draft()
    assert response.status_code == 200
    body = response.json()
    assert body["draft"]["name"] == "Cash Flow Analyst"
    assert body["draft"]["description"].startswith("This agent is a cash flow analyst")
    assert "cash" in body["draft"]["search_tags"]
    assert body["draft"]["good_for"] == [] and body["draft"]["how_to"] == []
    assert body["drafted_by"] == "rules"


def test_draft_saves_nothing(db):
    before = (db.scalar(select(func.count()).select_from(Item)), db.scalar(select(func.count()).select_from(Request)))
    draft()
    after = (db.scalar(select(func.count()).select_from(Item)), db.scalar(select(func.count()).select_from(Request)))
    assert after == before


def test_draft_finds_a_similar_item_already_in_the_library():
    similar = draft().json()["similar"]
    assert "Cash Flow Variance Explainer" in [item["name"] for item in similar]
    assert len(similar) <= 3


def test_similar_items_include_platforms_the_caller_cannot_use():
    # Maya has no ChatGPT access, but should still learn the need is already met there.
    similar = draft().json()["similar"]
    platforms = {item["platform"] for item in similar}
    assert "chatgpt" in platforms
    blocked = next(item for item in similar if item["platform"] == "chatgpt")
    assert blocked["has_access"] is False


def test_draft_with_nothing_similar_returns_an_empty_list():
    response = draft(instructions="You translate greenhouse irrigation schedules into Icelandic for seasonal volunteers.")
    assert response.json()["similar"] == []


def test_draft_refuses_a_platform_the_caller_cannot_use():
    response = draft(platform="chatgpt")
    assert response.status_code == 403
    assert "ChatGPT" in response.json()["detail"]
    assert draft(platform="chatgpt").status_code == 403
    assert client.post("/api/items/draft", json={**CASH_FLOW, "platform": "chatgpt"}, headers=CURATOR).status_code == 200


def test_draft_rejects_bad_input():
    assert draft(platform="notaplatform").status_code == 422
    assert draft(type="robot").status_code == 422
    assert draft(instructions="too short").status_code == 422
    assert draft(instructions="x" * 8001).status_code == 422
    assert draft(open_url="http://example.com/not-secure").status_code == 422


def test_draft_works_without_a_link_or_connectors():
    response = client.post(
        "/api/items/draft",
        json={"platform": "claude", "type": "prompt", "instructions": CASH_FLOW["instructions"]},
    )
    assert response.status_code == 200
