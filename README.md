# RAG Document Chatbot

The FastAPI backend indexes private PDF, DOCX, and TXT documents and streams evidence-grounded answers with citations. It keeps document status and conversation history available across restarts. Local development uses SQLite and a deterministic retrieval model. The Nuxt frontend currently provides the Chat, Documents, History, and login screens. Uploads and chat can be exercised through the API while the frontend screens await integration.

## Project layout

| Directory                         | Contents                                                                                                                                |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| [`frontend/`](frontend/README.md) | Nuxt app and npm dependencies in `frontend/package.json`                                                                                |
| [`backend/`](backend/README.md)   | FastAPI app, ingestion worker, and tests. Python dependencies are declared in `backend/pyproject.toml` and locked in `backend/uv.lock`. |
| [`PRD/`](PRD/README.md)           | Product requirements, system design, and prototype archive                                                                              |

## Local setup

Install Python 3.12 or later, [uv](https://docs.astral.sh/uv/), and a Node.js version supported by the [frontend package manifest](frontend/package.json).

From the repository root, install both apps and copy the environment templates.

```sh
uv sync --directory backend
cp -n backend/.env.example backend/.env
cp -n frontend/.env.example frontend/.env
npm --prefix frontend ci
```

In `backend/.env`, set `RAG_LOCAL_TOKENS` to a JSON object that maps a local user ID to a random token of at least 24 characters. Protected API requests use that token in the `Authorization: Bearer <token>` header.

Run each command from the repository root in a separate terminal.

**FastAPI**

```sh
uv run --directory backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Ingestion worker**

```sh
uv run --directory backend python -m workers.ingestion
```

**Nuxt**

```sh
npm --prefix frontend run dev
```

Open the [frontend](http://localhost:3000) or the [interactive API docs](http://127.0.0.1:8000/docs). Check API readiness at `http://127.0.0.1:8000/api/v1/health/ready`. The [backend guide](backend/README.md#api-workflow) walks through upload, ingestion, chat, and citation lookup.

## Environment files

- [Backend template](backend/.env.example) → `backend/.env`. The API and worker share server settings and credentials. Local data is stored in `backend/.runtime/rag.sqlite3` by default. Process environment variables override file values.
- [Frontend template](frontend/.env.example) → `frontend/.env`. `NUXT_PUBLIC_API_BASE` is browser-visible and defaults to `http://127.0.0.1:8000/api/v1`. Set it in the deployment environment when running the built Nuxt server.

Both local env files are Git-ignored.

## Verification

```sh
uv run --directory backend pytest
npm --prefix frontend run build
```

The backend suite covers upload, ingestion, retrieval, SSE chat, citation lookup, deletion, and cross-user isolation. See the [Appwrite setup](backend/README.md#appwrite-environment) for the production configuration and the remaining live integration checks.
