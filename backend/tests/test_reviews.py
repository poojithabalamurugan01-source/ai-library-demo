from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CURATOR = {"X-Demo-User": "u2"}


def test_adding_a_review_updates_the_rating_and_comments():
    before = client.get("/api/items/i3").json()  # Release Notes Writer: 4.6 from 5 ratings
    assert (before["rating"], before["rating_count"]) == (4.6, 5)

    response = client.post("/api/items/i3/reviews", json={"stars": 1, "comment": "  Too generic  "})
    assert response.status_code == 200
    body = response.json()
    assert body["rating_count"] == 6
    assert body["rating"] == 4.0  # (23 + 1) / 6
    assert body["my_review"] == {"stars": 1, "comment": "Too generic"}
    assert body["comments"][0] == {"name": "Maya Lindqvist", "stars": 1, "comment": "Too generic"}

    # It is stored, not just echoed back.
    assert client.get("/api/items/i3").json()["my_review"] == {"stars": 1, "comment": "Too generic"}


def test_a_second_review_from_the_same_user_replaces_the_first():
    client.post("/api/items/i3/reviews", json={"stars": 1, "comment": "First"})
    body = client.post("/api/items/i3/reviews", json={"stars": 5, "comment": "Changed my mind"}).json()
    assert body["rating_count"] == 6  # still one review from this user
    assert body["rating"] == 4.7  # (23 + 5) / 6
    assert body["my_review"] == {"stars": 5, "comment": "Changed my mind"}
    assert [c["comment"] for c in body["comments"]].count("First") == 0


def test_each_user_has_their_own_review():
    client.post("/api/items/i3/reviews", json={"stars": 4})
    body = client.post("/api/items/i3/reviews", json={"stars": 2}, headers=CURATOR).json()
    assert body["rating_count"] == 7
    assert body["my_review"] == {"stars": 2, "comment": ""}


def test_a_rating_without_a_comment_adds_no_comment():
    body = client.post("/api/items/i14/reviews", json={"stars": 5}).json()
    assert (body["rating"], body["rating_count"]) == (5.0, 1)
    assert body["comments"] == []


def test_stars_must_be_a_whole_number_from_1_to_5():
    for bad in (0, 6, 2.5, "five", None):
        assert client.post("/api/items/i3/reviews", json={"stars": bad}).status_code == 422
    assert client.post("/api/items/i3/reviews", json={}).status_code == 422
    assert client.get("/api/items/i3").json()["rating_count"] == 5  # nothing was saved


def test_cannot_review_missing_or_unapproved_items():
    assert client.post("/api/items/nope/reviews", json={"stars": 5}).status_code == 404
    assert client.post("/api/items/i8/reviews", json={"stars": 5}).status_code == 404
    # Curators can see an item in review, but it can't be rated until it is approved.
    assert client.post("/api/items/i8/reviews", json={"stars": 5}, headers=CURATOR).status_code == 404
