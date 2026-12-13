from adapters.base import PlatformAdapter


class ChatGPTAdapter(PlatformAdapter):
    key = "chatgpt"
    label = "ChatGPT"
    short_label = "ChatGPT"
    access_group = "SG-AI-ChatGPT-Users"
    # Made-up address for the demo. The real one is set when the platform is connected.
    link_template = "https://example.com/chatgpt/{type}s/{id}"
