# qivo backend

Python 3.13, FastAPI, Appwrite TablesDB, and Cloudinary. This backend uses TablesDB for the initial setup.

From the repository root:

```sh
uv sync --directory backend --locked
cd backend
uv run --env-file .env uvicorn app.main:app --reload --host 127.0.0.1
```

Set `UVICORN_PORT` in `backend/.env`. Use the address Uvicorn prints to open `/docs` or check `/api/v1/health/live`.

At startup, look for `Appwrite TablesDB: ok` in Uvicorn's logs. The process can still serve liveness if the database check fails.

## Provider configuration

Copy `.env.example` to `backend/.env` if you don't already have one. Set `APPWRITE_ENDPOINT` to the project's regional API endpoint, `APPWRITE_PROJECT_ID` to the project ID, `APPWRITE_DATABASE_ID` to the TablesDB database ID, and `APPWRITE_API_KEY` to a project key with `databases.read` scope. Set `CLOUDINARY_URL` to the Cloudinary product environment's connection URL. Keep credentials in server-only settings or Render deployment secrets.

```sh
uv run --directory backend python -m app.providers.qivo
uv run --directory backend pytest
```

The provider check reads the configured database's metadata through the Appwrite TablesDB API and sends an authenticated Cloudinary ping. It exits nonzero when either check fails. The FastAPI liveness endpoint only checks the running API process.

Codex connects to Appwrite using account OAuth through `codex mcp add appwrite --url https://mcp.appwrite.io/`.
