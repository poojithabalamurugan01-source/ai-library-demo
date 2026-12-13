"""The curator's queue: publish requests and access requests in one list."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters import ADAPTERS
from app import items
from app.models import Request, User, utcnow


def _status_label(request: Request) -> str:
    if request.status == "pending":
        return "Waiting"
    if request.status == "sent_back":
        return "Sent back"
    # Approving access is not the same as granting it: a Platform Admin
    # still has to add the person to the group.
    return "Approved, waiting for grant" if request.kind == "access" else "Approved and published"


def request_view(request: Request) -> dict:
    item = request.item
    adapter = ADAPTERS[item.platform]
    is_publish = request.kind == "publish"
    connectors = next((a.content for a in item.assets if a.kind == "Connectors needed"), "None")
    return {
        "id": str(request.id),
        "kind": request.kind,
        "kind_label": "Publish request" if is_publish else "Access request",
        "status": request.status,
        "status_label": _status_label(request),
        "created": request.created_at.date().isoformat(),
        "requested_by": request.user.name,
        "decided_by": request.decider.name if request.decider else None,
        "note": request.note,
        # Listings that use client data follow the same queue but are flagged.
        "needs_owner_signoff": is_publish and item.data_sensitivity == "client",
        "access_group": None if is_publish else adapter.group_for(item),
        "item": {
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "type": item.type,
            "type_label": items.TYPE_LABELS[item.type],
            "platform": item.platform,
            "platform_label": adapter.label,
            "department": item.department,
            "owner": item.owner.name,
            "data_label": items.DATA_LABELS[item.data_sensitivity],
            "connectors": connectors,
        },
    }


def queue(db: Session) -> dict:
    waiting = db.scalars(select(Request).where(Request.status == "pending").order_by(Request.created_at, Request.id)).all()
    # Most recently decided first.
    decided = db.scalars(
        select(Request).where(Request.status != "pending").order_by(Request.decided_at.desc(), Request.id.desc())
    ).all()
    return {
        "waiting": [request_view(r) for r in waiting],
        "decided": [request_view(r) for r in decided],
        "counts": {
            "waiting": len(waiting),
            "waiting_for_grant": sum(1 for r in decided if r.kind == "access" and r.status == "approved"),
            "sent_back": sum(1 for r in decided if r.status == "sent_back"),
        },
    }


def decide(db: Session, reviewer: User, request: Request, decision: str, note: str) -> None:
    """Records a person's decision. Nothing is published without one."""
    approved = decision == "approve"
    request.status = "approved" if approved else "sent_back"
    request.decided_by = reviewer.id
    request.note = note.strip()
    request.decided_at = utcnow()

    if request.kind == "publish":
        request.item.status = "approved" if approved else "sent_back"
        if approved:
            request.item.created = items.today()  # counts as new from the day it goes live
    # Approving an access request changes nothing else here: a Platform
    # Admin grants the access in the directory by hand.
    db.commit()
