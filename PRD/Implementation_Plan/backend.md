# Backend implementation plan

[Delivery order and PRD coverage](README.md)

## Implemented and verified

- **Document lifecycle** — Upload, durable processing, job status, authorized downloads, manual retry, and deletion are covered by API-to-worker tests. A stale lease cannot publish Ready or write new vectors in SQLite or Firestore.
- **Grounded chat** — The Firestore and SQLite runtimes support the configured Vertex provider. Workers verify persisted chunks and probe Firestore vector search before publishing Ready. A model change can reindex owned originals through the API. SSE turns retain stable IDs and can be recovered after reconnect.
- **Conversation lifecycle** — Owners can delete history. The API blocks access immediately and the worker removes Firestore turns using a durable cleanup record. Automatic age-based retention is configurable and disabled by default.
- **Notifications** — Document lifecycle events create deduplicated owner-scoped inbox records. Firestore persists delivery work with the job transition and the worker retries delivery. The API supports pagination, unread count, mark-read, and mark-all-read.
- **Infrastructure adapters** — Redis quotas and authenticated WebSocket update hints are wired into the backend. Firestore can store new originals in private Cloud Storage while existing SQLite originals remain readable through the configured local database.

[API routes](../../backend/app/api/v1.py) · [API and worker tests](../../backend/tests/test_e2e.py) · [Firestore integration](../../backend/tests/test_firestore_e2e.py) · [Runtime configuration](../../backend/README.md)

## Production acceptance

- Apply the checked-in Firestore indexes to the target environment. Verify its private bucket, service identity, and access to older originals before switching uploads to Cloud Storage.
- Verify the approved Gemini model, region, credentials, embedding revision, and live ClamAV daemon in staging. The test suite verifies provider wiring and failure recovery with controlled dependencies.
- Confirm production retention and quota values. Validate Redis availability, browser WebSocket reconciliation, and capacity in staging. Frontend integration is tracked in the [Frontend plan](frontend.md).

## Acceptance criteria

The API and worker recover an expired lease, fail safely on scanner or index errors, reject unauthorized access, and preserve idempotency during retries. A persisted answer can be recovered after a disconnect. Inbox events stay owner-scoped and repeat processing preserves the original read state.
