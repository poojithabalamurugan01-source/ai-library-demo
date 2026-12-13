from fastapi.testclient import TestClient

from app.main import app
from tests.test_create_item import CARD

client = TestClient(app)

OWNER = {"X-Demo-User": "u3"}
CURATOR = {"X-Demo-User": "u2"}


def test_reset_puts_the_demo_data_back():
    client.post("/api/items", json=CARD)
    client.post("/api/items/i15/verify")
    assert client.get("/api/health").json()["items"] == 17

    response = client.post("/api/demo/reset", headers=OWNER)
    assert response.status_code == 200
    assert response.json() == {"status": "reset", "items": 16}
    assert [m["name"] for m in client.get("/api/my/items").json()] == ["SharePoint Policy Finder"]
    assert client.get("/api/items/i15").json()["last_verified"] == "2026-07-20"


def test_only_the_library_owner_can_reset():
    assert client.post("/api/demo/reset").status_code == 403
    assert client.post("/api/demo/reset", headers=CURATOR).status_code == 403
