# qivo backend

Python 3.13, FastAPI, Appwrite TablesDB, Cloudinary and private llama.cpp model adapters. Follow the [module plan](../Qivo_PRD/IMPLEMENTATION/PLAN.md) for the launch implementation.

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

## TablesDB migrations

The [version 4 manifest](app/migrations/schema_v4.json) defines the push-ready schema. The default scope is `account` and `account_jwt_auth`. See the [Qivo schema](../Qivo_PRD/IMPLEMENTATION/SCHEMA.md) for field ownership and the Appwrite Auth boundary.

From the repository root:

```sh
uv run --locked --directory backend python -m app.migrations.schema plan
uv run --locked --directory backend python -m app.migrations.schema check
uv run --locked --directory backend python -m app.migrations.schema apply
```

`plan --launch` previews all 15 planned application tables. Select a single application table with `--table <table_id>`. Use `--control` for the independent control table after filling the `APPWRITE_CTRL_*` settings for a separate project and migration key. The default command only creates or updates the account tables.

Select the 14 approved chatbot application tables with `--chatbot`. Run these from the repository root against the intended Qivo database.

```sh
uv run --locked --directory backend python -m app.migrations.schema plan --chatbot
uv run --locked --directory backend python -m app.migrations.schema apply --chatbot
uv run --locked --directory backend python -m app.migrations.schema check --chatbot
```

`plan` prints the expected schema without connecting. `check` verifies managed tables and returns a nonzero status for incomplete or incompatible definitions. `apply` creates missing schema and waits until it is available. Run it again to resume an interrupted migration. Retired tables can remain present until separately reviewed for removal. Schema changes run separately from FastAPI startup.

Set `APPWRITE_MIGRATION_API_KEY` to a dedicated project key when available. The command otherwise uses `APPWRITE_API_KEY`. Use `databases.read`, `tables.read`, `columns.read` and `indexes.read` for inspection, and add `tables.write`, `columns.write` and `indexes.write` for applying. Include `rows.read` for the emptiness check before adding a required column. The database must already exist. For populated tables missing `uuid`, `created_date` or `updated_time`, stage nullable columns, backfill with writes paused or guarded, verify completeness and UUID uniqueness, then make the columns required. If an earlier launch migration installed the old date indexes, replace those definitions with the custom-column indexes during the reviewed backfill. The additive command flags incompatible existing indexes for review.

Both account tables are server-only. Appwrite Auth manages credentials and issues JWTs. TablesDB stores account profile fields and non-secret session metadata. Runtime services use `rows.read` and, where they mutate rows, `rows.write`. See the [read and write permission matrix](../Qivo_PRD/IMPLEMENTATION/SCHEMA.md#database-read-and-write-permissions).

Codex connects to Appwrite using account OAuth through `codex mcp add appwrite --url https://mcp.appwrite.io/`.

## Swagger and OpenAPI

Swagger UI is at `/docs`, and FastAPI serves its OpenAPI JSON at `/openapi.json`. The tracked [Swagger export](openapi.json) contains implemented routes. From the repository root, regenerate it after route changes and use the check command in CI.

```sh
uv run --locked --directory backend python -m app.export_openapi
uv run --locked --directory backend python -m app.export_openapi --check
```

Export runs without starting the API or contacting Appwrite. Refer to the [planned routes](../Qivo_PRD/ARCHITECTURE.md#api-surface) for product API work.

## Private model setup

Use a pinned llama.cpp build, a chat-tuned Qwen3 GGUF candidate, and a BGE-small-en-v1.5 GGUF with 384-dimensional output. Set `QIVO_QWEN_GGUF` and `QIVO_BGE_GGUF` to the local paths to those model files. Start each command in its own terminal. [llama.cpp server options](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [BGE model](https://huggingface.co/BAAI/bge-small-en-v1.5)

```sh
llama-server --model "$QIVO_QWEN_GGUF" --alias qivo-qwen3 \
  --host 127.0.0.1 --port 8081 --ctx-size 16384 --jinja --no-ui --no-cache-prompt

llama-server --model "$QIVO_BGE_GGUF" --alias qivo-bge-small-en-v1.5 \
  --host 127.0.0.1 --port 8082 --ctx-size 512 --embedding --pooling cls --no-ui --no-cache-prompt
```

Set these values in `backend/.env`.

```dotenv
QIVO_LLM_URL=http://127.0.0.1:8081/v1
QIVO_LLM_MODEL=qivo-qwen3
QIVO_EMBEDDING_URL=http://127.0.0.1:8082/v1
QIVO_EMBEDDING_MODEL=qivo-bge-small-en-v1.5
```

For deployed workers, use private service addresses with TLS when crossing hosts. Set each server's `LLAMA_API_KEY` and the worker's matching `QIVO_LLM_API_KEY` or `QIVO_EMBEDDING_API_KEY` through deployment secrets. Disable model request-body logging and keep model/tokenizer revisions in deployment records. Run the synthetic provider check from the repository root.

```sh
uv run --locked --directory backend python -m app.providers.models
```

The check uses synthetic text. The private adapters are ready to wire into workers. The API currently exposes liveness. Tokenizer-aware chunking, Appwrite vector retrieval, claim-support validation and durable chat delivery are tracked in the module plan.
