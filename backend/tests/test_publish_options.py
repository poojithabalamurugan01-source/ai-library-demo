from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CURATOR = {"X-Demo-User": "u2"}


def keys(choices):
    return [c["key"] for c in choices]


def test_options_offer_only_platforms_the_caller_can_use():
    # Maya (the default user) has Copilot and Claude but not ChatGPT.
    body = client.get("/api/publish/options").json()
    assert keys(body["platforms"]) == ["copilot", "claude"]
    assert body["platforms"][0]["label"] == "M365 Copilot"


def test_options_offer_every_platform_to_someone_with_all_of_them():
    body = client.get("/api/publish/options", headers=CURATOR).json()
    assert keys(body["platforms"]) == ["copilot", "claude", "chatgpt"]


def test_options_list_the_four_item_types_with_labels():
    body = client.get("/api/publish/options").json()
    assert keys(body["types"]) == ["agent", "prompt", "skill", "plugin"]
    assert body["types"][0] == {"key": "agent", "label": "Agent"}


def test_options_list_departments_from_existing_items_in_order():
    departments = keys(client.get("/api/publish/options").json()["departments"])
    assert "Finance" in departments
    assert "Legal Operations" in departments
    assert departments == sorted(departments)
    assert len(departments) == len(set(departments))


def test_options_list_data_sensitivity_levels_with_labels():
    body = client.get("/api/publish/options").json()
    assert keys(body["data_sensitivities"]) == ["internal", "confidential", "client"]
    assert body["data_sensitivities"][2]["label"] == "Client or personal data"


def test_options_refuse_an_unknown_user():
    assert client.get("/api/publish/options", headers={"X-Demo-User": "nobody"}).status_code == 401
