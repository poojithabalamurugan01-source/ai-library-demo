from sqlalchemy import func, select

from app import models


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def test_seed_loads_the_demo_content(db):
    assert count(db, models.Item) == 16
    assert count(db, models.Request) == 3
    assert count(db, models.Event) == 2
    assert count(db, models.ItemAsset) > 16
    assert {u.id for u in db.scalars(select(models.User).where(models.User.id.in_(["u1", "u2", "u3"])))} == {"u1", "u2", "u3"}


def test_seed_covers_every_platform_type_and_status_the_demo_needs(db):
    items = db.scalars(select(models.Item)).all()
    assert {i.platform for i in items} == {"copilot", "claude", "chatgpt"}
    assert {i.type for i in items} == {"agent", "prompt", "skill", "plugin"}
    assert {i.status for i in items} == {"approved", "submitted", "sent_back"}
    assert all(i.feed_mode == "manual" for i in items)  # every platform starts manual


def test_item_owners_and_commenters_are_users_with_no_special_role(db):
    checker = db.get(models.Item, "i1")
    assert checker.owner.name == "Nadia Brandt"
    assert checker.owner.role == "user"
    assert checker.owner.email.endswith("@example.com")
    assert sorted(r.user.name for r in checker.reviews) == ["Felix Aubert", "Sana Whitlock"]
