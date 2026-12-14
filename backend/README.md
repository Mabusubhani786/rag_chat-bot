# DocuMind backend

The application uses `/api/v1`. The API and ingestion worker share durable data and can run as separate processes. Local mode uses SQLite and a deterministic lexical model.

Firebase is the target production platform. The Firestore adapter stores application records, ingestion jobs, and vectors. Original files use SQLite by default. Set `RAG_ORIGINALS_PROVIDER=cloud` to write new originals to a private Cloud Storage bucket. See the [E2E implementation plan](../PRD/Implementation_Plan/README.md).

## Firebase Admin and Cloud Storage

From the repository root, install the optional Firebase dependencies:

```sh
uv sync --directory backend --extra firebase
```

Set `RAG_FIREBASE_PROJECT_ID` and `RAG_FIREBASE_STORAGE_BUCKET` in `backend/.env`. Use the exact bucket name from Firebase Console → Storage, without `gs://`. Keep a local service-account JSON in the ignored `backend/.secrets/` directory with file permissions `0600`. Set `RAG_FIREBASE_CREDENTIALS_FILE` to its path relative to `backend/`, such as `.secrets/your-service-account.json`. On a hosted runtime with a service identity, omit the file setting to use Application Default Credentials.

Check that the backend can authenticate and read the bucket metadata:

```sh
uv run --directory backend --extra firebase python -m app.providers.firebase
```

The check reads metadata only. The Firebase project must have Cloud Storage provisioned and the service account needs `storage.buckets.get` to run the check. [Firebase Admin Cloud Storage setup](https://firebase.google.com/docs/storage/admin/start)

## Google sign-in with Clerk

1. In the Clerk Dashboard, enable **Google** under **SSO connections** and **Email verification code** under **User & authentication → Email**. Turn off **Password** to allow new accounts to sign up with email alone. Clerk documents that turning off Password affects new users, so review existing password accounts separately. Production requires your own Google OAuth client. [Configure Google in Clerk](https://clerk.com/docs/guides/configure/auth-strategies/social-connections/google) · [Clerk sign-in options](https://clerk.com/docs/guides/configure/auth-strategies/sign-up-sign-in-options)
2. In the ignored `frontend/.env`, set `NUXT_PUBLIC_CLERK_PUBLISHABLE_KEY` and the server-only `NUXT_CLERK_SECRET_KEY` from the same instance. Set `NUXT_CLERK_AUTHORIZED_PARTIES` to a comma-separated list of exact frontend origins. Supply the publishable key when building Nuxt and provide the server key privately at runtime for a production deployment.
3. In `backend/.env`, set `RAG_CLERK_ISSUER` to the same instance's Frontend API URL without a trailing slash. Set `RAG_CLERK_JWT_KEY` to the public PEM key from **API keys → Advanced**. The template accepts literal `\n` separators. Set `RAG_CORS_ORIGINS` to the exact permitted frontend origins, including ports. [Clerk token verification](https://clerk.com/docs/guides/sessions/manual-jwt-verification)
4. Run `uv sync --directory backend --extra clerk` from the repository root and restart the API and Nuxt. Open `/login`, continue with Google or use an email verification code, and open **My account** to check the session against `GET /api/v1/me`.

When Clerk is configured, protected FastAPI routes accept Clerk session bearer tokens. The backend verifies the signature, issuer, expiry, and permitted frontend origin and uses the Clerk subject for all owner checks. The first verified workspace account check creates an app profile in the configured store. SQLite is the default. FastAPI verifies tokens with the public key. Keep Clerk secrets in server-only settings and update FastAPI's public key when Clerk rotates it. The [Firestore collection schema](../PRD/Firestore_Collection_Schema.md) defines the Firebase storage model and its server-only access.

Nuxt redirects signed-out workspace requests to `/login` before rendering protected pages. The browser uses TanStack Vue Query to check the authenticated account with FastAPI, scoped by Clerk user and session. Profile initialization happens during that verified request. Webhooks can support future asynchronous lifecycle sync independently of sign-in. [Clerk Nuxt setup](https://clerk.com/docs/nuxt/getting-started/quickstart) · [Clerk webhook guidance](https://clerk.com/docs/guides/development/webhooks/syncing)

Set `RAG_FIREBASE_PROFILES_ENABLED=true` and install both the `clerk` and `firebase` extras to persist profiles in Firestore. The configured Firebase Admin identity needs Firestore read and write access. A verified `GET /api/v1/me` creates the profile and stores the session's hashed ID, authorized origin, and token timestamps. The API continues to verify every bearer token with Clerk's public key. Existing SQLite profiles are represented in Firestore at the next verified account check.

Set `RAG_FIREBASE_COLLECTIONS_ENABLED=true` alongside the profile setting to store workspace data in Firestore. The API and worker must load the same backend settings. Run both against the same SQLite file when using SQLite originals, including while older originals still rely on SQLite fallback. Cloud-mode uploads use owner-scoped object paths and the API proxies downloads. The app creates collections as uploads, ingestion, and chat write records.

## Firestore schema migration

From `backend/`, use the local Python environment with the Firebase extra installed.

```sh
./.venv/bin/python -m app.firestore_migrate
./.venv/bin/python -m app.firestore_migrate --apply
```

From the repository root, use these paths instead.

```sh
backend/.venv/bin/python -m app.firestore_migrate
backend/.venv/bin/python -m app.firestore_migrate --apply
```

The first command previews the configured project and checked-in schema. The second applies missing composite indexes and field index exemptions from [firestore.indexes.json](firestore.indexes.json). It requires Firestore index administration permissions and waits for pending operations. Rerun it to resume a migration that timed out. Firestore creates collections when records are written. Deploy [Security Rules](firestore.rules) separately. [Firestore index configuration](https://firebase.google.com/docs/reference/firestore/indexes)

Session metadata includes an expiration timestamp. Automatic deletion with Firestore TTL requires billing and is outside the default index deployment. [Firestore billing](https://firebase.google.com/docs/firestore/pricing)

With an authorized Firebase CLI login, you can also deploy just the indexes from `backend/`. The checked-in [Firebase config](firebase.json) already points to the index file.

```sh
npx -y firebase-tools@latest deploy --only firestore:indexes --project ragchatbot-40a0c --non-interactive
```

In a checkout, both processes read `backend/.env` regardless of their working directory. Copy [.env.example](.env.example) to get started. Set local bearer tokens in `RAG_LOCAL_TOKENS`. Relative paths in `RAG_LOCAL_DB` are resolved from `backend/`, and process environment variables take precedence over dotenv values.

From `backend/`, install dependencies with `uv sync`. Run the API and worker in separate terminals.

```sh
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --ws websockets-sansio --ws-max-size 4096 --ws-max-queue 4
uv run python -m workers.ingestion
```

Run `uv run pytest` from `backend/` to verify the API and ingestion workflow.

## API workflow

1. Send an `Authorization: Bearer` header. Use the Clerk session token when Clerk is configured, a token from `RAG_LOCAL_TOKENS` for standalone development, or a session JWT with the legacy Appwrite adapter.
2. In local mode, submit multipart `file` to `POST /api/v1/documents/upload`. In Appwrite mode, upload directly with the signed-in Storage client using only `read("user:<user-id>")` file permission, then send `{"file_id":"..."}` to `POST /api/v1/documents`. Registration schedules a durable job and is safe to repeat for the same file ID.
3. Poll `GET /api/v1/documents/{id}` until the document is `ready` or `failed`. Use the jobs endpoint for state transitions and the retry endpoint for a failed document.
4. Create a conversation with `POST /api/v1/conversations` and a `title`. Send `question`, a stable `request_id`, and optional `document_ids` to `POST /api/v1/conversations/{id}/turns`.
5. Read `turn.accepted`, `turn.status`, and either `answer.completed` or `turn.failed` from the SSE stream. An accepted event includes the turn ID. Recover completed results with `GET /api/v1/turns/{id}` or resubmit with the same request ID. Before completion the API may return 404 for that turn ID.
6. Read an authorized citation from `GET /api/v1/turns/{id}/citations/{chunk_id}`. Download its original with `GET /api/v1/documents/{document_id}/content`. Deleting a document immediately blocks retrieval and citation resolution. The worker then removes the file and passages.

The worker accepts text PDFs, DOCX, and UTF-8 TXT. It preserves PDF page numbers and rejects unsupported, empty, encrypted, unreadable, or over-limit files. The default lexical model selects verbatim evidence locally. The optional Vertex provider selects quotations with Gemini and uses pinned BGE embeddings. The server verifies each quote against the retrieved passage, persists the result, and sends the final SSE event. It abstains when evidence is insufficient or citation validation fails. A request with no explicit document scope searches the 40 newest eligible documents. Use explicit IDs to query older documents.

## Firestore production model

Run `uv sync --extra firebase --extra clerk --extra production` from `backend/`. Set `RAG_MODEL_PROVIDER=vertex` in both API and worker environments. Set the Vertex project, region, Gemini model, pinned BGE revision, and `RAG_CLAMDSCAN` from the environment template. Use Application Default Credentials with Vertex access. Keep the API and worker on the same model revision during rollout. Use `POST /api/v1/documents/{id}/reindex` as the document owner to queue originals indexed with an older embedding model. While a document is queued or processing again, the API hides its evidence until verification succeeds.

## Notifications and conversation retention

- `GET /api/v1/notifications` lists the current user's inbox with `limit` and `offset`.
- `GET /api/v1/notifications/unread-count` returns the persisted unread count. Use `POST /api/v1/notifications/{id}/read` or `POST /api/v1/notifications/read-all` to acknowledge entries.
- `DELETE /api/v1/conversations/{id}` blocks history and citations immediately. SQLite removes turns in the same transaction. The Firestore worker clears queued history in batches. Conversation expiry is disabled by default. A positive `RAG_CONVERSATION_RETENTION_DAYS` expires conversations from creation. The worker deletes notifications older than `RAG_NOTIFICATION_RETENTION_DAYS`, which defaults to 90.
- Firestore commits a notification delivery flag with qualifying document transitions. The worker creates the inbox entry and clears the flag in a transaction. The notification key prevents duplicate entries when a worker retries.

## Redis and live updates

Set `RAG_REDIS_URL` across API instances to enable shared chat, upload, and retry quotas. Provider calls, new uploads, and processing retries fail closed when Redis is unavailable. GET requests and already committed chat replays remain available. A blocked REST request returns 429 with `Retry-After`. A blocked chat emits `turn.failed` with `retry_after`. Protect Redis with a private network and the appropriate credentials.

Connect the browser to `/api/v1/events` from an allowed origin and send the current Clerk token as the first text frame within five seconds. The API emits `workspace.resync` after authentication. Refetch the corresponding REST data on `documents.changed` or `notifications.changed`, and reload both on reconnect. An optional `pong` text frame can answer a `ping` event. Reconnect with a fresh token after close code 1008. Treat 1013 as temporary and reconnect with backoff. Document, notification, and unread changes are inferred from shared workspace records, so separate API instances can serve connections while the worker runs independently. Chat continues to use SSE.

The integration suite accepts `FIRESTORE_EMULATOR_HOST` and `DOCUMIND_TEST_REDIS_URL` for disposable local test services. Firestore integration uses an isolated demo project and generated Clerk test signatures.

## Legacy Appwrite environment

Provision the resources below in an isolated Appwrite project before using `RAG_MODE=appwrite`. Run `uv sync --extra production` from `backend/` and configure the settings in [.env.example](.env.example). Set an exact BGE repository revision, a deployed Gemini model, and the approved Vertex location. Use Vertex Application Default Credentials. Install and run ClamAV with the worker's configured `clamdscan` executable and access to the ClamAV daemon. Run the parsing worker in a container with resource and network restrictions suited to its Appwrite and model access.

### TablesDB

Use database ID `rag` by default. Enable row security and grant no table-level public or user write access. The backend assigns each row a single owner read permission. The API uses user JWTs for reads and its scoped key for server-owned record writes. This prevents the client from setting processing state or publishing citations directly.

All four tables require `owner_id` (string, 36) and `payload` (longtext holding typed JSON). Configure these additional columns and indexes.

| Table | Additional columns | Index keys |
|---|---|---|
| `documents` | `status` (string, 16), `due` (integer Unix seconds) | `owner_id`, `owner_id,status`, `status,due` |
| `conversations` | | `owner_id` |
| `messages` | `scope` (string, 36, conversation ID) | `owner_id,scope` |
| `ingestion_jobs` | `scope` (string, 36, document ID) | `owner_id,scope` |

Rows are ordered by Appwrite's built-in creation time and ID. Each ingestion job row records one document revision. The worker commits the processing state and job event in one Appwrite transaction. Owner-separated queries and deterministic revision IDs guard competing state changes.

### VectorsDB and Storage

- Create a VectorsDB database (default ID `rag-vectors`) and a collection (default ID `chunks`) with dimension 384 and a cosine HNSW index on `embeddings`. Give the client no collection access. Server operations apply owner and active-attempt filters, and the API checks the current source document state before citing a passage.
- Create a private `originals` bucket with file security enabled. Grant signed-in users create permission only. Enable bucket encryption and antivirus where supported, and align the file size and extension restrictions with the backend configuration.
- Limit the Appwrite service key to the row, transaction, vector, and file operations required by this service. The backend uses the key for lifecycle updates, private vector search, and worker access. Keep schema administration in a separate deployment credential.
- Use a new collection and re-ingest available originals when changing the embedding model or revision. The application excludes incompatible indexed passages.

### Verification boundary

Local tests exercise the API-to-worker flow. Appwrite tests verify representative request shapes and permissions with mocked responses. The current worker polls durable registrations. See the [verification ledger](../PRD/Implementation_Plan/README.md#verification-ledger) for current evidence and the remaining production checks.
