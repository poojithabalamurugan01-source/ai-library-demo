"""Adding a card to the library by hand: the publish form's back end.

See docs/publish-form-design.md. This file grows one step at a time;
step 1 is the choices the form offers.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters import ADAPTERS
from app import items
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
