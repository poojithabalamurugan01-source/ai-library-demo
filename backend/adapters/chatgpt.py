from adapters.base import PlatformAdapter


class ChatGPTAdapter(PlatformAdapter):
    key = "chatgpt"
    label = "ChatGPT"
    short_label = "ChatGPT"
    access_group = "SG-AI-ChatGPT-Users"
    # The demo items are made up, so this opens a page inside the library that says
    # where the item would open. The real address is set when the platform is connected.
    link_template = "/?opening={id}"
