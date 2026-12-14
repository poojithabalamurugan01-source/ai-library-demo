"""Pydantic models for what the API returns."""

from typing import Annotated, Literal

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
    can_reset_demo: bool
    platforms: list[PlatformAccess]


ItemType = Literal["agent", "prompt", "skill", "plugin"]
SortOrder = Literal["relevance", "rating", "most_used", "newest"]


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


class SortChoice(BaseModel):
    key: SortOrder
    label: str


class ItemList(BaseModel):
    items: list[ItemSummary]
    sort: SortOrder
    sorts: list[SortChoice]  # the choices the sort control offers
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


class SentBack(BaseModel):
    note: str
    decided_by: str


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
    sent_back: SentBack | None  # the caller's last access request, if it was sent back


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


Line = Annotated[str, Field(max_length=200)]
DataSensitivity = Literal["internal", "confidential", "client"]


class ItemIn(BaseModel):
    """A card as its owner submits it. Everything else (owner, status,
    dates, counts) is set by the back end."""

    platform: str
    type: ItemType
    open_url: str = Field(default="", max_length=2000)
    name: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=2000)
    department: str = Field(min_length=2, max_length=100)
    data_sensitivity: DataSensitivity  # always chosen by a person, never drafted
    good_for: list[Line] = Field(default=[], max_length=8)
    how_to: list[Line] = Field(default=[], max_length=8)
    search_tags: list[Line] = Field(default=[], max_length=10)
    instructions: str = Field(min_length=20, max_length=8000)
    connectors: str = Field(default="", max_length=1000)


class MyListing(BaseModel):
    id: str
    name: str
    platform_label: str
    type_label: str
    status: Literal["draft", "submitted", "approved", "sent_back"]
    status_label: str
    curator_note: str  # why it was sent back; empty otherwise
    last_verified: str
    needs_recheck: bool


class ResetResult(BaseModel):
    status: str
    items: int
