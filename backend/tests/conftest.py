from datetime import date

import pytest
from sqlalchemy.orm import Session

from app import items
from app.db import Base, get_db, make_engine
from app.main import app
from app.seed import seed


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    """The demo data's "new" and "needs re-check" tags depend on today's date."""
    monkeypatch.setattr(items, "today", lambda: date(2026, 12, 12))


@pytest.fixture(autouse=True)
def db():
    """Every test gets its own in-memory database, freshly seeded with the
    demo data, and the app is pointed at it. Nothing touches a real database."""
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed(session)

    def test_db():
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    with Session(engine) as session:
        yield session
    app.dependency_overrides.clear()
    engine.dispose()
