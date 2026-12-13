"""The one interface the rest of the app uses to talk about a platform.

Each adapter has the four jobs from the design document. Every platform
starts in manual mode: owners type listings in through the library, so
list_items and fetch_item return nothing. When a platform gives API access,
only those two functions in that platform's file are filled in, and its
listings can switch to a live feed.
"""


class PlatformAdapter:
    key: str
    label: str
    short_label: str
    access_group: str  # directory group whose members can use the platform
    link_template: str  # where an item opens on this platform

    def group_for(self, item=None) -> str:
        """The group a user needs: the item's own group if it has one,
        otherwise the platform's general users group."""
        if item is not None and item.platform_details.get("access_group"):
            return item.platform_details["access_group"]
        return self.access_group

    def has_access(self, user, item=None) -> bool:
        """Can this user use this platform (or this particular item on it)?"""
        return self.group_for(item) in user.groups

    def open_link(self, item) -> str:
        """The URL that opens this item on its platform. A listing can carry
        its own link (pasted by its owner); otherwise one is built."""
        return item.open_url or self.link_template.format(type=item.type, id=item.id)

    def list_items(self) -> list[dict]:
        """What items exist on the platform? Empty until there is API access."""
        return []

    def fetch_item(self, platform_item_id: str) -> dict | None:
        """This item's current details on the platform. None until there is API access."""
        return None
