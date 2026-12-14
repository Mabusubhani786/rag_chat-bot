# FastAPI backend

The application uses `/api/v1`. The API and ingestion worker share durable data and can run as separate processes. Local mode uses SQLite and a deterministic lexical model. Appwrite mode uses Appwrite Auth, TablesDB, Storage, and VectorsDB, plus BGE sentence-transformer embeddings and structured Gemini responses on Vertex AI.

In a checkout, both processes read `backend/.env` regardless of their working directory. Copy [.env.example](.env.example) to get started. Set local bearer tokens in `RAG_LOCAL_TOKENS`. Relative paths in `RAG_LOCAL_DB` are resolved from `backend/`, and process environment variables take precedence over dotenv values.

From `backend/`, install dependencies with `uv sync`. Run the API and worker in separate terminals.

```sh
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
uv run python -m workers.ingestion
```

Run `uv run pytest` from `backend/` to verify the API and ingestion workflow.

## API workflow

1. Send an `Authorization: Bearer` header. In local mode, use a token from `RAG_LOCAL_TOKENS`. With Appwrite, obtain a JWT from the signed-in client session.
2. In local mode, submit multipart `file` to `POST /api/v1/documents/upload`. In Appwrite mode, upload directly with the signed-in Storage client using only `read("user:<user-id>")` file permission, then send `{"file_id":"..."}` to `POST /api/v1/documents`. Registration schedules a durable job and is safe to repeat for the same file ID.
3. Poll `GET /api/v1/documents/{id}` until the document is `ready` or `failed`. Use the jobs endpoint for state transitions and the retry endpoint for a failed document.
4. Create a conversation with `POST /api/v1/conversations` and a `title`. Send `question`, a stable `request_id`, and optional `document_ids` to `POST /api/v1/conversations/{id}/turns`.
5. Read `turn.accepted`, `turn.status`, and either `answer.completed` or `turn.failed` from the SSE stream. An accepted event includes the turn ID. Recover completed results with `GET /api/v1/turns/{id}` or resubmit with the same request ID. Before completion the API may return 404 for that turn ID.
6. Read an authorized citation from `GET /api/v1/turns/{id}/citations/{chunk_id}`. Download its original with `GET /api/v1/documents/{document_id}/content`. Deleting a document immediately blocks retrieval and citation resolution. The worker then removes the file and passages.

The worker accepts text PDFs, DOCX, and UTF-8 TXT. It preserves PDF page numbers and rejects unsupported, empty, encrypted, unreadable, or over-limit files. Gemini selects verbatim evidence. The server verifies each quote against the retrieved passage, persists the result, and sends the final SSE event. It abstains when evidence is insufficient or citation validation fails. A request with no explicit document scope searches the 40 newest eligible documents. Use explicit IDs to query older documents.

## Appwrite environment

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

Local tests verify the whole API-to-worker flow. Appwrite tests currently verify representative request shapes and permissions with mocked responses. A live Appwrite project, an approved Vertex deployment, and ClamAV are required to validate the production integration. The current worker polls durable registrations as the first implementation of D14. Appwrite event delivery, frontend authentication and Realtime, operational quotas, monitoring, backup/restore, and production capacity testing still require deployment work.
