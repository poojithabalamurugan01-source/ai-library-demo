"""Drafts a library card from the instructions an owner pastes in.

See docs/publish-form-design.md, "The drafting step". There are two paths:

- rules: plain text handling, no outside service. Always available.
- model: a language model writes the draft. Added in step 6, behind a key.

The draft is a starting point for a person to correct. Nothing here saves
anything, and the pasted text is treated as plain text only.
"""

import re
from collections import Counter

MAX_NAME = 60
MAX_DESCRIPTION = 300
MAX_TAGS = 5

# Words too common to be useful as search tags.
_COMMON = set(
    """
    about above after again against also always among another any are because been before being below
    between both but can cannot could did does doing done down during each either else end every few
    first for from further give given had has have having her here hers him his how however into its
    itself just keep less let like list make many may might more most much must never not now off once
    one only onto other our ours out over own per same shall she should show some such than that the
    their theirs them then there these they this those through too under until use used user users
    using very was were what when where which while who whom why will with within without would you
    your yours and each ask asks tell answer answers reply write writes written short clear include
    includes start starts end ends step steps please
    """.split()
)


def _sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", flat) if s.strip()]


def _clip(text: str, limit: int) -> str:
    """Cuts at a word boundary so a draft never ends mid-word."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def _name(text: str, type_label: str) -> str:
    # "You are a contract reviewer that ..." -> "Contract Reviewer"
    role = re.search(r"\byou are (?:an?|the)\s+([^.,;:\n]+)", text, flags=re.IGNORECASE)
    if role:
        phrase = re.split(r"\b(?:that|who|which|and|for|to)\b", role.group(1), flags=re.IGNORECASE)[0]
        words = phrase.split()[:5]
    else:
        # "You review contract drafts." -> "Review Contract Drafts"
        first = _sentences(text)[0] if _sentences(text) else ""
        words = re.sub(r"^you\s+", "", first, flags=re.IGNORECASE).rstrip(".!?").split()[:5]
    name = " ".join(w.strip("\"'()").capitalize() for w in words if w.strip("\"'()"))
    return _clip(name, MAX_NAME) or f"New {type_label}"


def _description(text: str, type_label: str) -> str:
    """The first two sentences, turned from "You ..." into "This agent ..."."""
    first_two = " ".join(_sentences(text)[:2])
    thing = f"This {type_label.lower()}"
    first_two = re.sub(r"^you are\b", f"{thing} is", first_two, flags=re.IGNORECASE)
    first_two = re.sub(r"^you\b", f"{thing} will", first_two, flags=re.IGNORECASE)
    return _clip(first_two, MAX_DESCRIPTION)


def _tags(text: str) -> list[str]:
    """The most repeated meaningful words, most frequent first."""
    words = [w for w in re.findall(r"[a-z][a-z-]{3,}", text.lower()) if w not in _COMMON]
    return [word for word, _count in Counter(words).most_common(MAX_TAGS)]


def _split_title(text: str) -> tuple[str, str]:
    """Owners often paste a title on its own first line. If the first line
    looks like one (short, no full stop, more text below), use it as the name."""
    first, _, rest = text.strip().partition("\n")
    first = first.strip().lstrip("#").strip()
    looks_like_title = 0 < len(first) <= MAX_NAME and len(first.split()) <= 8 and first[-1] not in ".!?:,;"
    return (first, rest.strip()) if looks_like_title and rest.strip() else ("", text)


def draft_by_rules(type_label: str, instructions: str) -> dict:
    title, body = _split_title(instructions)
    return {
        "name": title or _name(body, type_label),
        "description": _description(body, type_label),
        # What it is good for and how to use it need judgement: left for the owner.
        "good_for": [],
        "how_to": [],
        "search_tags": _tags(instructions),
    }


def draft_card(platform_label: str, type_label: str, instructions: str, connectors: str = "") -> tuple[dict, str]:
    """Returns the draft and which path wrote it ("rules" or, from step 6, "model")."""
    return draft_by_rules(type_label, instructions), "rules"
