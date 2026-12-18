# Qivo RAG chatbot schema

The [v4 manifest](../../backend/app/migrations/schema_v4.json) is the physical column and index reference. It contains **14 application tables** and **one independent control table**. Preview the application scope with `plan --chatbot` or its `--launch` alias. Use `--table <table_id>` for staged rollout and `--control` for the independent project. The default scope selects the account tables. The legacy `governance_record` has been removed from the manifest. The additive runner leaves any deployed legacy table in place.

The [module inventory](PLAN.md#module-schema-and-api-inventory) lists which tables each API module needs. The [task checklist](TASKS.md) maps those tables to fields, access patterns, worker operations and acceptance checks.

## Common fields

| Field | Storage and write rule |
| --- | --- |
| `id` | Expose Appwrite's per-table `$sequence` as the numeric application ID. Keep the opaque Appwrite `$id` for database references. |
| `uuid` | Backend-generated UUIDv4. Required and unique per table. Preserve it across updates and retried writes. |
| `created_date` | Required custom UTC datetime. Set on insert and preserve afterward. |
| `updated_time` | Required custom UTC datetime. Set on insert and update on each write. |
| `created_by`, `updated_by` | Server-set account name or `system` for automated writes. These fields are audit labels. Authorization uses the immutable account ID. |

## Chatbot tables

| Table | Responsibility | Key access paths |
| --- | --- | --- |
| `account` | Owned profile, normalized email, verification, state and accepted notice version/time. Appwrite Auth owns credentials. | Auth user ID as row key and unique email. |
| `account_jwt_auth` | Provider session ID, original session start, JWT issue/expiry, last activity, latest reauthentication and revocation time. | Unique session ID and index by parent account ID. |
| `quota_bucket` | Owner/day and permanent allowance counters, reservations and active work slots. | Unique owner and bucket. |
| `work_item` | Upload intent, processing and answer jobs, account-action verifier, delivery work and deletion receipt. `verifier_digest` stores a digest for a verified action or receipt. `consumed_at` records one-time action consumption. | Unique operation key and indexes for claim time, expiry, lease and owned target. |
| `document` | Logical owned source and current eligible version. | Owner/state/time index and title search. |
| `document_version` | Immutable file checksum, name, size, processing state and eligible generation. `version_info` holds protected Cloudinary IDs, coverage and preview metadata. | Unique owner/document/sequence; owner-qualified checksum and library filters. |
| `evidence_passage` | Canonical chunk text and exact locator. Use `source_info` for source spans, token count, OCR marker and chunking revision. The row ID is the canonical chunk reference. | Unique owner/version/generation/ordinal. Full-text search can supplement vector retrieval. |
| `conversation` | Owned chat context and last activity. | Owner/state/activity. |
| `question_turn` | Immutable user message, acceptance time and sequence within its parent chat. | Unique owner/conversation/sequence. |
| `question_attempt` | Work state and outcome, pinned source scope, answer text, citations and visibility. Retry attempts remain grouped under the original user turn. | Unique owner/turn/attempt and operation key; due-state filtering. |
| `answer_source` | Exact source dependencies for answer reauthorization and deletion. | Unique owner/attempt/version and indexed owner/version reverse lookup. |
| `notification` | Inbox item and safe target reference. `read_at = null` means unread. Set `read_at` on the first explicit read acknowledgment. Exclude expired or dismissed rows from the inbox and unread count. | Unique owner/event key; owner/creation time for listing and expiry index for cleanup. |
| `notification_signal` | Minimal per-recipient revision to refresh document status, inbox and unread count. | Opaque row lookup with recipient-only read. FastAPI serves authoritative inbox and work state. |
| `audit_event` | Minimal consent, security and deletion outcomes. | Time, subject reference and expiry filters. |
| `control_record` | Append-only restrictions, current target state and latest watermark. Store in the independent Appwrite control project. | deterministic target rows and a kind/sequence replay index. |

Keep bounded metadata with its parent when ownership and lifetime match. Populate `session_started_at` from trusted Appwrite session state and preserve it through JWT renewal so the 24-hour limit uses the original start. Enforce idle expiry using `last_activity_at`. For existing rows with missing state, establish that state from trusted session data or require a new sign-in. Require current consent and a recorded recent reauthentication for sensitive changes.

Validate work rows by kind. For verification, reset and email change, require the matching purpose, digest and expiry, then set `consumed_at` on the first successful use. Resend supersedes the previous action. Receipt status checks use the receipt's expiry and verifier without consuming it. Use `input_digest` for operation replay comparison. Keep raw secrets out of `work_info`.

## Derived vector collection

Create an Appwrite VectorsDB collection for each active embedding revision. The initial collection uses 384 dimensions and a cosine HNSW index. The collection is deployed separately from the TablesDB v4 manifest. It is private and contains numeric embeddings and opaque references only. [Appwrite vector documents](https://appwrite.io/docs/products/databases/vectorsdb/documents) · [Appwrite metadata filters](https://appwrite.io/docs/products/databases/vectorsdb/queries)

| Vector record field | Meaning |
| --- | --- |
| `$id` | Deterministic ID for the canonical chunk in that embedding revision, so indexing retries upsert the same vector. |
| `embeddings` | Fixed-dimension vector generated by the pinned local encoder. |
| `metadata.chunk_id` | Canonical TablesDB `evidence_passage` row ID. |
| `metadata.owner_id`, `metadata.scope_key` | Opaque owner reference and a stable key for the exact version/generation pair. Use both for search filtering. Inputs come from the backend-authorized scope. |

Record protected Cloudinary asset IDs, coverage, chunking revision, embedding revision, collection and generation completeness in `document_version.version_info`. Write exactly one document ID, version ID, generation and embedding revision to `question_attempt.scope_snapshot` at acceptance. Check candidate ownership, version and generation against the canonical chunk before generating an answer. Vector records are derived private data and follow the source's deletion and recovery policy.

## Database read and write permissions

All table-level permissions in v4 are empty. The `notification_signal` table uses row security and the server grants read to exactly the intended recipient. All verified accounts get the same product access rules. FastAPI derives owner ID from the verified Appwrite session and checks account state, resource ancestry and current privacy restrictions on reads and writes. Never expose an inbox row, count, message or citation based only on a supplied ID or cursor. Deployment permissions never derive from a Qivo account.

| Identity | Read | Write |
| --- | --- | --- |
| Browser | Product reads through FastAPI. Direct Appwrite read is limited to its own Realtime signal row. | Product mutations through FastAPI. |
| FastAPI and allowed workers | Project key with `rows.read` and application owner/purpose checks. | `rows.write` only for runtime components that mutate rows. |
| Privacy control service | Independently scoped project key. | Independently secured restricted writer. |
| Migration tooling | Separate migration credential with the required metadata read scopes. | Table, column and index write scopes when applying. |

Keep provider keys, session secrets, passwords and bearer tokens out of domain rows and browser configuration. Use authorized FastAPI download/preview routes and keep protected file URLs out of persisted client data. [Appwrite TablesDB permissions](https://appwrite.io/docs/products/databases/tablesdb/permissions) · [Appwrite API key scopes](https://appwrite.io/docs/partners/project/api-keys#scopes)

Represent the chat history using the turn and attempt tables. No separate message table is required. Apply the same owner and resource restrictions before resolving a turn, attempt, citation or inbox target. Treat `notification.read_at` as a write-controlled field, which only the owner API sets. Use the same owner, expiry and visibility filters for unread counts and inbox results. Test the query shape and add an index only if the measured listing or count workload requires it.
