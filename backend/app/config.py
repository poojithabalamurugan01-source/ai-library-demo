"""Settings read from environment variables. No secrets live in code."""

import os


class Settings:
    # SQLite locally, Azure SQL in the cloud. Used from Stage 3 onwards.
    database_url: str = os.environ.get("DATABASE_URL", "sqlite:///./ai_library.db")

    # Demo mode trusts the X-Demo-User header from the role switcher.
    # At deployment this is turned off and App Service authentication
    # (Entra ID) supplies the signed-in user instead.
    demo_mode: bool = os.environ.get("DEMO_MODE", "true").lower() == "true"

    # The drafting model for the publish form. No key means the rules-based
    # draft is used. The key is an app setting on Azure, never in code.
    draft_api_key: str = os.environ.get("DRAFT_API_KEY", "")
    draft_model: str = os.environ.get("DRAFT_MODEL", "claude-opus-5-5")


settings = Settings()
