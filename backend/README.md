# Qivo backend

The backend uses Python 3.13, FastAPI, Appwrite Auth and TablesDB, Cloudinary, and private llama.cpp model adapters. The API serves liveness, Swagger and account authentication. Document, chat and notification work is tracked in the [module plan](../Qivo_PRD/IMPLEMENTATION/PLAN.md).

## 1. Set up the environment

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, switch to `backend`. Run the rest of the commands in this README from that directory.

```sh
cd backend
uv python install 3.13
uv sync --locked
test -f .env || cp .env.example .env
```

Set the values below in `backend/.env`. Use the regional Appwrite endpoint and the **project ID** shown in the project settings. Create or select the Qivo **TablesDB database** before migrating and copy its database ID. Keep project keys and Cloudinary credentials in `.env` or deployment secrets.

| Setting | Value |
| --- | --- |
| `UVICORN_PORT` | Local API port, for example `8000`. |
| `APPWRITE_ENDPOINT` | Regional API endpoint, such as `https://<region>.cloud.appwrite.io/v1`. |
| `APPWRITE_PROJECT_ID` | Qivo's Appwrite project ID. |
| `APPWRITE_DATABASE_ID` | Qivo's TablesDB database ID. |
| `APPWRITE_API_KEY` | Server-side project key. The current startup connection check uses `databases.read`. |
| `APPWRITE_MIGRATION_API_KEY` | Dedicated schema key when available. The application migration falls back to `APPWRITE_API_KEY` if this is unset. |
| `CLOUDINARY_URL` | Cloudinary connection URL in the form `cloudinary://API_KEY:API_SECRET@CLOUD_NAME`. |
| `SMTP_HOST`, `SMTP_PORT` | SMTP server and TLS port. The Gmail defaults are `smtp.gmail.com` and `465`. |
| `SMTP_USER`, `SMTP_PASSWORD` | Sender mailbox and its SMTP app password. Messages use the sender name Qivo. |
| `QIVO_CONSENT_VERSION` | Current notice version accepted at signup. The default is `1`. |
| `QIVO_AUTH_ORIGIN`, `QIVO_SECURE_COOKIES` | Set the exact browser origin for credentialed requests. Secure cookies default to true. Set false only for local HTTP and use the same hostname for the browser app and API. |

Verify both connections with the read-only provider check.

```sh
uv run --locked python -m app.providers.qivo
```

A successful check prints `Appwrite TablesDB: ok` and `Cloudinary: ok`. The command exits nonzero if either provider fails. It checks the database identity and Cloudinary credentials.

## 2. Migrate Appwrite TablesDB

The [v4 manifest](app/migrations/schema_v4.json) defines **14 application tables and one independent control table**. The [schema guide](../Qivo_PRD/IMPLEMENTATION/SCHEMA.md) documents their fields, indexes, and access rules. Appwrite Auth manages passwords and JWTs. The account tables store profiles and non-secret session metadata.

| Command | Effect |
| --- | --- |
| `plan` | Preview the selected tables offline. |
| `apply` | Create missing tables, columns, and indexes, then wait for readiness. Rerun to resume an interrupted migration. |
| `check` | Compare the selected schema with Appwrite. A nonzero exit indicates missing, pending, or incompatible schema. |

### Application tables

To apply the full chatbot schema, run these in order. Check the configured project and database before applying.

```sh
uv run --locked python -m app.migrations.schema plan --chatbot
uv run --locked python -m app.migrations.schema apply --chatbot
uv run --locked python -m app.migrations.schema check --chatbot
```

The expected result is `Appwrite: 14/14 tables ready`. Omit `--chatbot` for just `account` and `account_jwt_auth`, or use `--table <table_id>` for a single table such as `--table notification`. The older `--launch` flag is an alias for `--chatbot`.

### Independent privacy control table

Configure these values for a **separate Appwrite project** and an existing TablesDB database in that project.

- `APPWRITE_CTRL_ENDPOINT`
- `APPWRITE_CTRL_PROJECT_ID`
- `APPWRITE_CTRL_DATABASE_ID`
- `APPWRITE_CTRL_MIGRATION_API_KEY`

Keep `APPWRITE_PROJECT_ID` configured for the application project so the migration can verify the projects are distinct.

```sh
uv run --locked python -m app.migrations.schema plan --control
uv run --locked python -m app.migrations.schema apply --control
uv run --locked python -m app.migrations.schema check --control
```

The expected result is `Appwrite: 1/1 tables ready` for `control_record`. Appwrite VectorsDB collections are provisioned separately using the [vector schema](../Qivo_PRD/IMPLEMENTATION/SCHEMA.md#derived-vector-collection). The initial BGE collection uses 384 dimensions and cosine HNSW.

### Migration permissions and existing data

- For `check`, the schema key needs `databases.read`, `tables.read`, `columns.read`, and `indexes.read`. For `apply`, add `tables.write`, `columns.write`, and `indexes.write`. The required-column emptiness check also uses `rows.read`.
- The runner is additive. It reports permission or definition drift for review and leaves existing rows and retired tables in place. For populated tables missing required fields such as `uuid`, `created_date`, or `updated_time`, stage nullable columns, backfill under guarded writes, verify completeness and uniqueness, then enforce the final schema.
- Runtime row permissions are documented in the [permission matrix](../Qivo_PRD/IMPLEMENTATION/SCHEMA.md#database-read-and-write-permissions). Appwrite MCP is optional for Codex access and uses account OAuth. The runtime and migration commands connect directly using the configured keys.

## 3. Run the API

With `UVICORN_PORT` set in `.env`, start the development server.

```sh
uv run --locked --env-file .env uvicorn app.main:app --reload --host 127.0.0.1
```

Uvicorn prints the listening address. With `UVICORN_PORT=8000`, use these local URLs.

| URL | Purpose |
| --- | --- |
| [http://127.0.0.1:8000/api/v1/health/live](http://127.0.0.1:8000/api/v1/health/live) | Process liveness. Returns `{"status":"ok"}`. |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI. |
| [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) | Live OpenAPI document. |

Look for `Appwrite TablesDB: ok` in the startup log. Liveness can still succeed after a database connection failure. Use the provider check and schema `check` for database verification. Migrations run separately from API startup.

## 4. Account authentication

The application schema must include `account`, `account_jwt_auth`, and `work_item`. Run the `--chatbot` migration or apply those three tables individually before trying the auth flow. Configure the Appwrite runtime key for `users.write`, `sessions.write`, `rows.read` and `rows.write` as well as the existing startup metadata scope.

All routes below start with `/api/v1`.

| Step | Request | Result |
| --- | --- | --- |
| Register | `POST /accounts` with `email`, `account_name`, and `consent_version` | Creates a pending profile and sends an expiring temporary password over TLS SMTP using Python. |
| Resend | `POST /accounts/verification-requests` with `email` | Requests a replacement for an eligible pending account. |
| Verify email | `POST /accounts/verify` with `email` and `temporary_password` | Validates email ownership and returns `next_step: set_password`. |
| Activate | `POST /accounts/activate` with `email`, `temporary_password`, and `new_password` | Uses the verifier once and creates the Appwrite credential with the chosen password. |
| Sign in | `POST /sessions` with `email` and `password` | Returns a 15-minute access JWT and sets the HttpOnly session cookie. |
| Validate | `GET /sessions/current` with `Authorization: Bearer <access_token>` | Confirms the current Appwrite session and returns its account and session IDs. |
| Refresh | `POST /sessions/refresh` with the session cookie | Issues another access JWT within the 24-hour absolute and 30-minute idle limits. |
| Sign out | `DELETE /sessions/current` with the session cookie | Revokes the Appwrite session and clears the cookie. |
| Revoke a session | `DELETE /me/sessions/{id}` with a current bearer token | Revokes the specified session owned by the authenticated account. |

Browser clients should use `credentials: 'include'` for sign-in, refresh, and sign-out. Keep the access JWT in memory. Account and session rows contain metadata. Appwrite holds the permanent password and the refresh credential is kept in the HttpOnly cookie.

## 5. Generate the Swagger file

The tracked [OpenAPI export](openapi.json) comes from implemented FastAPI routes. Regenerate it after route or model changes. Use the second command to detect drift.

```sh
uv run --locked python -m app.export_openapi
uv run --locked python -m app.export_openapi --check
```

Both commands work offline without starting Uvicorn. The export includes the implemented liveness and authentication endpoints. The [API inventory](../Qivo_PRD/ARCHITECTURE.md#api-surface) covers the remaining product routes.

## 6. Run private model services

For model adapter development, install a pinned llama.cpp build and obtain a chat-tuned Qwen3 GGUF and a BGE-small-en-v1.5 GGUF with 384-dimensional output. Set `QIVO_QWEN_GGUF` and `QIVO_BGE_GGUF` to the corresponding paths in the shells that run the model servers. Run each command in its own terminal. [llama.cpp server options](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)

```sh
llama-server --model "$QIVO_QWEN_GGUF" --alias qivo-qwen3 \
  --host 127.0.0.1 --port 8081 --ctx-size 16384 --jinja --no-ui --no-cache-prompt

llama-server --model "$QIVO_BGE_GGUF" --alias qivo-bge-small-en-v1.5 \
  --host 127.0.0.1 --port 8082 --ctx-size 512 --embedding --pooling cls --no-ui --no-cache-prompt
```

Set the model endpoints and aliases in `backend/.env`.

```dotenv
QIVO_LLM_URL=http://127.0.0.1:8081/v1
QIVO_LLM_MODEL=qivo-qwen3
QIVO_EMBEDDING_URL=http://127.0.0.1:8082/v1
QIVO_EMBEDDING_MODEL=qivo-bge-small-en-v1.5
```

For deployed workers, use private service addresses and TLS across hosts. If the model servers use `LLAMA_API_KEY`, set the matching `QIVO_LLM_API_KEY` or `QIVO_EMBEDDING_API_KEY` in backend runtime secrets. Disable model request-body logging for private content.

Verify both adapters with synthetic text.

```sh
uv run --locked python -m app.providers.models
```

## 7. Run local checks

```sh
uv run --locked pytest
uv run --locked ruff check app tests
uv run --locked mypy app
uv run --locked python -m app.export_openapi --check
```

The local test suite uses mocked provider calls. Run the provider check, migration `check`, and model smoke command for live verification.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| `GET /health` returns `404` | Use `GET /api/v1/health/live`. |
| `Missing Appwrite endpoint, project ID, database ID or key` | Check the settings for the selected migration scope. `--control` uses the `APPWRITE_CTRL_*` settings. |
| Appwrite returns `401` or `403` | Verify the regional endpoint, project/key pairing, and key scopes for the command. |
| Appwrite returns `404` for the database | Verify the database ID in the selected project and confirm that the database exists in TablesDB. |
| Migration reports drift or a required-column backfill | Compare the deployed table with the v4 manifest. Review existing rows and definitions before changing them. |
| Model check reports a missing endpoint or alias | Verify the private server is running, its URL ends in `/v1`, and its alias matches the backend setting. |
