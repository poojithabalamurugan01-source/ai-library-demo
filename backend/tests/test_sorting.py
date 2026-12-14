from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import select

from app import items
from app.main import app
from app.models import Item

client = TestClient(app)
ALL = {"only_mine": "false"}


def listed(**params):
    return client.get("/api/items", params={**ALL, **params}).json()


def names(body):
    return [i["name"] for i in body["items"]]


def rated(total, count, uses=0):
    return SimpleNamespace(rating_sum=total, rating_count=count, uses=uses)


def test_one_five_star_rating_does_not_beat_many_good_ratings():
    average = 4.3
    one_perfect = items.bayesian_rating(rated(5, 1), average)
    well_reviewed = items.bayesian_rating(rated(4.6 * 50, 50), average)
    assert one_perfect < well_reviewed
    # The single rating only nudges the item above the library average.
    assert average < one_perfect < 4.4


def test_an_unrated_item_sits_on_the_library_average():
    assert items.bayesian_rating(rated(0, 0), 4.3) == 4.3


def test_the_library_average_covers_approved_items_only(db):
    approved = db.scalars(select(Item).where(Item.status == "approved")).all()
    expected = sum(i.rating_sum for i in approved) / sum(i.rating_count for i in approved)
    assert items.library_average_rating(db) == expected


def test_more_use_raises_the_blended_score():
    assert items.blended_score(rated(40, 10, uses=1000), 4.0) > items.blended_score(rated(40, 10, uses=10), 4.0)
    # Tenfold more use is worth about one point, the same as one star.
    gap = items.blended_score(rated(40, 10, uses=999), 4.0) - items.blended_score(rated(40, 10, uses=99), 4.0)
    assert round(gap, 6) == 1


def test_the_default_order_is_relevance_and_the_api_lists_the_choices():
    body = listed()
    assert body["sort"] == "relevance"
    assert [s["key"] for s in body["sorts"]] == ["relevance", "rating", "most_used", "newest"]
    assert names(body) == names(listed(sort="relevance"))
    # Curator picks still lead the browse list.
    assert names(body)[:2] == ["Meeting recap to actions", "Contract Clause Checker"]


def test_sort_by_most_used():
    uses = [i["uses"] for i in listed(sort="most_used")["items"]]
    assert uses == sorted(uses, reverse=True)
    assert names(listed(sort="most_used"))[0] == "Customer Support Reply Drafter"


def test_sort_by_rating_uses_the_bayesian_rating(db):
    average = items.library_average_rating(db)
    approved = db.scalars(select(Item).where(Item.status == "approved")).all()
    expected = sorted(approved, key=lambda i: (i.rating_count == 0, -items.bayesian_rating(i, average)))
    assert names(listed(sort="rating")) == [i.name for i in expected]


def test_top_rated_puts_unrated_items_last():
    body = listed(sort="rating")
    counts = [i["rating_count"] for i in body["items"]]
    assert names(body)[-1] == "Sprint Retro Summarizer"
    assert 0 not in counts[:-1]


def test_sort_by_newest(db):
    approved = db.scalars(select(Item).where(Item.status == "approved")).all()
    by_name = {i.name: i.created for i in approved}
    created = [by_name[name] for name in names(listed(sort="newest"))]
    assert created == sorted(created, reverse=True)
    assert names(listed(sort="newest"))[0] == "Sprint Retro Summarizer"


def test_sorting_applies_to_search_results_too():
    body = listed(q="cash flow", sort="most_used")
    assert names(body) == ["Cash flow commentary prompt", "Cash Flow Variance Explainer"]


def test_an_unknown_sort_is_rejected():
    assert client.get("/api/items", params={"sort": "random"}).status_code == 422
