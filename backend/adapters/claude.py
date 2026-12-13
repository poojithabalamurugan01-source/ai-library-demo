from adapters.base import PlatformAdapter


class ClaudeAdapter(PlatformAdapter):
    key = "claude"
    label = "Claude"
    short_label = "Claude"
    access_group = "SG-AI-Claude-Users"
    # Made-up address for the demo. The real one is set when the platform is connected.
    link_template = "https://example.com/claude/{type}s/{id}"
