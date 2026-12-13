"""Adding a card to the library by hand: the publish form's back end.

See docs/publish-form-design.md. This file grows one step at a time;
step 1 is the choices the form offers, step 2 the draft and similar items.
"""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters import ADAPTERS
from app import drafting, items
from app.models import Item, User


def _choices(labels: dict[str, str]) -> list[dict]:
    return [{"key": key, "label": label} for key, label in labels.items()]


def options(db: Session, user: User) -> dict:
    """What the form's dropdowns contain for this user."""
    departments = sorted(db.scalars(select(Item.department).distinct()))
    return {
        # You can only publish to a platform you can use yourself.
        "platforms": [
            {"key": key, "label": adapter.label} for key, adapter in ADAPTERS.items() if adapter.has_access(user)
        ],
        "types": _choices(items.TYPE_LABELS),
        "departments": [{"key": name, "label": name} for name in departments],
        "data_sensitivities": _choices(items.DATA_LABELS),
    }


MAX_SIMILAR = 3


def check_can_publish(user: User, platform: str) -> None:
    """You can only publish to a platform that exists and that you can use."""
    adapter = ADAPTERS.get(platform)
    if adapter is None:
        raise HTTPException(status_code=422, detail="Unknown platform")
    if not adapter.has_access(user):
        raise HTTPException(status_code=403, detail=f"You don't have access to {adapter.label}")


def check_link(open_url: str) -> None:
    """A link is optional while drafting, but if given it must be a secure web address."""
    if open_url and not open_url.startswith("https://"):
        raise HTTPException(status_code=422, detail="The link must start with https://")


def similar_items(db: Session, user: User, name: str, tags: list[str]) -> list[dict]:
    """Items already in the library that look like this draft, on any
    platform and whether or not the caller can use it: the point is to stop
    someone rebuilding what exists. A warning for the owner, never a block."""
    query = " ".join([name, *tags])
    candidates = db.scalars(select(Item).where(Item.status.in_(("approved", "submitted"))))
    scored = [(score, item) for item in candidates if (score := items.search_score(item, query)) > 0]
    scored.sort(key=lambda pair: (-pair[0], -pair[1].uses))
    requested = items.open_access_request_item_ids(db, user)
    return [items.summary(user, item, requested) for _score, item in scored[:MAX_SIMILAR]]


def draft(db: Session, user: User, platform: str, type: str, open_url: str, instructions: str, connectors: str) -> dict:
    """A drafted card plus similar items. Saves nothing."""
    check_can_publish(user, platform)
    check_link(open_url)
    card, drafted_by = drafting.draft_card(
        ADAPTERS[platform].label, items.TYPE_LABELS[type], instructions.strip(), connectors.strip()
    )
    return {
        "draft": card,
        "drafted_by": drafted_by,
        "similar": similar_items(db, user, card["name"], card["search_tags"]),
    }
