from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from adapters import ADAPTERS
from app import items, publishing, review_queue
from app.auth import can_review, current_user, reviewer
from app.config import settings
from app.db import get_db
from app.models import Item, Request, User
from app.schemas import (
    DecisionIn,
    DraftIn,
    DraftOut,
    ItemDetail,
    ItemIn,
    ItemList,
    ItemType,
    Me,
    MyListing,
    PlatformAccess,
    PublishOptions,
    RequestQueue,
    ResetResult,
    ReviewIn,
    SortOrder,
    UseResult,
)
from app.seed import init_db, reset

ROLE_LABELS = {"user": "Library User", "curator": "Curator", "owner": "AI Library Owner"}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Create missing tables; in demo mode, fill an empty database with the made-up data.
    init_db(seed_if_empty=settings.demo_mode)
    yield


app = FastAPI(title="AI Library (demo)", lifespan=lifespan)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    """Shows the app is up and which kind of database it is using.
    Reports the database type and row counts only, never the connection details."""
    kinds = {"sqlite": "SQLite (local file)", "mssql": "Azure SQL"}
    dialect = db.get_bind().dialect.name
    return {
        "status": "ok",
        "database": kinds.get(dialect, dialect),
        "items": db.scalar(select(func.count()).select_from(Item)),
        "users": db.scalar(select(func.count()).select_from(User)),
    }


def approved_item(item_id: str, user: User, db: Session):
    """An item the user can see and that is live, or a 404."""
    item = items.find_visible_item(db, user, item_id)
    if item is None or item.status != "approved":
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.get("/api/me", response_model=Me)
def get_me(user: User = Depends(current_user)) -> Me:
    """Current user, role and which AI platforms they can use."""
    return Me(
        id=user.id,
        name=user.name,
        first_name=user.name.split(" ")[0],
        role=user.role,
        role_label=ROLE_LABELS[user.role],
        can_review=can_review(user),
        can_reset_demo=settings.demo_mode and user.role == "owner",
        platforms=[
            PlatformAccess(key=key, label=adapter.label, has_access=adapter.has_access(user))
            for key, adapter in ADAPTERS.items()
        ],
    )


@app.get("/api/publish/options", response_model=PublishOptions)
def get_publish_options(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """The choices the publish form offers: platforms the caller can use,
    item types, departments and data sensitivity levels."""
    return publishing.options(db, user)


@app.post("/api/items/draft", response_model=DraftOut)
def draft_item(body: DraftIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Drafts a card from pasted instructions and lists similar items already
    in the library. Saves nothing: the owner corrects the draft, then submits."""
    return publishing.draft(db, user, body.platform, body.type, body.open_url, body.instructions, body.connectors)


@app.post("/api/items", response_model=MyListing, status_code=201)
def create_item(body: ItemIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Saves a card as "submitted" and adds it to the curator's review queue."""
    return publishing.create(db, user, body)


@app.get("/api/my/items", response_model=list[MyListing])
def get_my_items(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    """The caller's own cards, whatever their status."""
    return publishing.my_items(db, user)


@app.post("/api/items/{item_id}/verify", response_model=MyListing)
def verify_item(item_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """The owner confirms a published card is still accurate. Resets its re-check date."""
    return publishing.verify(db, user, item_id)


@app.post("/api/demo/reset", response_model=ResetResult)
def reset_demo(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Puts the made-up demo data back to its starting state. Exists only in
    demo mode (current_user refuses everyone otherwise) and only for the
    AI Library Owner."""
    if user.role != "owner":
        raise HTTPException(status_code=403, detail="Only the AI Library Owner can reset the demo")
    reset(db)
    return {"status": "reset", "items": db.scalar(select(func.count()).select_from(Item))}


@app.get("/api/items", response_model=ItemList)
def get_items(
    q: str = Query(default="", max_length=200),
    type: ItemType | None = None,
    platform: str | None = None,
    only_mine: bool = True,
    sort: SortOrder = "relevance",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Search and browse approved items. An empty q returns the browse list.
    sort chooses the order: relevance (default), rating, most_used or newest."""
    if platform and platform not in ADAPTERS:
        raise HTTPException(status_code=422, detail="Unknown platform")
    return items.list_items(
        db, user, q=q, type=type or "", platform=platform or "", only_mine=only_mine, sort=sort
    )


@app.get("/api/items/{item_id}", response_model=ItemDetail)
def get_item(item_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Full listing, assets, ratings and the user's access to it."""
    item = items.find_visible_item(db, user, item_id)
    if item is None:
        # Same answer for "does not exist" and "not yours to see".
        raise HTTPException(status_code=404, detail="Item not found")
    return items.detail(db, user, item)


@app.post("/api/items/{item_id}/open", response_model=UseResult)
def post_open(item_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Records the use and returns the platform link, or the prompt text to copy."""
    item = approved_item(item_id, user, db)
    if not ADAPTERS[item.platform].has_access(user, item):
        raise HTTPException(status_code=403, detail="You do not have access to this item yet")
    return items.use_item(db, user, item)


@app.post("/api/items/{item_id}/reviews", response_model=ItemDetail)
def post_review(
    item_id: str, review: ReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    """Adds this user's rating and comment, or replaces the one they gave before."""
    item = approved_item(item_id, user, db)
    items.save_review(db, user, item, review.stars, review.comment)
    return items.detail(db, user, item)


@app.post("/api/items/{item_id}/access-requests", response_model=ItemDetail)
def post_access_request(item_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Asks for access to the item. A curator reviews the request."""
    item = approved_item(item_id, user, db)
    if ADAPTERS[item.platform].has_access(user, item):
        raise HTTPException(status_code=409, detail="You already have access")
    items.request_access(db, user, item)
    return items.detail(db, user, item)


@app.get("/api/requests", response_model=RequestQueue)
def get_requests(user: User = Depends(reviewer), db: Session = Depends(get_db)) -> dict:
    """The review queue. Curators and owners only."""
    return review_queue.queue(db)


@app.post("/api/requests/{request_id}/decision", response_model=RequestQueue)
def post_decision(
    request_id: int, body: DecisionIn, user: User = Depends(reviewer), db: Session = Depends(get_db)
) -> dict:
    """Approve or send back a request. Curators and owners only."""
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.status != "pending":
        raise HTTPException(status_code=409, detail="This request was already decided")
    if body.decision == "send_back" and not body.note.strip():
        raise HTTPException(status_code=422, detail="Add a note so the requester knows what to change")
    review_queue.decide(db, user, request, body.decision, body.note)
    return review_queue.queue(db)


def mount_frontend(target: FastAPI, directory: Path) -> bool:
    """Serves the built React files, so the whole app is one deployment with
    one URL. Called after the API routes are defined so /api always wins.
    Does nothing when there is no build (local development uses Vite)."""
    if not (directory / "index.html").is_file():
        return False
    target.mount("/", StaticFiles(directory=directory, html=True), name="frontend")
    return True


mount_frontend(app, Path(__file__).parent.parent / "static")
