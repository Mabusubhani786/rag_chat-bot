# Firestore collection schema

Clerk owns Google sign-in and issues the session token. FastAPI verifies it and uses its subject as `owner_id`. The browser reads application data through FastAPI. Firestore client access is denied by default, and server access uses IAM. [Firestore Security Rules](https://firebase.google.com/docs/firestore/security/rules-conditions)

| Collection | Document ID | Fields | Relationships and lifecycle |
|---|---|---|---|
| `profiles` | Verified Clerk user ID | `owner_id`, `created_at`, `updated_at` | FastAPI creates one app profile on the first authenticated workspace account check. Clerk retains email, Google identity, credentials, and sessions. |
| `documents` | Server-generated file ID | `owner_id`, `filename`, `size`, `status`, `revision`, `attempt_id`, `embedding_model`, `chunk_count`, `attempts`, `due`, `error`, `created_at`, `updated_at`, `storage_generation` | The private original uses `users/{owner_id}/documents/{document_id}`. The worker opens only the registered object generation. |
| `ingestion_jobs` | Deterministic ID per document revision | `owner_id`, `document_id`, `revision`, `attempt_id`, `status`, `error`, `created_at` | The document and job update together in a Firestore transaction. |
| `conversations` | Server-generated conversation ID | `owner_id`, `title`, `created_at` | List by owner, then creation time and document ID. |
| `messages` | Deterministic turn ID from conversation and request ID | `owner_id`, `conversation_id`, `request_id`, `question`, `answer`, `document_ids`, `citations`, `abstained`, `created_at` | Each record is one complete turn. Each embedded citation contains `document_id`, `chunk_id`, `filename`, `page`, and `quote`. |
| `chunks` | Deterministic ID per attempt and chunk position | `owner_id`, `document_id`, `attempt_id`, `embedding_model`, `page`, `chunk_index`, `text`, `embedding` | Filter by owner, model, and active attempts before cosine search. Use a Firestore `Vector` with 384 dimensions for BGE. Recheck source document state before citing. [Firestore vector search](https://firebase.google.com/docs/firestore/vector-search) |

Firestore represents creation and update times as UTC timestamps. `due` uses epoch seconds to match the current worker. The Firestore adapter will persist the documented fields using the existing [backend domain models](../backend/app/schemas.py). The local and legacy adapters continue to use their current storage formats.

## User validation and access

- The browser sends a Clerk session token with its workspace account request. FastAPI validates the signature, issuer, authorized frontend origin, time claims, and session state before using the subject.
- Profile initialization is idempotent. SQLite uses the verified subject as both the profile ID and owner. The browser supplies neither value and has no profile write endpoint.
- API record reads bind the verified owner to the resource query. Foreign resource IDs yield the same result as unknown IDs. Jobs and chunks also retain their parent document ID, and messages retain their parent conversation ID.
- Keep Clerk API keys in server-only settings and Firebase service-account files in the ignored backend secrets directory. The browser receives only the Clerk publishable key.

The [Firebase config](../backend/firebase.json), [indexes](../backend/firestore.indexes.json), and [rules](../backend/firestore.rules) are ready for review in the repository. Firestore collections appear as real records are written. Deployment and the Firestore data adapter are separate from Clerk login. [Firestore data model](https://firebase.google.com/docs/firestore/data-model)
