import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models
from app.db import Base, make_engine


@pytest.fixture
def db():
    """A fresh, empty database in memory for each test (no demo data)."""
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def add_user_and_item(db):
    owner = models.User(id="u-test", name="Test Owner", email="owner@example.com")
    item = models.Item(
        id="i-test",
        name="Test Agent",
        description="Does a test.",
        type="agent",
        platform="claude",
        owner=owner,
        department="Testing",
    )
    db.add_all([owner, item])
    db.commit()
    return owner, item


def test_the_six_tables_are_created(db):
    tables = set(inspect(db.get_bind()).get_table_names())
    assert tables == {"users", "items", "item_assets", "reviews", "requests", "events"}


def test_items_has_every_field_from_the_design_document(db):
    columns = {c["name"] for c in inspect(db.get_bind()).get_columns("items")}
    assert {
        "id", "name", "description", "type", "platform", "open_url", "owner_id", "department",
        "data_sensitivity", "version", "status", "feed_mode", "picked", "last_verified", "platform_details",
    } <= columns


def test_an_item_gets_sensible_defaults(db):
    _, item = add_user_and_item(db)
    saved = db.get(models.Item, "i-test")
    assert saved.status == "draft"
    assert saved.feed_mode == "manual"
    assert saved.data_sensitivity == "internal"
    assert saved.picked is False
    assert saved.platform_details == {}
    assert (saved.rating_count, saved.uses) == (0, 0)
    assert saved.owner.name == "Test Owner"


def test_the_flexible_field_and_assets_round_trip(db):
    _, item = add_user_and_item(db)
    item.platform_details = {"access_group": "SG-Test"}
    item.good_for = ["One", "Two"]
    item.assets = [
        models.ItemAsset(kind="Connectors needed", content="None", position=1),
        models.ItemAsset(kind="Instructions", content="Be helpful.", position=0),
    ]
    db.commit()
    db.expire_all()

    saved = db.get(models.Item, "i-test")
    assert saved.platform_details == {"access_group": "SG-Test"}
    assert saved.good_for == ["One", "Two"]
    assert [a.kind for a in saved.assets] == ["Instructions", "Connectors needed"]  # in position order


def test_one_review_per_user_per_item(db):
    owner, item = add_user_and_item(db)
    db.add(models.Review(item=item, user=owner, stars=4))
    db.commit()
    db.add(models.Review(item=item, user=owner, stars=5))
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.parametrize("stars", [0, 6])
def test_stars_outside_1_to_5_are_refused_by_the_database(db, stars):
    owner, item = add_user_and_item(db)
    db.add(models.Review(item=item, user=owner, stars=stars))
    with pytest.raises(IntegrityError):
        db.commit()


def test_unknown_type_or_status_is_refused(db):
    owner, _ = add_user_and_item(db)
    db.add(models.Item(id="i-bad", name="Bad", description="x", type="robot", platform="claude", owner=owner, department="x"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.get(models.Item, "i-test").status = "published"
    with pytest.raises(IntegrityError):
        db.commit()


def test_a_request_must_point_at_a_real_item_and_user(db):
    add_user_and_item(db)
    db.add(models.Request(kind="access", item_id="no-such-item", user_id="u-test"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_requests_and_events_store_what_the_queue_and_history_need(db):
    owner, item = add_user_and_item(db)
    db.add(models.Request(kind="publish", item=item, user=owner))
    db.add(models.Event(user_id=owner.id, item_id=item.id, action="open"))
    db.add(models.Event(user_id=owner.id, action="search", query="cash flow"))
    db.commit()

    request = db.scalars(select(models.Request)).one()
    assert request.status == "pending"
    assert request.decided_by is None and request.decided_at is None
    assert request.created_at is not None
    assert db.scalars(select(models.Event).where(models.Event.action == "search")).one().item_id is None
