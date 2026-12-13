"""The six tables from the design document.

Every table is platform-neutral. The one exception is items.platform_details,
a flexible field for anything specific to one platform, so adding a fourth
platform needs no change here.

Text columns that are keys or get searched have a length, because Azure SQL
cannot index an unlimited-length column.
"""

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    """Times are stored in UTC without a time zone attached, because SQLite
    hands them back that way and mixing the two kinds breaks comparisons."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    role: Mapped[str] = mapped_column(String(20), default="user")  # user, curator or owner
    # Directory groups the user is in. Comes from Entra ID once sign-in is on.
    platform_access: Mapped[list] = mapped_column(JSON, default=list)

    __table_args__ = (CheckConstraint("role IN ('user', 'curator', 'owner')", name="ck_users_role"),)

    @property
    def groups(self) -> list:
        return self.platform_access


class Item(Base):
    __tablename__ = "items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    description: Mapped[str] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(20))  # agent, prompt, skill or plugin
    platform: Mapped[str] = mapped_column(String(40))  # an adapter key, e.g. copilot
    open_url: Mapped[str | None] = mapped_column(String(2000))
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    department: Mapped[str] = mapped_column(String(100))
    data_sensitivity: Mapped[str] = mapped_column(String(20), default="internal")
    version: Mapped[str] = mapped_column(String(20), default="1.0")
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    feed_mode: Mapped[str] = mapped_column(String(10), default="manual")
    picked: Mapped[bool] = mapped_column(Boolean, default=False)  # "Picked by curators"
    last_verified: Mapped[date] = mapped_column(Date, default=date.today)
    platform_details: Mapped[dict] = mapped_column(JSON, default=dict)  # the flexible field

    # What the detail panel shows.
    good_for: Mapped[list] = mapped_column(JSON, default=list)
    how_to: Mapped[list] = mapped_column(JSON, default=list)
    search_tags: Mapped[list] = mapped_column(JSON, default=list)
    created: Mapped[date] = mapped_column(Date, default=date.today)
    updated: Mapped[date] = mapped_column(Date, default=date.today)

    # Running totals, kept on the item so lists don't recount on every search.
    rating_sum: Mapped[float] = mapped_column(Float, default=0)
    rating_count: Mapped[int] = mapped_column(Integer, default=0)
    uses: Mapped[int] = mapped_column(Integer, default=0)

    owner: Mapped[User] = relationship()
    assets: Mapped[list["ItemAsset"]] = relationship(
        back_populates="item", cascade="all, delete-orphan", order_by="ItemAsset.position"
    )
    reviews: Mapped[list["Review"]] = relationship(back_populates="item", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("type IN ('agent', 'prompt', 'skill', 'plugin')", name="ck_items_type"),
        CheckConstraint("status IN ('draft', 'submitted', 'approved', 'sent_back')", name="ck_items_status"),
        CheckConstraint("feed_mode IN ('manual', 'live')", name="ck_items_feed_mode"),
        CheckConstraint("data_sensitivity IN ('internal', 'confidential', 'client')", name="ck_items_data"),
    )


class ItemAsset(Base):
    """The portable parts: prompt text, skill instructions, connectors needed."""

    __tablename__ = "item_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), index=True)
    kind: Mapped[str] = mapped_column(String(60))
    content: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0)

    item: Mapped[Item] = relationship(back_populates="assets")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    stars: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    item: Mapped[Item] = relationship(back_populates="reviews")
    user: Mapped[User] = relationship()

    __table_args__ = (
        UniqueConstraint("item_id", "user_id", name="uq_reviews_one_per_user_per_item"),
        CheckConstraint("stars BETWEEN 1 AND 5", name="ck_reviews_stars"),
    )


class Request(Base):
    """One queue for the curator: publish requests and access requests."""

    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(20))  # publish or access
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    decided_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)

    item: Mapped[Item] = relationship()
    user: Mapped[User] = relationship(foreign_keys=[user_id])
    decider: Mapped[User | None] = relationship(foreign_keys=[decided_by])

    __table_args__ = (
        CheckConstraint("kind IN ('publish', 'access')", name="ck_requests_kind"),
        CheckConstraint("status IN ('pending', 'approved', 'sent_back')", name="ck_requests_status"),
    )


class Event(Base):
    """Searches, opens and copies. Feeds Recently used, use counts and suggestions."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    item_id: Mapped[str | None] = mapped_column(ForeignKey("items.id"))  # empty for a search
    action: Mapped[str] = mapped_column(String(20))  # search, open or copy
    query: Mapped[str | None] = mapped_column(String(200))
    at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    __table_args__ = (CheckConstraint("action IN ('search', 'open', 'copy')", name="ck_events_action"),)
