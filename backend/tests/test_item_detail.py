from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}
OWNER = {"X-Demo-User": "u3"}


def test_detail_returns_the_full_listing():
    response = client.get("/api/items/i1")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Contract Clause Checker"
    assert body["status"] == "approved"
    assert body["owner"] == "Nadia Brandt"
    assert body["feed_label"] == "Manual listing"
    assert body["data_label"] == "Confidential data"
    assert len(body["good_for"]) == 3
    assert len(body["how_to"]) == 3
    assert [a["kind"] for a in body["assets"]] == ["Instructions", "Connectors needed"]
    assert len(body["comments"]) == 2
    assert body["my_review"] is None


def test_detail_shows_access_and_the_group_it_was_checked_against():
    has = client.get("/api/items/i1").json()
    assert has["has_access"] is True
    assert has["access_group"] == "SG-AI-Copilot-Users"
    assert has["action"] == {"kind": "open", "label": "Open in Copilot"}

    no_platform = client.get("/api/items/i11").json()  # ChatGPT item
    assert no_platform["has_access"] is False
    assert no_platform["access_group"] == "SG-AI-ChatGPT-Users"
    assert no_platform["action"]["kind"] == "request"
    assert no_platform["assets"]  # building blocks are still shown

    extra_group = client.get("/api/items/i6").json()  # Jira plugin
    assert extra_group["has_access"] is False
    assert extra_group["access_group"] == "SG-AI-Copilot-Jira-Plugin"
    assert client.get("/api/items/i6", headers=CURATOR).json()["has_access"] is True


def test_unknown_item_is_404():
    assert client.get("/api/items/nope").status_code == 404


def test_unapproved_items_are_hidden_from_library_users():
    assert client.get("/api/items/i8").status_code == 404  # submitted
    assert client.get("/api/items/i16").status_code == 404  # sent back


def test_curator_and_owner_can_see_unapproved_items():
    for headers in (CURATOR, OWNER):
        response = client.get("/api/items/i8", headers=headers)
        assert response.status_code == 200
        assert response.json()["status"] == "submitted"


def test_my_review_and_new_comments_are_included():
    client.post("/api/items/i1/reviews", json={"stars": 4, "comment": "Handy"})
    mine = client.get("/api/items/i1").json()
    assert mine["my_review"] == {"stars": 4, "comment": "Handy"}
    assert mine["comments"][0] == {"name": "Maya Lindqvist", "stars": 4, "comment": "Handy"}

    someone_else = client.get("/api/items/i1", headers=CURATOR).json()
    assert someone_else["my_review"] is None
    assert len(someone_else["comments"]) == 3
