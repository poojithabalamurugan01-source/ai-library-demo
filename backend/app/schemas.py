"""Pydantic models for what the API returns."""

from typing import Literal

from pydantic import BaseModel, Field


class PlatformAccess(BaseModel):
    key: str
    label: str
    has_access: bool


class Me(BaseModel):
    id: str
    name: str
    first_name: str
    role: str
    role_label: str
    can_review: bool
    platforms: list[PlatformAccess]


ItemType = Literal["agent", "prompt", "skill", "plugin"]


class Action(BaseModel):
    kind: Literal["open", "copy", "request", "pending"]
    label: str


class Tag(BaseModel):
    key: str
    label: str


class ItemSummary(BaseModel):
    id: str
    name: str
    description: str
    type: ItemType
    type_label: str
    platform: str
    platform_label: str
    department: str
    rating: float | None
    rating_count: int
    uses: int
    has_access: bool
    action: Action
    tags: list[Tag]


class ItemList(BaseModel):
    items: list[ItemSummary]
    hidden_count: int  # matches on platforms the user can't use, left out by only_mine
    recent: list[ItemSummary]


class Asset(BaseModel):
    kind: str
    content: str


class Comment(BaseModel):
    name: str
    stars: int
    comment: str


class MyReview(BaseModel):
    stars: int
    comment: str


class ItemDetail(ItemSummary):
    status: str
    owner: str
    version: str
    updated: str
    last_verified: str
    feed_label: str
    data_label: str
    access_group: str
    good_for: list[str]
    how_to: list[str]
    assets: list[Asset]
    comments: list[Comment]
    my_review: MyReview | None


class ReviewIn(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)


class RequestItem(BaseModel):
    id: str
    name: str
    description: str
    type: ItemType
    type_label: str
    platform: str
    platform_label: str
    department: str
    owner: str
    data_label: str
    connectors: str


class RequestView(BaseModel):
    id: str
    kind: Literal["publish", "access"]
    kind_label: str
    status: Literal["pending", "approved", "sent_back"]
    status_label: str
    created: str
    requested_by: str
    decided_by: str | None
    note: str
    needs_owner_signoff: bool
    access_group: str | None
    item: RequestItem


class QueueCounts(BaseModel):
    waiting: int
    waiting_for_grant: int
    sent_back: int


class RequestQueue(BaseModel):
    waiting: list[RequestView]
    decided: list[RequestView]
    counts: QueueCounts


class DecisionIn(BaseModel):
    decision: Literal["approve", "send_back"]
    note: str = Field(default="", max_length=1000)


class UseResult(BaseModel):
    kind: Literal["open", "copy"]
    url: str | None  # set when kind is open
    text: str | None  # set when kind is copy


class Choice(BaseModel):
    key: str
    label: str


class PublishOptions(BaseModel):
    platforms: list[Choice]  # only the platforms the caller can use
    types: list[Choice]
    departments: list[Choice]
    data_sensitivities: list[Choice]


class DraftIn(BaseModel):
    platform: str
    type: ItemType
    open_url: str = Field(default="", max_length=2000)
    instructions: str = Field(min_length=20, max_length=8000)
    connectors: str = Field(default="", max_length=1000)


class CardDraft(BaseModel):
    name: str
    description: str
    good_for: list[str]
    how_to: list[str]
    search_tags: list[str]


class DraftOut(BaseModel):
    draft: CardDraft
    drafted_by: Literal["model", "rules"]  # which path wrote it, so the screen can say
    similar: list[ItemSummary]  # at most 3, from any platform
