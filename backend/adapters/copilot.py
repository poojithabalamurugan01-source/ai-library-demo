from adapters.base import PlatformAdapter


class CopilotAdapter(PlatformAdapter):
    key = "copilot"
    label = "M365 Copilot"
    short_label = "Copilot"
    access_group = "SG-AI-Copilot-Users"
    # The demo items are made up, so this opens a page inside the library that says
    # where the item would open. The real address is set when the platform is connected.
    link_template = "/?opening={id}"
