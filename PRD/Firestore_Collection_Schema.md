# Firestore collection schema

Clerk owns Google sign-in and issues the session token. FastAPI verifies it and uses its subject as `owner_id`. The browser reads application data through FastAPI. Firestore client access is denied by default, and server access uses IAM. [Firestore Security Rules](https://firebase.google.com/docs/firestore/security/rules-conditions)

| Collection | Document ID | Fields | Relationships and lifecycle |
|---|---|---|---|
| `profiles` | Verified Clerk user ID | `owner_id`, `identity_provider`, `created_at`, `updated_at` | FastAPI creates one app profile on the first authenticated workspace account check. Clerk retains email, Google identity, credentials, and sessions. |
| `profiles/{owner_id}/clerk_sessions` | SHA-256 of the verified Clerk session ID | `owner_id`, `authorized_party`, `token_issued_at`, `token_expires_at`, `updated_at` | Records the latest verified token timing per session. Automatic deletion through Firestore TTL requires billing and separate configuration. [Firestore billing](https://firebase.google.com/docs/firestore/pricing) |
| `documents` | Server-generated file ID | `owner_id`, `conversation_id`, `filename`, `size`, `status`, `revision`, `attempt_id`, `embedding_model`, `chunk_count`, `attempts`, `due`, `error`, `created_at`, `updated_at` | The API and worker identify the private original by owner and file ID. New originals can use SQLite or a private Cloud Storage bucket. |
| `ingestion_jobs` | Deterministic ID per document revision | `owner_id`, `document_id`, `revision`, `attempt_id`, `status`, `error`, `created_at`, `notification_pending` | The document and job update together in a Firestore transaction. The worker clears the notification flag transactionally during delivery. |
| `conversations` | Server-generated conversation ID | `owner_id`, `title`, `attachment_ids`, `created_at` | An attachment, its initial job, and its conversation link commit in one transaction. List by owner, then creation time and document ID. |
| `messages` | Deterministic turn ID from conversation and request ID | `owner_id`, `conversation_id`, `request_id`, `question`, `answer`, `document_ids`, `source_document_ids`, `citations`, `abstained`, `created_at` | Each record is one complete turn. Each embedded citation contains `document_id`, `chunk_id`, `filename`, `page`, and `quote`. |
| `notifications` | Lifecycle job ID or stable cleanup-failure ID | `owner_id`, `type`, `resource_id`, `title`, `body`, `read_at`, `created_at` | The worker delivers an owner-scoped inbox entry once and purges aged entries. |
| `conversation_deletions` | Deleted conversation ID | `owner_id`, `created_at` | Written atomically with parent deletion. The worker deletes scoped turns before removing the cleanup record. |
| `chunks` | Deterministic ID per attempt and chunk position | `owner_id`, `document_id`, `attempt_id`, `embedding_model`, `page`, `chunk_index`, `text`, `embedding` | Filter by owner, model, and active attempts before cosine search. Each embedding is a 384-dimensional Firestore vector. Recheck source document state before citing. [Firestore vector search](https://firebase.google.com/docs/firestore/vector-search) |

Firestore represents creation, update, and token times as UTC timestamps. `due` uses epoch seconds to match the current worker. The profile and session adapter writes Firestore records when `RAG_FIREBASE_PROFILES_ENABLED=true`. Set `RAG_FIREBASE_COLLECTIONS_ENABLED=true` to use Firestore for the remaining workspace records and vector queries.

## User validation and access

- The browser sends a Clerk session token with its workspace account request. FastAPI validates the signature, issuer, authorized frontend origin, time claims, and session state before using the subject.
- Profile initialization is idempotent. Firestore uses a transaction to create the profile and advance its session metadata. A retry or an older token leaves newer session metadata intact.
- Clerk issues the bearer token. FastAPI validates it on every protected request and persists only derived session metadata, never raw bearer or refresh tokens. Session metadata is observational and does not grant access.
- API record reads bind the verified owner to the resource query. Foreign resource IDs yield the same result as unknown IDs. Jobs and chunks also retain their parent document ID, and messages retain their parent conversation ID.
- Keep Clerk API keys in server-only settings and Firebase service-account files in the ignored backend secrets directory. The browser receives only the Clerk publishable key.

The [Firebase config](../backend/firebase.json), [indexes](../backend/firestore.indexes.json), and [rules](../backend/firestore.rules) define the deployment baseline. Firestore collections appear as verified requests write records. [Firestore data model](https://firebase.google.com/docs/firestore/data-model)

## Conversation history

The History screen lists conversations through `GET /api/v1/conversations`. FastAPI derives `owner_id` from the verified Clerk user ID and uses it in the Firestore query. Reopening a conversation checks that owner before listing its turns by `owner_id` and `conversation_id`. The API lists newer records first and uses the Firestore document ID to break timestamp ties. The transcript displays turns in chronological order and loads older pages on request.

New and reopened conversations use the same turn endpoint. Each successfully completed turn stores its question, answer, and citations together. A follow-up loads persisted turns for context. The browser scopes query caching by both Clerk user and session. A renewed session for the same user loads the same durable Firestore history.
