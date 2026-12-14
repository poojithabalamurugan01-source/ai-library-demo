from adapters.base import PlatformAdapter


class ClaudeAdapter(PlatformAdapter):
    key = "claude"
    label = "Claude"
    short_label = "Claude"
    access_group = "SG-AI-Claude-Users"
    # The demo items are made up, so this opens a page inside the library that says
    # where the item would open. The real address is set when the platform is connected.
    link_template = "/?opening={id}"
