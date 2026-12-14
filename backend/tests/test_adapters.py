from types import SimpleNamespace

from adapters import ADAPTERS
from adapters.base import PlatformAdapter


def test_there_is_one_adapter_per_platform():
    assert list(ADAPTERS) == ["copilot", "claude", "chatgpt"]
    assert all(isinstance(a, PlatformAdapter) for a in ADAPTERS.values())


def test_every_adapter_does_the_four_jobs():
    user = SimpleNamespace(groups=["SG-AI-Claude-Users"])
    item = SimpleNamespace(id="x1", type="agent", open_url=None, platform_details={})
    for key, adapter in ADAPTERS.items():
        assert adapter.has_access(user) is (key == "claude")
        # No link of its own: it opens the library's own "would open here" page.
        assert adapter.open_link(item) == "/?opening=x1"
        # Manual mode: no API access yet, so nothing comes from the platform.
        assert adapter.list_items() == []
        assert adapter.fetch_item("x1") is None


def test_a_listing_can_carry_its_own_link():
    item = SimpleNamespace(id="x1", type="agent", open_url="https://example.com/my-agent", platform_details={})
    assert ADAPTERS["copilot"].open_link(item) == "https://example.com/my-agent"


def test_an_item_can_need_its_own_group():
    item = SimpleNamespace(platform_details={"access_group": "SG-Special"})
    adapter = ADAPTERS["copilot"]
    assert adapter.group_for(item) == "SG-Special"
    assert adapter.has_access(SimpleNamespace(groups=["SG-AI-Copilot-Users"]), item) is False
    assert adapter.has_access(SimpleNamespace(groups=["SG-Special"]), item) is True
