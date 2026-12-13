"""Loads the made-up demo data into the database.

Runs by itself the first time the app starts with an empty database.
To wipe the database and start the demo again:

    python -m app.seed --reset
"""

import json
import re
import sys
from datetime import date, datetime, time
from pathlib import Path
from time import sleep

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app import models
from app.db import Base, SessionLocal, engine

ALL_GROUPS = ["SG-AI-Copilot-Users", "SG-AI-Claude-Users", "SG-AI-ChatGPT-Users", "SG-AI-Copilot-Jira-Plugin"]

# The three people in the demo role switcher.
DEMO_USERS = [
    {"id": "u1", "name": "Maya Lindqvist", "role": "user", "groups": ["SG-AI-Copilot-Users", "SG-AI-Claude-Users"]},
    {"id": "u2", "name": "Tomas Reyes", "role": "curator", "groups": ALL_GROUPS},
    {"id": "u3", "name": "Ingrid Okafor", "role": "owner", "groups": ALL_GROUPS},
]


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", ".", name.lower()).strip(".")


def _midday(iso_date: str) -> datetime:
    return datetime.combine(date.fromisoformat(iso_date), time(12))


def seed(db: Session) -> None:
    data = json.loads((Path(__file__).parent / "demo_seed.json").read_text())
    people: dict[str, models.User] = {}

    def person(name: str) -> models.User:
        """Item owners, commenters and requesters are users too, with no special role."""
        if name not in people:
            people[name] = models.User(id=f"seed-{_slug(name)}"[:36], name=name, email=f"{_slug(name)}@example.com")
            db.add(people[name])
        return people[name]

    for u in DEMO_USERS:
        people[u["name"]] = models.User(
            id=u["id"], name=u["name"], email=f"{_slug(u['name'])}@example.com", role=u["role"], platform_access=u["groups"]
        )
        db.add(people[u["name"]])

    for raw in data["items"]:
        item = models.Item(
            id=raw["id"],
            name=raw["name"],
            description=raw["description"],
            type=raw["type"],
            platform=raw["platform"],
            owner=person(raw["owner"]),
            department=raw["department"],
            data_sensitivity=raw["data_sensitivity"],
            version=raw["version"],
            status=raw["status"],
            feed_mode=raw["feed_mode"],
            picked=raw["picked"],
            last_verified=date.fromisoformat(raw["last_verified"]),
            platform_details=raw["platform_details"],
            good_for=raw["good_for"],
            how_to=raw["how_to"],
            search_tags=raw.get("tags", []),
            created=date.fromisoformat(raw["created"]),
            updated=date.fromisoformat(raw["updated"]),
            rating_sum=raw["rating_sum"],
            rating_count=raw["rating_count"],
            uses=raw["uses"],
            assets=[
                models.ItemAsset(kind=a["kind"], content=a["content"], position=n) for n, a in enumerate(raw["assets"])
            ],
        )
        # The item's rating totals already include these seeded comments.
        for n, c in enumerate(raw["comments"]):
            item.reviews.append(
                models.Review(
                    user=person(c["name"]),
                    stars=c["stars"],
                    comment=c["comment"],
                    created_at=_midday(raw["updated"]).replace(minute=59 - n),
                )
            )
        db.add(item)

    db.flush()
    for raw in data["requests"]:
        decided = raw["status"] != "pending"
        db.add(
            models.Request(
                kind=raw["kind"],
                item_id=raw["item_id"],
                user=person(raw["user_name"]),
                status=raw["status"],
                decider=person(raw["decided_by"]) if raw["decided_by"] else None,
                note=raw["note"],
                created_at=_midday(raw["created"]),
                decided_at=_midday(raw["created"]) if decided else None,
            )
        )
    for raw in data["events"]:
        db.add(
            models.Event(
                user_id=raw["user_id"], item_id=raw["item_id"], action=raw["action"], at=datetime.fromisoformat(raw["at"])
            )
        )
    db.commit()


def reset(db: Session) -> None:
    """Puts the demo back to its starting state, on whichever database the
    session is connected to."""
    bind = db.get_bind()
    db.close()
    Base.metadata.drop_all(bind)
    Base.metadata.create_all(bind)
    seed(db)


def wait_for_database(attempts: int = 8, pause_seconds: float = 15) -> None:
    """Azure SQL's free tier pauses when idle and takes about a minute to
    wake, refusing connections meanwhile. Keep trying before giving up."""
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect():
                return
        except OperationalError:
            if attempt == attempts:
                raise
            sleep(pause_seconds)


def init_db(seed_if_empty: bool) -> None:
    """Creates any missing tables and, for the demo, fills an empty database."""
    wait_for_database()
    Base.metadata.create_all(engine)
    if seed_if_empty:
        with SessionLocal() as db:
            if db.scalar(select(models.User.id).limit(1)) is None:
                seed(db)


if __name__ == "__main__":
    if "--reset" in sys.argv:
        Base.metadata.drop_all(engine)
    init_db(seed_if_empty=True)
    print("Database ready.")
