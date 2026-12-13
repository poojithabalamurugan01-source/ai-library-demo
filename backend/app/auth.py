"""Works out who is calling. Every endpoint depends on this."""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User

REVIEW_ROLES = {"curator", "owner"}
DEFAULT_USER_ID = "u1"


def current_user(x_demo_user: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not settings.demo_mode:
        # Entra ID sign-in through App Service authentication arrives in Stage 5.
        raise HTTPException(status_code=401, detail="Sign-in is not configured")
    user = db.get(User, x_demo_user or DEFAULT_USER_ID)
    if user is None:
        raise HTTPException(status_code=401, detail="Unknown user")
    return user


def can_review(user: User) -> bool:
    return user.role in REVIEW_ROLES


def reviewer(user: User = Depends(current_user)) -> User:
    """Use as a dependency on endpoints only curators and owners may call."""
    if not can_review(user):
        raise HTTPException(status_code=403, detail="Only curators and owners can do this")
    return user
