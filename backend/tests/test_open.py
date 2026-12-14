from fastapi.testclient import TestClient

from sqlalchemy import select

from app.models import Event
from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}


def events(db):
    db.expire_all()
    return db.scalars(select(Event).order_by(Event.id)).all()


def test_opening_an_agent_returns_its_platform_link():
    response = client.post("/api/items/i1/open")
    assert response.status_code == 200
    assert response.json() == {"kind": "open", "url": "/?opening=i1", "text": None}


def test_a_made_up_item_opens_the_in_app_page_on_every_platform():
    # The demo items do not exist on any platform, so the link stays inside the library.
    assert client.post("/api/items/i3/open").json()["url"] == "/?opening=i3"  # Claude
    chatgpt = client.post("/api/items/i11/open", headers=CURATOR).json()
    assert chatgpt["url"] == "/?opening=i11"


def test_using_a_prompt_returns_the_text_to_copy():
    body = client.post("/api/items/i2/open").json()
    assert body["kind"] == "copy"
    assert body["url"] is None
    assert body["text"].startswith("Read the meeting notes below.")


def test_each_use_is_counted_and_recorded(db):
    before = client.get("/api/items/i1").json()["uses"]
    events_before = len(events(db))
    client.post("/api/items/i1/open")
    client.post("/api/items/i1/open")
    assert client.get("/api/items/i1").json()["uses"] == before + 2
    assert len(events(db)) == events_before + 2
    last = events(db)[-1]
    assert (last.user_id, last.item_id, last.action) == ("u1", "i1", "open")


def test_a_used_item_moves_to_the_front_of_recently_used():
    client.post("/api/items/i12/open")  # Clinical Content Citation Checker
    recent = client.get("/api/items").json()["recent"]
    assert [i["name"] for i in recent] == [
        "Clinical Content Citation Checker",
        "Meeting recap to actions",
        "Brand Writer",
    ]
    # It is this user's history only.
    assert client.get("/api/items", headers=CURATOR).json()["recent"] == []


def test_no_access_means_no_link_and_no_count(db):
    before = client.get("/api/items/i11").json()["uses"]
    events_before = len(events(db))
    response = client.post("/api/items/i11/open")  # ChatGPT item
    assert response.status_code == 403
    assert "url" not in response.json()
    assert client.post("/api/items/i6/open").status_code == 403  # needs the extra Jira group
    assert client.get("/api/items/i11").json()["uses"] == before
    assert len(events(db)) == events_before


def test_cannot_open_missing_or_unapproved_items():
    assert client.post("/api/items/nope/open").status_code == 404
    assert client.post("/api/items/i8/open").status_code == 404
    assert client.post("/api/items/i8/open", headers=CURATOR).status_code == 404
