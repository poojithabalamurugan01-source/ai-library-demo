# AI Library (demo)

A catalog of approved AI items (agents, prompts, skills, plugins) built on
M365 Copilot, Claude and ChatGPT. The library lists items and links to them.
It does not host or run them.

## Stack
- frontend/: React with Vite, single page, no business logic
- backend/: Python 3.12, FastAPI, Pydantic, SQLAlchemy
- Database: SQLite locally, Azure SQL in the cloud, set by DATABASE_URL
- Deployment: one Azure App Service, FastAPI serves the built React files

## Rules
- All logic and role checks live in the back end.
- No secrets in code. Read them from environment variables.
- Platform-specific logic goes only in backend/adapters/, one file per platform.
- Every endpoint gets a pytest test.
- Use made-up names and data. No real company names or logos.
- Make one small change at a time and stop for review.

## Checking a change
- Run the tests from backend/: `.venv/bin/python -m pytest -q`
- Every push to main runs the tests and deploys, so do not push failing tests.
