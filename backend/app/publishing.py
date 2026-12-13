"""Adding a card to the library by hand: the publish form's back end.

See docs/publish-form-design.md. This file grows one step at a time;
step 1 is the choices the form offers, step 2 the draft and similar items,
step 3 saving a card, step 5 the owner's own listings and re-checks.
"""

from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters import ADAPTERS
from app import drafting, items
from app.models import Item, ItemAsset, Request, User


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


STATUS_LABELS = {
    "draft": "Draft",
    "submitted": "Waiting for review",
    "approved": "Published",
    "sent_back": "Sent back",
}


def needs_recheck(item: Item) -> bool:
    """A published, hand-entered card whose owner has not confirmed it lately."""
    stale = (items.today() - item.last_verified).days > items.RECHECK_DAYS
    return item.status == "approved" and item.feed_mode == "manual" and stale


def my_listing(db: Session, item: Item) -> dict:
    note = ""
    if item.status == "sent_back":
        last = db.scalars(
            select(Request)
            .where(Request.item_id == item.id, Request.kind == "publish", Request.status == "sent_back")
            .order_by(Request.decided_at.desc(), Request.id.desc())
        ).first()
        note = last.note if last else ""
    return {
        "id": item.id,
        "name": item.name,
        "platform_label": ADAPTERS[item.platform].label,
        "type_label": items.TYPE_LABELS[item.type],
        "status": item.status,
        "status_label": STATUS_LABELS[item.status],
        "curator_note": note,
        "last_verified": item.last_verified.isoformat(),
        "needs_recheck": needs_recheck(item),
    }


def _clean(lines: list[str]) -> list[str]:
    return [line.strip() for line in lines if line.strip()]


def create(db: Session, user: User, card) -> dict:
    """Saves a submitted card and puts it in the curator's queue. It is not
    visible on Find until a curator approves it."""
    check_can_publish(user, card.platform)
    check_link(card.open_url)
    today = items.today()
    item = Item(
        id=str(uuid4()),
        name=card.name.strip(),
        description=card.description.strip(),
        type=card.type,
        platform=card.platform,
        open_url=card.open_url.strip() or None,
        owner_id=user.id,
        department=card.department.strip(),
        data_sensitivity=card.data_sensitivity,
        version="1.0",
        status="submitted",
        feed_mode="manual",  # typed in by a person; "live" is for an API feed
        last_verified=today,
        created=today,
        updated=today,
        good_for=_clean(card.good_for),
        how_to=_clean(card.how_to),
        search_tags=[tag.lower() for tag in _clean(card.search_tags)],
    )
    # The portable parts, under the names the detail panel and the queue read.
    kind = "Prompt text" if card.type == "prompt" else "Instructions"
    item.assets.append(ItemAsset(kind=kind, content=card.instructions.strip(), position=0))
    if card.connectors.strip():
        item.assets.append(ItemAsset(kind="Connectors needed", content=card.connectors.strip(), position=1))
    db.add(item)
    db.add(Request(kind="publish", item_id=item.id, user_id=user.id))
    db.commit()
    return my_listing(db, item)


def my_items(db: Session, user: User) -> list[dict]:
    """The caller's own cards in every status, newest first."""
    mine = db.scalars(select(Item).where(Item.owner_id == user.id).order_by(Item.created.desc(), Item.name))
    return [my_listing(db, item) for item in mine]


def verify(db: Session, user: User, item_id: str) -> dict:
    """The owner confirms the card still describes the agent."""
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the owner can confirm a listing")
    if item.status != "approved":
        raise HTTPException(status_code=409, detail="Only a published listing can be confirmed")
    item.last_verified = items.today()
    db.commit()
    return my_listing(db, item)
