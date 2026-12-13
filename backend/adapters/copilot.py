from adapters.base import PlatformAdapter


class CopilotAdapter(PlatformAdapter):
    key = "copilot"
    label = "M365 Copilot"
    short_label = "Copilot"
    access_group = "SG-AI-Copilot-Users"
    # Made-up address for the demo. The real one is set when the platform is connected.
    link_template = "https://example.com/copilot/{type}s/{id}"
