"""Search, browse and the per-user view of an item. All of it is back end logic."""

import math
import re
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from adapters import ADAPTERS
from app.auth import can_review
from app.models import Event, Item, Request, Review, User

TYPE_LABELS = {"agent": "Agent", "prompt": "Prompt", "skill": "Skill", "plugin": "Plugin"}
DATA_LABELS = {
    "internal": "Internal data",
    "confidential": "Confidential data",
    "client": "Client or personal data",
}
RECHECK_DAYS = 90  # manual listings older than this need their owner to re-check them
NEW_DAYS = 14
STOP_WORDS = {"the", "and", "for", "with", "from", "into", "that", "this", "your", "our"}
# Ranking. An item's rating counts as if it also had this many ratings at the
# library average, so one 5-star rating cannot outrank fifty ratings of 4.6.
PRIOR_RATINGS = 10
SORT_LABELS = {"relevance": "Best match", "rating": "Top rated", "most_used": "Most used", "newest": "Newest"}


def today() -> date:
    return date.today()


def _days_since(day: date) -> int:
    return (today() - day).days


def open_access_request_item_ids(db: Session, user: User) -> set[str]:
    """Items this user has already asked for access to (and was not sent back)."""
    return set(
        db.scalars(
            select(Request.item_id).where(
                Request.kind == "access", Request.user_id == user.id, Request.status != "sent_back"
            )
        )
    )


def sent_back_note(db: Session, user: User, item: Item) -> dict | None:
    """Why this user's latest access request for the item was sent back, so
    they know what to change before asking again. None in every other case."""
    latest = db.scalars(
        select(Request)
        .where(Request.kind == "access", Request.user_id == user.id, Request.item_id == item.id)
        .order_by(Request.id.desc())
        .limit(1)
    ).first()
    if latest is None or latest.status != "sent_back" or ADAPTERS[item.platform].has_access(user, item):
        return None
    return {"note": latest.note, "decided_by": latest.decider.name if latest.decider else ""}


def action_for(user: User, item: Item, requested: set[str]) -> dict:
    """What the main button does for this user: open, copy, request or pending."""
    adapter = ADAPTERS[item.platform]
    if not adapter.has_access(user, item):
        if item.id in requested:
            return {"kind": "pending", "label": "Access requested"}
        return {"kind": "request", "label": "Request Access"}
    if item.type == "prompt":
        return {"kind": "copy", "label": "Copy Prompt"}
    return {"kind": "open", "label": f"Open in {adapter.short_label}"}


def tags_for(item: Item) -> list[dict]:
    tags = []
    if item.picked:
        tags.append({"key": "picked", "label": "Picked by curators"})
    if item.rating_count == 0 and _days_since(item.created) <= NEW_DAYS:
        tags.append({"key": "new", "label": "New"})
    if item.feed_mode == "manual" and _days_since(item.last_verified) > RECHECK_DAYS:
        tags.append({"key": "recheck", "label": "Needs re-check"})
    return tags


def summary(user: User, item: Item, requested: set[str]) -> dict:
    adapter = ADAPTERS[item.platform]
    return {
        "id": item.id,
        "name": item.name,
        "description": item.description,
        "type": item.type,
        "type_label": TYPE_LABELS[item.type],
        "platform": item.platform,
        "platform_label": adapter.label,
        "department": item.department,
        "rating": round(item.rating_sum / item.rating_count, 1) if item.rating_count else None,
        "rating_count": item.rating_count,
        "uses": item.uses,
        "has_access": adapter.has_access(user, item),
        "action": action_for(user, item, requested),
        "tags": tags_for(item),
    }


def search_score(item: Item, query: str) -> int:
    """Keyword match. 0 means no match; higher is a better match.
    An empty query matches everything, which is the browse list."""
    tokens = [t for t in re.split(r"[^a-z0-9]+", query.lower()) if len(t) > 2 and t not in STOP_WORDS]
    if not tokens:
        return 1
    text = " ".join(
        [
            item.name,
            item.description,
            item.department,
            TYPE_LABELS[item.type],
            ADAPTERS[item.platform].label,
            *item.search_tags,
            *item.good_for,
        ]
    ).lower()
    hits = sum(1 for t in tokens if t in text)
    return hits if hits >= (len(tokens) + 1) // 2 else 0


def library_average_rating(db: Session) -> float:
    """The average of every rating given to an approved item. 0 if there are none."""
    total, count = db.execute(
        select(func.sum(Item.rating_sum), func.sum(Item.rating_count)).where(Item.status == "approved")
    ).one()
    return total / count if count else 0.0


def bayesian_rating(item: Item, average: float) -> float:
    """The item's rating pulled toward the library average. The fewer ratings
    it has, the closer it stays to the average; an unrated item sits on it."""
    return (PRIOR_RATINGS * average + item.rating_sum) / (PRIOR_RATINGS + item.rating_count)


def blended_score(item: Item, average: float) -> float:
    """One number for the default order: the Bayesian rating (0 to 5) plus one
    point for every tenfold increase in use. A starting point, not a settled formula."""
    return bayesian_rating(item, average) + math.log10(1 + item.uses)


def list_items(
    db: Session, user: User, q: str = "", type: str = "", platform: str = "", only_mine: bool = True, sort: str = "relevance"
) -> dict:
    query = select(Item).where(Item.status == "approved")
    if type:
        query = query.where(Item.type == type)
    if platform:
        query = query.where(Item.platform == platform)

    # The database filters; the keyword scoring runs here in Python, which is
    # fine for a catalog of this size and is replaced by ranking in Stage 4.
    matched = [(score, item) for item in db.scalars(query) if (score := search_score(item, q)) > 0]

    # "Only AI tools I can use" is about the platform, so an item that needs
    # an extra group still shows, with a Request Access button.
    visible = [(s, i) for s, i in matched if not only_mine or ADAPTERS[i.platform].has_access(user)]

    # All ordering happens here. Every sort uses the blended score to break ties.
    average = library_average_rating(db)
    orders = {
        # Best match first, then curator picks, then the blended score.
        "relevance": lambda pair: (-pair[0], not pair[1].picked, -blended_score(pair[1], average)),
        # Rated items first, by Bayesian rating. Unrated items go last: under
        # "Top rated", an item nobody has rated in the middle reads as a mistake.
        "rating": lambda pair: (
            pair[1].rating_count == 0,
            -bayesian_rating(pair[1], average),
            -blended_score(pair[1], average),
        ),
        "most_used": lambda pair: (-pair[1].uses, -blended_score(pair[1], average)),
        "newest": lambda pair: (-pair[1].created.toordinal(), -blended_score(pair[1], average)),
    }
    visible.sort(key=orders[sort])

    recent: list[Item] = []
    used = db.scalars(
        select(Item)
        .join(Event, Event.item_id == Item.id)
        .where(Event.user_id == user.id, Item.status == "approved")
        .order_by(Event.at.desc(), Event.id.desc())
    )
    for item in used:
        if item not in recent:
            recent.append(item)
        if len(recent) == 4:
            break

    requested = open_access_request_item_ids(db, user)
    return {
        "items": [summary(user, i, requested) for _, i in visible],
        "sort": sort,
        "sorts": [{"key": key, "label": label} for key, label in SORT_LABELS.items()],
        "hidden_count": len(matched) - len(visible),
        "recent": [summary(user, i, requested) for i in recent],
    }


def find_visible_item(db: Session, user: User, item_id: str) -> Item | None:
    """The item, if this user may see it. Listings that are not approved
    yet are visible only to curators and owners."""
    item = db.get(Item, item_id)
    if item is None:
        return None
    if item.status != "approved" and not can_review(user):
        return None
    return item


def detail(db: Session, user: User, item: Item) -> dict:
    """Full listing: the summary plus assets, comments and this user's own review."""
    newest_first = sorted(item.reviews, key=lambda r: (r.created_at, r.id), reverse=True)
    mine = next((r for r in item.reviews if r.user_id == user.id), None)
    return {
        **summary(user, item, open_access_request_item_ids(db, user)),
        "status": item.status,
        "owner": item.owner.name,
        "version": item.version,
        "updated": item.updated.isoformat(),
        "last_verified": item.last_verified.isoformat(),
        "feed_label": "Live feed" if item.feed_mode == "live" else "Manual listing",
        "data_label": DATA_LABELS[item.data_sensitivity],
        "access_group": ADAPTERS[item.platform].group_for(item),
        "good_for": item.good_for,
        "how_to": item.how_to,
        "assets": [{"kind": a.kind, "content": a.content} for a in item.assets],
        "comments": [{"name": r.user.name, "stars": r.stars, "comment": r.comment} for r in newest_first if r.comment],
        "my_review": {"stars": mine.stars, "comment": mine.comment} if mine else None,
        "sent_back": sent_back_note(db, user, item),
    }


def save_review(db: Session, user: User, item: Item, stars: int, comment: str) -> None:
    """One review per user per item: a second one replaces the first."""
    comment = comment.strip()
    existing = next((r for r in item.reviews if r.user_id == user.id), None)
    if existing:
        item.rating_sum += stars - existing.stars
        existing.stars = stars
        existing.comment = comment
    else:
        item.reviews.append(Review(user_id=user.id, stars=stars, comment=comment))
        item.rating_sum += stars
        item.rating_count += 1
    db.commit()


def request_access(db: Session, user: User, item: Item) -> None:
    """Records that this user wants access. It only joins the curator's
    queue: granting access stays a manual step for a Platform Admin."""
    if item.id in open_access_request_item_ids(db, user):
        return  # asking twice does not create a second request
    db.add(Request(kind="access", item_id=item.id, user_id=user.id))
    db.commit()


def use_item(db: Session, user: User, item: Item) -> dict:
    """Records the use and returns what the front end needs to act on it:
    the text to copy for a prompt, or the link to open for anything else."""
    is_prompt = item.type == "prompt"
    db.add(Event(user_id=user.id, item_id=item.id, action="copy" if is_prompt else "open"))
    item.uses += 1
    db.commit()
    if is_prompt:
        text = next(a.content for a in item.assets if a.kind == "Prompt text")
        return {"kind": "copy", "text": text, "url": None}
    return {"kind": "open", "text": None, "url": ADAPTERS[item.platform].open_link(item)}
