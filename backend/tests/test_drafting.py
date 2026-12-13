"""The rules path of the drafting step, tested directly (no web request)."""

from app import drafting

CONTRACT = (
    "You review contract drafts. Compare each clause with the standard clause set. "
    "List clauses that are missing, changed or unusual. Do not give legal advice about the contract."
)


def test_name_comes_from_the_role_when_instructions_say_you_are_a():
    text = "You are a cash flow analyst that explains variances. Compare forecast with actuals."
    assert drafting.draft_by_rules("Agent", text)["name"] == "Cash Flow Analyst"


def test_name_comes_from_the_first_sentence_otherwise():
    assert drafting.draft_by_rules("Agent", CONTRACT)["name"] == "Review Contract Drafts"


def test_a_title_on_its_own_first_line_becomes_the_name():
    text = "Onboarding Buddy\nYou are an assistant who helps new joiners in their first week."
    card = drafting.draft_by_rules("Agent", text)
    assert card["name"] == "Onboarding Buddy"
    assert card["description"].startswith("This agent is an assistant who helps new joiners")


def test_description_is_the_first_two_sentences_reworded_about_the_item():
    card = drafting.draft_by_rules("Agent", CONTRACT)
    assert card["description"] == (
        "This agent will review contract drafts. Compare each clause with the standard clause set."
    )


def test_tags_are_the_most_repeated_meaningful_words():
    tags = drafting.draft_by_rules("Agent", CONTRACT)["search_tags"]
    assert set(tags[:2]) == {"clause", "contract"}  # each appears twice, the rest once
    assert len(tags) <= drafting.MAX_TAGS
    assert "the" not in tags and "you" not in tags


def test_good_for_and_how_to_are_left_for_the_owner():
    card = drafting.draft_by_rules("Agent", CONTRACT)
    assert card["good_for"] == [] and card["how_to"] == []


def test_long_text_is_cut_to_fit_the_card():
    text = "You " + "summarise very long quarterly performance reports thoroughly " * 40 + "."
    card = drafting.draft_by_rules("Skill", text)
    assert len(card["name"]) <= drafting.MAX_NAME + 3
    assert len(card["description"]) <= drafting.MAX_DESCRIPTION + 3
    assert card["description"].endswith("...")


def test_text_with_no_usable_words_still_gets_a_name():
    assert drafting.draft_by_rules("Prompt", "!!! ??? ... --- !!! ??? ...")["name"] == "New Prompt"


def test_draft_card_reports_the_rules_path():
    card, drafted_by = drafting.draft_card("M365 Copilot", "Agent", CONTRACT)
    assert drafted_by == "rules"
    assert card["name"]


# ---- The model path. The real model is never called in tests. ----


def test_without_a_key_the_model_is_not_called(monkeypatch):
    monkeypatch.setattr(drafting.settings, "draft_api_key", "")
    monkeypatch.setattr(drafting, "draft_by_model", lambda *args: 1 / 0)
    assert drafting.draft_card("M365 Copilot", "Agent", CONTRACT)[1] == "rules"


def test_with_a_key_the_model_draft_is_used(monkeypatch):
    monkeypatch.setattr(drafting.settings, "draft_api_key", "test-key")
    model_card = {"name": "Contract Checker", "description": "d", "good_for": ["a"], "how_to": ["b"], "search_tags": ["c"]}
    monkeypatch.setattr(drafting, "draft_by_model", lambda *args: model_card)
    assert drafting.draft_card("M365 Copilot", "Agent", CONTRACT) == (model_card, "model")


def test_when_the_model_call_fails_the_rules_draft_is_returned(monkeypatch):
    def fail(*args):
        raise TimeoutError("took longer than 20 seconds")

    monkeypatch.setattr(drafting.settings, "draft_api_key", "test-key")
    monkeypatch.setattr(drafting, "draft_by_model", fail)
    card, drafted_by = drafting.draft_card("M365 Copilot", "Agent", CONTRACT)
    assert drafted_by == "rules"
    assert card["name"] == "Review Contract Drafts"


class _FakeMessages:
    def __init__(self, reply):
        self.reply, self.sent = reply, None

    def parse(self, **request):
        self.sent = request
        return self.reply


def _fake_client(monkeypatch, parsed, stop_reason="end_turn"):
    import types

    import anthropic

    messages = _FakeMessages(types.SimpleNamespace(stop_reason=stop_reason, parsed_output=parsed))
    monkeypatch.setattr(anthropic, "Anthropic", lambda **options: types.SimpleNamespace(messages=messages))
    return messages


def test_the_model_reply_is_cut_to_fit_the_card(monkeypatch):
    reply = drafting._ModelDraft(
        name="N" * 300,
        description="Checks contracts. " * 40,
        good_for=[f"task {n}" for n in range(9)] + ["  "],
        how_to=["Open it", ""],
        search_tags=["Contracts", "LEGAL"],
    )
    messages = _fake_client(monkeypatch, reply)
    card = drafting.draft_by_model("M365 Copilot", "Agent", CONTRACT, "")
    assert len(card["name"]) <= drafting.MAX_NAME + 3
    assert len(card["description"]) <= drafting.MAX_DESCRIPTION + 3
    assert len(card["good_for"]) == drafting.MAX_LINES
    assert card["how_to"] == ["Open it"]
    assert card["search_tags"] == ["contracts", "legal"]
    # The pasted text travels as marked-off material in the user message, not as the system prompt.
    assert CONTRACT in messages.sent["messages"][0]["content"]
    assert CONTRACT not in messages.sent["system"]


def test_a_refusal_or_empty_reply_from_the_model_falls_back_to_rules(monkeypatch):
    monkeypatch.setattr(drafting.settings, "draft_api_key", "test-key")
    _fake_client(monkeypatch, None, stop_reason="refusal")
    assert drafting.draft_card("M365 Copilot", "Agent", CONTRACT)[1] == "rules"
