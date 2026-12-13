from fastapi.testclient import TestClient

from app.main import app
from tests.test_create_item import CARD

client = TestClient(app)

CURATOR = {"X-Demo-User": "u2"}
STALE = "i15"  # SharePoint Policy Finder: owned by Maya, last verified in July


def test_owner_confirms_a_stale_card_and_the_recheck_tag_goes():
    before = client.get(f"/api/items/{STALE}").json()
    assert "recheck" in [t["key"] for t in before["tags"]]

    response = client.post(f"/api/items/{STALE}/verify")
    assert response.status_code == 200
    assert response.json()["last_verified"] == "2026-12-12"
    assert response.json()["needs_recheck"] is False

    after = client.get(f"/api/items/{STALE}").json()
    assert after["last_verified"] == "2026-12-12"
    assert "recheck" not in [t["key"] for t in after["tags"]]


def test_only_the_owner_can_confirm_even_a_curator_cannot():
    assert client.post(f"/api/items/{STALE}/verify", headers=CURATOR).status_code == 403
    assert client.get(f"/api/items/{STALE}").json()["last_verified"] == "2026-07-20"


def test_a_card_that_is_not_published_cannot_be_confirmed():
    item_id = client.post("/api/items", json=CARD).json()["id"]
    assert client.post(f"/api/items/{item_id}/verify").status_code == 409


def test_confirming_an_unknown_card_is_a_404():
    assert client.post("/api/items/no-such-item/verify").status_code == 404
