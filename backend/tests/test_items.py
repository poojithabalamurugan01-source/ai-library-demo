from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}


def names(body):
    return [i["name"] for i in body["items"]]


def by_name(body, name):
    return next(i for i in body["items"] if i["name"] == name)


def test_browse_shows_only_approved_items_on_platforms_the_user_can_use():
    body = client.get("/api/items").json()
    assert "Audit Evidence Collector" not in names(body)  # still in review
    assert "RFP Answer Assistant" not in names(body)  # sent back
    assert {i["platform"] for i in body["items"]} == {"copilot", "claude"}
    assert body["hidden_count"] == 3  # the three approved ChatGPT items


def test_browse_puts_curator_picks_first():
    body = client.get("/api/items").json()
    assert names(body)[:2] == ["Meeting recap to actions", "Contract Clause Checker"]
    assert {"key": "picked", "label": "Picked by curators"} in body["items"][0]["tags"]


def test_only_mine_off_shows_every_approved_item():
    body = client.get("/api/items", params={"only_mine": "false"}).json()
    assert len(body["items"]) == 14
    assert body["hidden_count"] == 0


def test_search_finds_the_same_need_on_two_platforms():
    body = client.get("/api/items", params={"q": "cash flow"}).json()
    assert names(body) == ["Cash Flow Variance Explainer"]
    assert body["hidden_count"] == 1

    everything = client.get("/api/items", params={"q": "cash flow", "only_mine": "false"}).json()
    assert set(names(everything)) == {"Cash Flow Variance Explainer", "Cash flow commentary prompt"}


def test_search_with_no_match_returns_an_empty_list():
    body = client.get("/api/items", params={"q": "zebra spaceship"}).json()
    assert body["items"] == []


def test_type_and_platform_filters():
    body = client.get("/api/items", params={"type": "prompt", "platform": "copilot"}).json()
    assert body["items"]
    assert all(i["type"] == "prompt" and i["platform"] == "copilot" for i in body["items"])


def test_unknown_type_or_platform_is_rejected():
    assert client.get("/api/items", params={"type": "robot"}).status_code == 422
    assert client.get("/api/items", params={"platform": "skynet"}).status_code == 422


def test_action_depends_on_type_and_access():
    body = client.get("/api/items", params={"only_mine": "false"}).json()
    assert by_name(body, "Contract Clause Checker")["action"] == {"kind": "open", "label": "Open in Copilot"}
    assert by_name(body, "Meeting recap to actions")["action"] == {"kind": "copy", "label": "Copy Prompt"}
    # ChatGPT item: the library user has no ChatGPT access.
    tracker = by_name(body, "Tax Rule Change Tracker")
    assert tracker["has_access"] is False
    assert tracker["action"] == {"kind": "request", "label": "Request Access"}
    # Copilot item that needs its own extra group.
    jira = by_name(body, "Jira Story Assistant")
    assert jira["has_access"] is False
    assert jira["action"]["kind"] == "request"


def test_curator_has_access_to_everything():
    body = client.get("/api/items", headers=CURATOR).json()
    assert body["hidden_count"] == 0
    assert all(i["has_access"] for i in body["items"])


def test_tags_for_stale_and_new_listings():
    body = client.get("/api/items").json()
    assert {"key": "recheck", "label": "Needs re-check"} in by_name(body, "SharePoint Policy Finder")["tags"]
    assert {"key": "new", "label": "New"} in by_name(body, "Sprint Retro Summarizer")["tags"]
    assert by_name(body, "Contract Clause Checker")["rating"] == 4.6


def test_recently_used_is_per_user():
    mine = client.get("/api/items").json()
    assert [i["name"] for i in mine["recent"]] == ["Meeting recap to actions", "Brand Writer"]
    assert client.get("/api/items", headers=CURATOR).json()["recent"] == []
