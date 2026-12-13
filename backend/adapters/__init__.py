from adapters.chatgpt import ChatGPTAdapter
from adapters.claude import ClaudeAdapter
from adapters.copilot import CopilotAdapter

# Adding a platform means adding one file and one line here.
ADAPTERS = {a.key: a for a in (CopilotAdapter(), ClaudeAdapter(), ChatGPTAdapter())}
