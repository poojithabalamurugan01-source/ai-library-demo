# AI Library (demo)

A catalog of approved AI items (agents, prompts, skills, plugins) built on
M365 Copilot, Claude and ChatGPT. It lists items and links to them; it does
not host or run them. All names and data are made up.

- `frontend/` React with Vite. Displays data only.
- `backend/` Python 3.12, FastAPI, SQLAlchemy. All logic and role checks.
- `backend/adapters/` one file per AI platform.
- Database: SQLite locally, Azure SQL in the cloud, chosen by `DATABASE_URL`.

## Run it on your computer

First time only:

```bash
cd backend && python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
cd frontend && npm install
```

Then, the packaged way (one server, as it runs in the cloud):

```bash
cd frontend && npm run build
cd backend && .venv/bin/uvicorn app.main:app --port 8000
```

Open http://localhost:8000. The API documentation is at http://localhost:8000/docs.

Or, for development (two servers, the page reloads as you edit):

```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000 --reload
cd frontend && npm run dev
```

Open http://localhost:5173.

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
```

## Reset the demo data

```bash
cd backend && .venv/bin/python -m app.seed --reset
```

## Settings (environment variables)

| Name | What it does | Default |
| --- | --- | --- |
| `DATABASE_URL` | Where the database is | a local SQLite file |
| `DEMO_MODE` | Keeps the demo role switcher working | `true` |

## Deployment

Every push to `main` runs `.github/workflows/deploy.yml`: it runs the tests,
builds the front end into `backend/static`, and deploys `backend/` to Azure
App Service. The App Service startup command is `sh startup.sh`.

## AI drafting on the publish form (optional)

The publish form drafts a card from pasted instructions. With no setup it uses
simple rules. To have a language model write the draft instead, add an app
setting named `DRAFT_API_KEY` (and optionally `DRAFT_MODEL`) on the App Service,
the same way as `DATABASE_URL`. Never commit the key. If the model call fails
or takes longer than 20 seconds, the form falls back to the rules draft.
