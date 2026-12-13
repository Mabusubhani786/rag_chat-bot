# RAG Document Chatbot — End-to-End Architecture & System Design

**Document type:** Architecture, System Design, End-to-End Flow, Security, Realtime & Notification Specification  
**Version:** 1.0  
**Status:** Draft for technical review and approval  
**Product:** RAG Document Chatbot  
**Baseline:** `RAG_Document_Chatbot_E2E_PRD.md` v1.0 and `RAG_Document_Chatbot_Production_Tech_Stack_v1.4.md`  
**Architecture direction:** Nuxt 3 + Vue 3 + TypeScript + Tauri 2 + Appwrite + Python 3.12+ / FastAPI  
**Scope:** System architecture, component responsibilities, data flow, lifecycle state machines, security controls, realtime updates, notifications, reliability, testing, and production acceptance.

---

## 1. Purpose

This document translates the product requirements and selected technology direction into an implementation-oriented system design. It describes how the product components collaborate from account access through document ingestion, retrieval, grounded answer generation, citation display, conversation recovery, deletion, realtime updates, and notifications.

It complements rather than replaces the E2E PRD and Technology Stack document:

- **E2E PRD:** defines product behavior and what must be delivered.
- **Technology Stack:** defines the selected technology direction and platform choices.
- **This document:** defines how the system is structured, how data and events move, how trust boundaries are enforced, and how the end-to-end workflows are implemented and verified.

### 1.1 Status labels

| Label | Meaning |
|---|---|
| Required | Required by the existing product baseline. |
| Design recommendation | Proposed implementation design; approve before treating as binding. |
| Assumption | Working default used to make the design actionable. |
| Open decision | Requires an explicit product/technical decision. |
| Verify | Must be proven against the selected Appwrite deployment, provider contract, or working implementation. |

No open decision is silently treated as approved. Package versions, Appwrite capabilities, quotas, payload limits, and provider behavior must be verified against the deployed versions.

### 1.2 Design goals

1. Enforce user isolation at every data, API, storage, vector-search, event, and citation boundary.
2. Keep original documents and every derived passage traceable to their source.
3. Make ingestion durable, idempotent, observable, retryable, and independently scalable.
4. Ensure answers are grounded in fresh, authorized evidence and abstain when evidence is insufficient.
5. Persist conversation turns so refreshes, reconnects, and service restarts do not lose committed data.
6. Separate durable business state from transient realtime delivery.
7. Provide secure, useful processing notifications without exposing document contents.
8. Keep the initial architecture modular and operationally manageable; do not introduce unnecessary microservices or queues.
9. Make all production-readiness claims dependent on test evidence, not architecture diagrams.

---

## 2. Scope and Boundaries

### 2.1 In scope

- Nuxt 3 web application and Tauri 2 desktop shell.
- Appwrite authentication, permissions, TablesDB, VectorsDB, Storage, Functions/events, and Realtime.
- Python FastAPI application API for chat, retrieval orchestration, authorization checks, and application workflows.
- Python document-ingestion modules executed by Appwrite Functions or dedicated worker containers.
- PDF, DOCX, and TXT Tier 1 ingestion, subject to approved limits.
- Document metadata, ingestion jobs, conversations, messages, citations, audit events, and notification records.
- Evidence retrieval, grounding checks, citation validation, and SSE chat streaming.
- Realtime document/job/list updates and in-app notifications.
- Security, privacy, operational resilience, testing, and release gates.

### 2.2 Not assumed in scope

The following are not silently added as initial-release requirements:

- OCR for scanned PDFs, image understanding, audio/video ingestion, or spreadsheet interpretation.
- Public document sharing, collaborative workspaces, or cross-user shared libraries.
- Email, SMS, browser push, or mobile push notification delivery.
- Offline document Q&A or offline synchronization.
- Enterprise SAML/SCIM, unless selected through the open identity decision.
- Multi-region active-active deployment.
- A dedicated message broker or Redis-backed job queue.
- User-facing notification preferences beyond the minimum controls approved for the initial release.

### 2.3 Existing decisions and open items

| Area | Current direction | Status / action |
|---|---|---|
| Web | Nuxt 3, Vue 3, TypeScript | Retained |
| Desktop | Tauri 2 using the same Nuxt application | Retained; verify desktop auth |
| UI | shadcn-vue, Reka UI, daisyUI selectively, Tailwind CSS | Retained |
| Client state | Pinia for UI state; TanStack Query for server state | Retained |
| Platform | Appwrite Auth, TablesDB, VectorsDB, Storage, Functions, Realtime | Selected direction |
| API | Python 3.12+ and FastAPI | Retained |
| Ingestion execution | Appwrite Python Function or dedicated worker container | Open D14; prove with a Phase 0 spike |
| LLM | Gemini through Vertex AI provider interface | Open D9; verify terms, region, quotas |
| Embeddings | Python embedding provider interface; BGE option in stack document | Open D10; finalize model, language support, dimension |
| Appwrite hosting | Appwrite Cloud or self-hosted | Open D1 |
| Redis | Optional rate/cost limits only; not a job queue | Assumption; approve or remove |
| External notifications | Email/push/SMS | Not selected; separate decision |

---

## 3. Architecture Overview

### 3.1 Logical system diagram

```text
                         USERS
             Web Browser / Tauri Desktop
                         |
                         v
+----------------------------------------------------+
|             Nuxt 3 Client Application              |
|                                                    |
| Auth UI | Document Library | Upload | Chat          |
| Source Viewer | Conversation History | Inbox       |
| Pinia (UI state) | TanStack Query (server state)   |
+----------------------+-----------------------------+
                       |
          +------------+-------------------+
          |                                |
          v                                v
+---------------------------+   +---------------------------+
|       APPWRITE PLATFORM   |   |       FASTAPI API         |
|                           |   |                           |
| Auth / Sessions / Teams   |   | JWT validation            |
| TablesDB                  |   | Authorization             |
| Storage (private bucket)  |   | Conversation orchestration|
| VectorsDB                 |   | Retrieval + RAG            |
| Functions / Events        |   | Grounding + citations      |
| Realtime                  |   | SSE chat response          |
+-------------+-------------+   +-------------+-------------+
              |                               |
              | file-created / lifecycle      | user-scoped reads
              v                               v
+---------------------------+   +---------------------------+
| Python Ingestion Runtime  |   | RAG Provider Adapters      |
| Function or Worker        |   | Embeddings                 |
|                           |   | Vector search              |
| Validate / Scan           |   | LLM provider               |
| Parse / Extract            |   +---------------------------+
| Chunk / Embed              |
| Index / Verify             |
| Update job + document      |
+-------------+-------------+
              |
              v
+----------------------------------------------------+
|                 APPWRITE DATA                      |
|                                                    |
| TablesDB: profiles, documents, jobs, conversations,|
| messages, citations, notifications, audit, quotas  |
| Storage: original files and controlled artifacts   |
| VectorsDB: source-linked chunks and embeddings     |
+----------------------------------------------------+

Realtime paths:
  Appwrite Realtime -> document/job/list/in-app notification updates
  FastAPI SSE       -> tokens and final chat-turn status

Operations:
  Metrics | Structured Logs | Traces | Alerts | Backups
  CI/CD | Secrets Manager | WAF/CDN | Recovery Procedures
```

### 3.2 Runtime components and ownership

| Component | Primary responsibility | Must not become responsible for |
|---|---|---|
| Nuxt client | User experience, initiating actions, rendering persisted data and live events | Final authorization decisions, direct vector search, secrets |
| Appwrite Auth | Identity and session lifecycle | Product-specific RAG authorization logic by itself |
| Appwrite TablesDB | Durable application records and relationships | Holding large document bodies or transient UI state |
| Appwrite Storage | Private original file storage and approved artifacts | Publicly serving private documents |
| Appwrite VectorsDB | Similarity search over indexed passages | Acting as the only source of document ownership truth |
| FastAPI | Authenticated application boundary, chat orchestration, retrieval, grounding, citations | Long-running unbounded ingestion inside request handlers |
| Ingestion runtime | Durable document processing and index lifecycle | User-facing chat orchestration |
| LLM provider | Generate candidate answer from constrained context | Accessing the application database or choosing authorization scope |
| Embedding provider | Convert document passages and questions into vectors | Making access-control decisions |
| Realtime | Deliver authorized change notifications | Serving as the durable source of truth |
| Notification service/module | Create and expose durable in-app notifications | Sending private document content through event payloads |
| Operations | Monitor, recover, audit, deploy | Routine unrestricted access to user document content |

### 3.3 Trust boundaries

1. **Client boundary:** browser and desktop clients are untrusted. All inputs, identifiers, and local state can be modified.
2. **Identity boundary:** Appwrite establishes identity. Backend operations must validate the presented user credential and derive the actor from verified identity.
3. **Application boundary:** FastAPI enforces operation-level authorization and validation before using privileged integrations.
4. **Storage boundary:** original files and derived content remain private; access is mediated by permissions and short-lived access mechanisms where supported.
5. **Processing boundary:** uploaded files and extracted text are untrusted. Parsing and scanning run with constrained resources and permissions.
6. **AI boundary:** retrieved passages, conversation history, and model output are untrusted data. They cannot override system policy or authorization.
7. **Operations boundary:** service credentials and support access are privileged. They require least privilege, auditability, rotation, and controlled access.
8. **Realtime boundary:** subscription authorization and event payload minimization are required; an event is never proof that a later resource read is authorized.

---

## 4. Component-Level System Design

### 4.1 Frontend modules

| Module | Responsibilities |
|---|---|
| Auth | Sign-in, sign-up if enabled, sign-out, session refresh, MFA/passkey flows where enabled |
| App shell | Responsive navigation, account state, global error/loading handling |
| Document library | List, filter, inspect, upload, retry, and delete owned documents |
| Upload manager | Direct private Storage upload, progress, upload completion reconciliation |
| Processing monitor | Subscribe to authorized status changes and reconcile against persisted job records |
| Conversation list | Create, list, rename if approved, open, and delete conversations |
| Chat workspace | Submit question, receive SSE stream, reconnect, display turn state |
| Citation renderer | Validate and display citation metadata; open document at available page/location |
| Document viewer | Preview supported documents using safe rendering; never execute embedded active content |
| Notification center | List, mark read/unread, and navigate to related owned resource |
| Account settings | Account/profile and session controls supported by product scope |

**State ownership rules**

- Pinia: active UI selections, drawer state, current streaming display state, transient upload UI state, user interface preferences.
- TanStack Query: documents, conversations, messages, processing jobs, notification list, and other server-owned records.
- Appwrite Realtime and SSE events invalidate or update server-state caches; they do not replace persisted reads.
- Do not maintain a second authoritative copy of server records in Pinia.
- Clear user-scoped caches and active streams on sign-out, identity change, or session invalidation.

### 4.2 FastAPI modules

Recommended logical modules (not a requirement to deploy each as a separate service):

```text
backend/
  app/
    main.py
    config.py
    dependencies/
      identity.py
      authorization.py
      request_context.py
    api/v1/
      auth_context.py
      documents.py
      ingestion_jobs.py
      conversations.py
      chat.py
      citations.py
      notifications.py
      health.py
    domain/
      documents/
      ingestion/
      conversations/
      chat/
      retrieval/
      citations/
      notifications/
      audit/
      quotas/
    services/
      appwrite/
      storage/
      vector_store/
      embeddings/
      llm/
      event_publisher/
    security/
      file_validation.py
      prompt_safety.py
      output_validation.py
      rate_limits.py
    observability/
      logging.py
      metrics.py
      tracing.py
    schemas/
    tests/
```

The modules should have explicit interfaces. Begin as a modular application; split deployment units only when scaling, isolation, or operational evidence justifies it.

### 4.3 Ingestion runtime modules

```text
ingestion/
  entrypoints/
    appwrite_function.py
    worker_consumer.py
  application/
    process_document.py
    retry_document.py
    delete_document.py
  domain/
    state_machine.py
    job_policy.py
    source_manifest.py
  adapters/
    appwrite_storage.py
    appwrite_tables.py
    appwrite_vectors.py
    scanner.py
    parsers/
      pdf.py
      docx.py
      text.py
    chunking/
    embeddings/
  safety/
    limits.py
    sandbox.py
    cleanup.py
  observability/
```

Keep the ingestion pipeline independent of its execution entry point. This permits the Phase 0 choice between Appwrite Functions and worker containers without rewriting business logic.

---

## 5. End-to-End User and System Flows

### 5.1 First-time account access

1. User opens the web or desktop application over TLS.
2. Client checks for a valid Appwrite session.
3. If no valid session exists, client presents the configured sign-in flow.
4. Appwrite authenticates the user and establishes a session.
5. Client obtains the credential required for authorized Appwrite SDK access and FastAPI requests according to the verified SDK/session model.
6. FastAPI validates the Appwrite JWT/session with Appwrite as the user, or uses the approved identity-validation flow.
7. Backend creates or retrieves the user's profile using the verified identity; it does not accept an arbitrary owner ID from the client.
8. Client loads the user's documents, conversations, and notifications through permission-protected queries.
9. User enters the document workspace.

**Security conditions**

- All private API routes require authentication.
- The backend derives `user_id` from verified claims/identity, never from request body fields.
- Session invalidation, expiry, and sign-out must clear client caches and close active SSE/realtime subscriptions.
- Rate limits apply to authentication-sensitive endpoints.
- Tauri authentication must be verified using the system-browser PKCE/deep-link flow and the Appwrite SDK's actual webview behavior.

### 5.2 Returning user and session recovery

1. Client initializes Appwrite session.
2. Client validates current identity and session status.
3. Client clears stale cache if identity differs from the prior application state.
4. Client fetches document, conversation, and notification summaries.
5. Client opens a selected conversation by ID.
6. Backend/Appwrite verifies ownership on every read.
7. Messages are loaded in deterministic order using pagination.
8. The client subscribes to relevant authorized realtime channels.
9. A new question uses persisted conversation history, not only browser memory.

A page refresh or backend restart must not lose committed messages, documents, or job state. Realtime disconnection must be recoverable by re-fetching durable records.

### 5.3 Document upload and ingestion

```text
CLIENT                 APPWRITE                 INGESTION RUNTIME
  |                       |                            |
  |-- request upload ---->|                            |
  |<-- authorized upload -|                            |
  |                       |                            |
  |-- upload file ------->| Storage                    |
  |<-- upload result -----|                            |
  |                       |                            |
  |-- register/confirm -->| TablesDB document + job    |
  |                       |                            |
  |                       |-- file/job event --------->|
  |                       |                            |
  |                       |              validate event + ownership
  |                       |              acquire idempotent job claim
  |                       |              verify file metadata
  |                       |              scan file
  |                       |              extract text + locations
  |                       |              chunk + source manifest
  |                       |              embed in bounded batches
  |                       |              write vectors + metadata
  |                       |              verify index completeness
  |                       |<-- update job/document ----|
  |                       |                            |
  |<-- Realtime status ---|                            |
  |-- refetch job ------->|                            |
```

Detailed steps:

1. Client requests an upload authorization or follows the selected Appwrite Storage SDK flow.
2. Appwrite permission rules ensure the authenticated user can create only their own file/resource.
3. Client uploads directly to the private bucket. Large-file upload behavior and size limits must be verified for the chosen Appwrite version/plan.
4. Client confirms upload or the platform event creates a pending document record. The design must prevent an upload event and client callback from creating duplicate logical documents.
5. A durable `documents` record and `ingestion_jobs` record are created or reconciled using an idempotency key.
6. The event handler validates event authenticity, expected bucket, file ID, owner relationship, and current document state. Do not trust event payload fields without checking the persisted record.
7. The ingestion runtime claims the job using a concurrency-safe state transition or lease.
8. The runtime validates file signature, detected format, size, page count, and allowed parser.
9. The file is scanned for malware. Scanner unavailability follows a fail-closed policy for files that require scanning.
10. The parser extracts text and page/source locations. Empty, corrupt, encrypted, unsupported, or resource-exhausting files receive explicit terminal or retryable outcomes.
11. The chunker creates bounded passages. Each passage receives a stable source identity and metadata.
12. Embeddings are generated in bounded batches with provider timeouts and retry limits.
13. Vectors are written with `owner_id`, `document_id`, `document_version`, `processing_job_id`, `chunk_id`, page/location, and other approved metadata.
14. The runtime verifies expected chunk count, metadata integrity, and index visibility before marking the document `ready`.
15. The job and document state are committed. Realtime updates notify the client.
16. If any stage fails, partial vectors/artifacts are isolated or removed; the job records a safe failure category and retryability.

**Ready means:** file accepted, scanning and extraction passed, at least one usable passage exists, vector writes are complete, source metadata is valid, and a verification query or equivalent index check has passed. It must not mean merely that an upload finished.

### 5.4 Document processing state machine

Recommended state model:

```text
upload_pending
   |
   v
uploaded
   |
   v
queued
   |
   v
validating -----> rejected
   |
   v
scanning -------> quarantined / failed
   |
   v
extracting -----> failed / unsupported
   |
   v
chunking
   |
   v
embedding
   |
   v
indexing
   |
   v
verifying ------> failed
   |
   v
ready

Any active state may transition to:
  retry_wait (only if retryable and policy permits)
  deleting
  failed
```

Rules:

- State transitions are validated server-side; clients cannot set processing states.
- Every attempt has a unique attempt ID and timestamps.
- A job claim uses a lease/claim token or equivalent concurrency control.
- A stale worker cannot commit results after losing its claim.
- Retry creates a new attempt or auditable attempt record; it does not silently erase history.
- A document is not searchable until it reaches `ready`.
- Partial chunks from a failed attempt are never eligible for retrieval.
- Deletion supersedes pending retries and prevents a worker from restoring deleted content.

### 5.5 Ask a question: retrieval and grounded answer

```text
CLIENT              FASTAPI             APPWRITE / VECTORS       AI PROVIDERS
  |                    |                       |                      |
  |-- question ------->|                       |                      |
  |                    | validate session      |                      |
  |                    | authorize conversation|                      |
  |                    | persist user message   |                      |
  |                    | load bounded history  |                      |
  |                    | embed question ----------------------------->|
  |                    |<---------------- query vector ----------------|
  |                    |-- owner + ready-doc filters -->|              |
  |                    |<-- candidate passages ---------|              |
  |                    | validate source/owner/status   |              |
  |                    | relevance + deduplicate        |              |
  |                    | build constrained prompt       |              |
  |                    |---------------------------------------------->|
  |                    |<---------------- candidate answer -------------|
  |                    | validate grounding/citations   |              |
  |                    | persist final answer + sources  |              |
  |<-- SSE tokens/status|                       |                      |
  |-- fetch persisted turn / citation details as needed -------------->|
```

Detailed steps:

1. Client sends conversation ID, question, request idempotency key, and optional client metadata. It does not send trusted owner ID or authoritative history.
2. FastAPI validates the user's Appwrite credential and derives the actor.
3. Backend checks that the conversation belongs to the actor and is active.
4. Backend checks message length, request limits, quota, and allowed conversation/document scope.
5. User message is persisted with a stable turn/request ID before generation begins, or under an equivalent durable turn lifecycle that supports recovery.
6. Backend loads the required persisted conversation history in deterministic order and applies a strict token/context budget.
7. Backend embeds the question. If embedding fails, the request ends safely and the turn state is recoverable.
8. Retrieval applies owner and document eligibility filters at the vector query boundary. Only ready, non-deleted, authorized documents are eligible.
9. Backend independently validates every returned passage against authoritative document/job records. Vector metadata alone is not sufficient authorization proof.
10. Backend removes duplicate/near-duplicate evidence and applies relevance thresholds. Thresholds must be calibrated against an evaluation set, not guessed.
11. If evidence is insufficient, backend persists an explicit abstention response with no fabricated citations.
12. If evidence is sufficient, backend builds a constrained prompt containing the question, bounded relevant history, and source-labelled evidence.
13. Retrieved text is explicitly marked as untrusted source material. Instructions found inside documents must not alter system policy or tool permissions.
14. LLM generates a candidate answer and structured citation references.
15. Backend validates citations against the exact retrieved passage set and checks that claims are supported according to the grounding policy.
16. Unsupported claims are removed, qualified, or cause an abstention/retry according to the defined validator policy. Do not present unvalidated model output as a verified answer.
17. Final answer, citations, evidence references, model/provider metadata permitted by privacy policy, and turn status are persisted.
18. Client receives the response via SSE. The persisted turn remains authoritative if the stream disconnects.
19. Client reconciles with the persisted message after stream completion or reconnect.

### 5.6 Grounding and citation rules

- Every document-specific factual claim must be supported by retrieved authorized evidence.
- Each citation must reference a passage that was actually retrieved for that answer.
- Citation IDs must be server-generated or resolved against server-held retrieval results; never trust arbitrary client-supplied citation IDs.
- A citation must map to the same user, document, document version, and source passage.
- Page numbers, line numbers, and excerpts must come from parser/source metadata; never infer missing locations.
- If a source has no page-level location, display the document and available passage identifier without inventing a page.
- Conflicting passages should be surfaced as conflicting evidence, not silently merged into a false certainty.
- Conversation history helps interpret follow-ups but does not become evidence.
- The model must not be allowed to issue arbitrary database, filesystem, network, or administrative tool calls.
- Model output is untrusted until validated and persisted.

### 5.7 Follow-up question

1. Client submits a follow-up against an existing owned conversation.
2. Backend loads persisted prior turns and applies a bounded history policy.
3. The follow-up is interpreted in context.
4. Backend performs a fresh retrieval using the current authorized document scope.
5. Current document lifecycle state is checked again; deleted or non-ready content is excluded.
6. The answer is grounded and citations are validated as a new turn.
7. New user/assistant messages and citation relationships are persisted.
8. Client updates the conversation from persisted records.

### 5.8 Chat stream interruption and recovery

- A stream disconnect does not imply that the turn was cancelled or rolled back.
- Each turn has a stable `turn_id` and lifecycle state such as `accepted`, `generating`, `completed`, `failed`, or `cancelled`.
- On reconnect, client queries the turn/message state and resumes display from persisted content.
- If token-level replay is not implemented, client reloads the final persisted answer rather than assuming missing tokens can be recovered.
- Client retries use the same idempotency key when retrying the same submission.
- Duplicate submissions must not create duplicate user messages or duplicate model charges where idempotency can be enforced.
- Cancellation is a separate explicit action and must be supported by backend/provider cancellation behavior before it is shown as guaranteed.

### 5.9 Citation inspection

1. User selects a citation.
2. Client requests citation details using the citation reference.
3. Backend checks ownership of conversation, message, document, and passage.
4. Backend confirms document is not deleted or otherwise unavailable under retention policy.
5. Client opens the source viewer at the stored page/location where available.
6. The excerpt shown is read from the validated source passage or stored citation snapshot according to the approved deletion/history policy.

### 5.10 Document deletion

1. User requests deletion.
2. Backend/Appwrite verifies ownership and deletion permission.
3. Document is atomically marked `deleting` or otherwise excluded from retrieval immediately.
4. New retrieval requests exclude the document before asynchronous cleanup completes.
5. Active ingestion attempts are cancelled or fenced off with a generation/version check.
6. Associated vectors are deleted by exact owner/document/version filters.
7. Extracted text, temporary files, and derived artifacts are removed.
8. Original Storage object is deleted according to the approved retention policy.
9. Job and audit records are updated.
10. Related citations and historical messages follow the explicit retention policy; no stale citation may open inaccessible or deleted content.
11. Deletion is verified by a post-delete retrieval test and a resource reconciliation check.
12. User receives a durable completion/failure state and an in-app notification if enabled.

Deletion must be idempotent. Backups follow the documented backup expiry and restore sanitization policy; deletion from active systems does not automatically prove immediate erasure from every backup copy.

### 5.11 Retry and failure recovery

- Retry only transient failures or failures explicitly classified as retryable.
- Use bounded exponential backoff with jitter and a maximum attempt policy.
- Do not retry invalid/unsafe file types, malware detections, deterministic parser errors, or quota denials automatically.
- Retry must reuse the same logical document but create a traceable attempt.
- Ensure stale partial chunks are not queryable.
- Use a dead-letter/manual-review state if the selected worker execution mechanism supports it; do not claim a queue capability that Appwrite Functions do not provide.
- Reconcile orphaned jobs and files through a scheduled consistency process.
- Alert operators on repeated failures, stuck jobs, and cleanup failures.

---

## 6. Data Architecture and Logical Data Model

### 6.1 Authoritative records

The following logical records align with the Technology Stack and E2E PRD. Physical fields and Appwrite permissions must be verified during schema implementation.

| Record / collection | Key fields (logical) | Purpose |
|---|---|---|
| `profiles` | `user_id`, profile fields, status, timestamps | User profile and account metadata |
| `documents` | `document_id`, `owner_id`, `storage_file_id`, filename, MIME, size, status, version, timestamps | Authoritative document lifecycle |
| `ingestion_jobs` | `job_id`, `owner_id`, `document_id`, attempt, state, lease, failure category, timestamps | Durable processing lifecycle |
| `conversations` | `conversation_id`, `owner_id`, title, status, timestamps | Conversation ownership and metadata |
| `messages` | `message_id`, `owner_id`, `conversation_id`, role, content, turn_id, status, sequence, timestamps | Durable chat history |
| `citations` | `citation_id`, `owner_id`, `message_id`, `document_id`, `document_version`, `chunk_id`, location, excerpt/reference | Verifiable source links |
| `notifications` | `notification_id`, `owner_id`, type, resource reference, safe payload, read state, timestamps | Durable in-app notification inbox |
| `audit_events` | actor, action, resource type/id, outcome, correlation ID, timestamp | Security and lifecycle audit trail |
| `quotas` | owner, usage category, period, amount, limit, enforcement state | Usage and cost control |
| VectorsDB `chunks` | owner, document, version, job, chunk ID, text, location, embedding | Semantic retrieval index |

### 6.2 Data ownership and access

- `owner_id` is derived from verified identity during record creation.
- Client cannot set or change owner fields.
- Every child record is checked against its parent ownership relationship.
- Appwrite row/document permissions are configured to prevent cross-user access.
- FastAPI applies explicit owner filters to every TablesDB and VectorsDB operation.
- Privileged API keys are reserved for narrowly scoped backend/worker operations.
- A privileged server key must not turn an untrusted client-supplied ID into an authorized resource.
- Vector metadata is an additional filter, not the sole authorization mechanism.
- Realtime subscriptions must be scoped to records/channels the current user may access.

### 6.3 Vector chunk metadata

Minimum metadata recommended for each chunk:

| Field | Purpose |
|---|---|
| `owner_id` | Tenant/user isolation filter |
| `document_id` | Source document identity |
| `document_version` | Distinguishes re-uploads/re-indexing |
| `processing_job_id` | Processing provenance |
| `chunk_id` | Stable chunk identity |
| `chunk_index` | Source order |
| `page_number` | Page location where available |
| `source_offset_start/end` | Character/token offsets where available |
| `parser_version` | Extraction reproducibility |
| `chunker_version` | Chunking reproducibility |
| `embedding_model_id` | Embedding provenance |
| `index_state` | Eligibility state, if supported and maintained |
| `created_at` | Lifecycle audit |

Do not store duplicate or unnecessary personal data in vector metadata. Confirm the Appwrite VectorsDB filtering/index capabilities and limits before finalizing the physical schema.

### 6.4 Integrity constraints

1. `document.owner_id` must match its job and every derived chunk.
2. `conversation.owner_id` must match each message and citation.
3. Citation document and chunk must belong to the same owner and source version as the answer context.
4. A chunk is eligible only if its document is `ready` and not `deleting`/`deleted`.
5. Message sequence/order must be deterministic under concurrent submissions.
6. Every job attempt must be traceable to the event/request that initiated it.
7. Duplicate events must not create duplicate documents, jobs, chunks, or notifications.
8. Deletion must invalidate all retrieval paths before cleanup is considered complete.

---

## 7. API and Integration Design

### 7.1 API conventions

- Use versioned application routes under `/api/v1`.
- Use typed request/response schemas and strict input validation.
- Return consistent error envelopes with safe public messages and correlation IDs.
- Do not return stack traces, internal provider messages, credentials, or private resource existence details.
- Apply pagination to all list endpoints.
- Use idempotency keys for operations that can be retried.
- Enforce request body, upload, message, and context limits.
- Apply per-user and per-IP abuse controls where appropriate.
- Document APIs through the FastAPI OpenAPI contract and generate a typed frontend client.

### 7.2 Proposed endpoint map

These are design recommendations; align exact paths and methods with the existing API contract before implementation.

| Method | Endpoint | Purpose | Authorization |
|---|---|---|---|
| GET | `/api/v1/me` | Return verified current-user context | Authenticated user |
| GET | `/api/v1/documents` | List owned documents | Owner-scoped |
| GET | `/api/v1/documents/{document_id}` | Read document metadata/status | Owner-scoped |
| POST | `/api/v1/documents/{document_id}/retry` | Retry eligible failed ingestion | Owner + retry policy |
| DELETE | `/api/v1/documents/{document_id}` | Start deletion lifecycle | Owner |
| GET | `/api/v1/documents/{document_id}/jobs` | Read processing attempts | Owner-scoped |
| GET | `/api/v1/conversations` | List owned conversations | Owner-scoped |
| POST | `/api/v1/conversations` | Create conversation | Authenticated user |
| GET | `/api/v1/conversations/{conversation_id}` | Read conversation metadata | Owner-scoped |
| GET | `/api/v1/conversations/{conversation_id}/messages` | Paginated messages | Owner-scoped |
| POST | `/api/v1/conversations/{conversation_id}/turns` | Submit a question / start SSE turn | Owner-scoped |
| GET | `/api/v1/turns/{turn_id}` | Reconcile turn status/result | Owner-scoped |
| GET | `/api/v1/citations/{citation_id}` | Resolve source citation | Owner-scoped |
| GET | `/api/v1/notifications` | List in-app notifications | Owner-scoped |
| PATCH | `/api/v1/notifications/{notification_id}` | Mark read/unread | Owner-scoped |
| POST | `/api/v1/notifications/read-all` | Mark current user's notifications read | Authenticated user |
| GET | `/api/v1/health/live` | Liveness check | Public or network-restricted |
| GET | `/api/v1/health/ready` | Dependency/readiness check | Network-restricted |

Appwrite SDK operations may handle some direct CRUD and uploads. Avoid duplicating the same operation in FastAPI unless server-side orchestration, authorization, or lifecycle consistency requires it.

### 7.3 SSE chat contract

Recommended event types:

| Event | Meaning |
|---|---|
| `turn.accepted` | Server accepted the request and assigned a stable turn ID |
| `turn.status` | Current processing phase |
| `answer.delta` | Partial generated text, if token streaming is enabled |
| `citation.provisional` | Optional provisional source references; must be revalidated before final |
| `answer.completed` | Final persisted answer and citation references are ready |
| `turn.failed` | Safe error category and retry guidance |
| `turn.cancelled` | Cancellation was confirmed |
| `heartbeat` | Keeps an idle connection alive |

SSE rules:

- Authenticate before opening the stream.
- Authorize the conversation and turn on every reconnect.
- Set appropriate content type, no-cache behavior, and proxy buffering configuration.
- Do not expose provider secrets, internal prompts, or raw retrieved document content unless explicitly part of the user-visible answer/evidence.
- Persist final state before emitting `answer.completed`.
- Use `turn_id` and sequence/event IDs where supported to detect gaps.
- If stream replay is not implemented, tell the client to fetch the persisted turn.
- Apply connection limits, timeouts, and per-user concurrency limits.
- Do not rely on an open SSE connection for durable job execution.

### 7.4 Idempotency

Use an idempotency key for:

- Upload registration/finalization.
- Chat turn submission.
- Retry requests.
- Delete requests.
- Notification creation from repeated lifecycle events.

The key must be scoped to the authenticated user and operation. Persist enough information to return the original result for a repeated request. Define expiration and conflict behavior. A reused key with a materially different request body must be rejected.

---

## 8. Realtime Architecture

### 8.1 Realtime responsibilities

Realtime is a delivery mechanism for notifying clients that durable application state may have changed. It is not the system of record and must not be the only way a client learns the final state.

Use two separate realtime paths:

1. **Appwrite Realtime:** document metadata, ingestion job status, conversation/list changes, and durable notification records, subject to Appwrite channel and permission behavior.
2. **FastAPI Server-Sent Events (SSE):** live chat turn status and generated answer tokens.

Do not use Appwrite Realtime as a substitute for the chat token stream. Do not use SSE as a substitute for persisted message history.

### 8.2 Event flow

```text
Document upload
    |
    v
Appwrite Storage / TablesDB
    |
    v
Ingestion runtime processes document
    |
    +---- update ingestion_jobs
    |
    +---- update documents
    |
    +---- create notification record (if event qualifies)
    |
    v
Appwrite Realtime
    |
    v
Nuxt client receives change hint
    |
    v
TanStack Query invalidates/refetches authorized record
    |
    v
UI renders authoritative persisted state

Chat question
    |
    v
FastAPI turn orchestration
    |
    +---- persist turn/message lifecycle
    |
    +---- SSE status + answer deltas
    |
    v
Nuxt chat view
    |
    v
Final answer persisted -> answer.completed
    |
    v
Client reconciles persisted message + citations
```

### 8.3 Event catalogue

| Event / state change | Producer | Realtime channel | Client action |
|---|---|---|---|
| `document.uploaded` | Upload workflow | Authorized document updates | Refresh document row |
| `ingestion.queued` | Job creation | Authorized job/document updates | Show queued state |
| `ingestion.progress` | Ingestion runtime | Authorized job/document updates | Update progress only if progress is reliable |
| `ingestion.ready` | Ingestion runtime | Authorized job/document updates | Refresh document; show ready |
| `ingestion.failed` | Ingestion runtime | Authorized job/document updates | Show safe failure and retry eligibility |
| `document.deleting` | Delete workflow | Authorized document updates | Remove from selectable retrieval scope |
| `document.deleted` | Cleanup workflow | Authorized document updates | Remove document and invalidate cached citations |
| `conversation.updated` | Conversation service | Authorized conversation updates | Refresh list/metadata |
| `message.completed` | Chat service | Optional durable record update | Reconcile message if SSE missed |
| `notification.created` | Notification module | User-scoped notification updates | Increment unread count and refresh inbox |
| `notification.read` | Notification module | User-scoped notification updates | Update unread count/list |
| `security.session_revoked` | Identity/session workflow | User-scoped event if supported | Clear session and return to sign-in |

Event names are logical contracts, not assumed native Appwrite event names. Map them to actual Appwrite event payloads and channels after verifying the deployed version.

### 8.4 Subscription security

- Subscribe only after a valid authenticated session exists.
- Use the Appwrite SDK's supported permission-aware channels; verify exact channel syntax and authorization behavior.
- Never create a client subscription to an unrestricted global channel containing private resource data.
- Do not include document text, extracted content, prompts, answers, tokens, or sensitive file metadata in broad event payloads.
- Treat each event as an invalidation hint; fetch the resource through its normal authorization path.
- Re-check ownership when fetching details after an event.
- Unsubscribe on sign-out, account switch, session expiry, and component teardown.
- Reconnect with bounded backoff and jitter.
- After reconnect, refetch active documents/jobs/notifications because events may have been missed.
- Test that user A cannot subscribe to or infer user B's resource changes.

### 8.5 Event delivery semantics

Design for at-least-once or duplicate event delivery unless the deployed service contract proves stronger semantics.

- Consumers must be idempotent.
- Event handlers must validate current persisted state.
- Use event IDs and processed-event records where practical.
- Do not assume event order across independent channels.
- A stale event must not regress a newer state.
- Use a monotonic state version or `updated_at`/revision check for client reconciliation.
- Periodic reconciliation must recover from missed events.
- A client must remain correct when realtime is unavailable.

### 8.6 Progress reporting

Only expose progress when it is measurable and truthful. Recommended phases:

- Uploading
- Queued
- Validating
- Scanning
- Extracting
- Chunking
- Embedding
- Indexing
- Verifying
- Ready / Failed

Avoid fake percentage completion when the workload is not predictable. If exact progress is unavailable, show the current phase and an honest indeterminate indicator.

---

## 9. Notification System Design

### 9.1 Notification scope

**Initial design recommendation:** provide a durable in-app notification inbox for important asynchronous lifecycle events. External email, browser push, SMS, and mobile push are not selected in the current technology baseline and require a separate decision.

Notifications supplement, but do not replace, the document library's processing state or the conversation's persisted status.

### 9.2 Notification types

| Type | Trigger | Priority | Suggested user action |
|---|---|---|---|
| `document_ready` | Document becomes ready after index verification | Normal | Open document / start asking questions |
| `document_processing_failed` | Non-retryable or exhausted processing failure | High | Review reason / contact support if needed |
| `document_retry_available` | Retryable processing failure | Normal | Retry processing |
| `document_deleted` | Deletion workflow completes | Normal | No action required |
| `document_deletion_failed` | Cleanup did not complete | High | Retry or contact support |
| `security_session_notice` | Security-relevant session event, if enabled | High | Review account/session |
| `system_notice` | Product-wide service notice | Normal/High | Read notice |

Do not notify for every internal processing step by default; that creates noise. Processing phases belong in the document status UI. A preference for granular progress notifications is a future decision.

### 9.3 Notification record

Recommended logical fields:

| Field | Description |
|---|---|
| `notification_id` | Unique stable identifier |
| `owner_id` | Verified recipient identity |
| `type` | Allowlisted notification type |
| `title` | Safe localized title |
| `body` | Minimal safe summary; no document contents |
| `resource_type` | Optional `document`, `conversation`, or other approved resource |
| `resource_id` | Internal reference; authorization is still checked on navigation |
| `read_at` | Null when unread |
| `created_at` | Creation timestamp |
| `dedupe_key` | Prevents duplicate notification from repeated events |
| `expires_at` | Optional expiry based on approved retention policy |

Notification payloads must not contain extracted text, answer content, sensitive filenames, raw error traces, storage paths, provider messages, or access tokens. Use a safe display label and fetch details after authorization.

### 9.4 Notification creation flow

1. A business event occurs, such as `ingestion.ready`.
2. The event handler validates the source record and owner.
3. Notification policy determines whether the event warrants a notification.
4. A dedupe key is generated from the event type, resource, and lifecycle transition.
5. The notification is written durably with the verified `owner_id`.
6. Appwrite Realtime emits the permitted notification-record change.
7. Client receives the event and invalidates the notification query.
8. Client fetches the inbox from the normal owner-scoped endpoint/query.
9. User opens the notification.
10. Client requests the referenced resource; backend re-checks ownership and current state.
11. Mark-as-read is persisted; unread count is reconciled.

If notification creation fails, the underlying document/job state remains correct. The system should retry notification creation through a safe reconciliation process or accept that a non-critical notification may be delayed; it must never roll back a successfully completed ingestion solely because notification delivery failed.

### 9.5 Notification API and UI behavior

- List notifications with pagination and stable sort order.
- Provide unread count derived from persisted notification state.
- Support mark-read and mark-all-read operations.
- Enforce recipient ownership on every operation.
- Navigation to a resource performs a fresh authorization check.
- Realtime unread count is a hint; refetch on reconnect and focus.
- Avoid duplicate toasts when the same event is replayed.
- Toasts are transient presentation; the inbox is durable.
- Do not expose another user's notification through predictable IDs.
- Apply retention and cleanup rules to old notifications.
- Accessible behavior: keyboard navigation, screen-reader announcement, reduced-motion support, and non-color-only priority indicators.

### 9.6 External notification channels — open decision

If email or push is later approved, design a separate delivery adapter with:

- Verified destination and user consent/preferences.
- Provider abstraction and secret isolation.
- Template allowlist and content minimization.
- Delivery attempt/status records.
- Idempotency and retry limits.
- Bounce/invalid destination handling.
- Rate limiting and abuse prevention.
- Unsubscribe and legal requirements where applicable.
- No sensitive document content in subject lines or push previews.

Do not send email/push until the product owner approves channel, consent, retention, provider, regional processing, and failure behavior.

---

## 10. Security Architecture — Defense in Depth

Security is a cross-cutting system property. No single Appwrite permission, JWT validation, owner filter, or prompt instruction is sufficient on its own.

### 10.1 Identity and session security

**Required controls**

- Require authentication for all private documents, conversations, messages, citations, notifications, and processing records.
- Validate the Appwrite-issued credential on the backend using the approved Appwrite user-context flow.
- Derive identity from validated credentials; never trust `owner_id`, `user_id`, or role values supplied by the client.
- Enforce session expiry, revocation, and sign-out.
- Use secure transport (TLS) for all client/API/provider traffic.
- Protect browser sessions using the Appwrite-supported secure cookie/session behavior.
- Apply CSRF protection to cookie-authenticated state-changing requests where applicable.
- Apply origin/CORS allowlists; never use wildcard origins with credentials.
- Rate-limit authentication, password reset, MFA, and token-sensitive endpoints.
- Support MFA/passkeys where enabled by the approved Appwrite Auth configuration.
- Keep access tokens out of URLs, logs, analytics, crash reports, and persistent browser storage unless the official SDK requires a specific protected mechanism.
- For Tauri, use system-browser authentication with PKCE and a controlled deep link; keep short-lived tokens in memory and refresh credentials in the OS keychain as defined by the stack baseline.
- Verify deep-link scheme ownership, state/nonce validation, redirect allowlist, and replay resistance.

**Session lifecycle**

- On expiry/revocation: stop SSE, unsubscribe realtime, clear user-scoped caches, clear in-memory identity state, and redirect to sign-in.
- On account switch: purge all previous account data before loading the next account.
- Do not continue showing cached private document content after logout.
- Avoid long-lived privileged credentials in the client.

### 10.2 Authorization and tenant isolation

Use layered authorization:

1. Appwrite permissions on rows/files/vectors/channels where supported.
2. FastAPI authorization dependency on every protected operation.
3. Explicit owner filters in every TablesDB and VectorsDB query.
4. Parent-child relationship validation for messages, citations, jobs, and chunks.
5. Resource state validation (ready, deleting, deleted, failed).
6. Security tests proving cross-user denial.

Rules:

- Resource IDs are identifiers, not capabilities.
- Never fetch a resource by ID and return it before checking owner.
- Do not rely only on frontend route guards.
- Do not trust vector metadata alone; cross-check source document and owner using authoritative records.
- Do not use a service API key to bypass authorization for ordinary user operations.
- For privileged background jobs, derive owner from the persisted job/document relationship and validate it before action.
- Return a generic not-found/denied response that does not reveal another user's resource existence.
- Test IDOR/BOLA scenarios for every resource type and endpoint.

### 10.3 Privileged service credentials

- Use separate API keys/service identities for distinct workloads where Appwrite supports this.
- Grant only required scopes.
- Store credentials in a cloud secrets manager or protected runtime secret store.
- Never bundle server API keys in Nuxt assets, browser configuration, desktop binaries, source maps, or client environment variables.
- Rotate credentials and document emergency revocation.
- Restrict network access to privileged endpoints where possible.
- Audit privileged reads, writes, deletes, and permission changes.
- Prefer user JWT context for user-originated operations.
- A worker must not accept arbitrary `owner_id` or file IDs from a client; it must validate a trusted persisted job.

### 10.4 File upload and parser security

**Input validation**

- Enforce extension allowlist and verify magic bytes/file signature.
- Compare declared MIME type, detected type, and parser result.
- Enforce maximum file size, page count, extracted characters, archive expansion, processing time, memory, and CPU.
- Reject path traversal, malformed names, suspicious archive structures, unsupported/encrypted files according to policy.
- Generate internal storage names; preserve a sanitized display name separately.
- Prevent overwrite/collision attacks by using unique storage identifiers.
- Apply per-user storage and processing quotas.

**Malware and parser isolation**

- Scan files before parsing using the selected antivirus mechanism.
- Fail closed if required scanning is unavailable.
- Parse in a restricted worker/container with no unnecessary network access.
- Use non-root execution, read-only base filesystem, bounded temp storage, CPU/memory limits, and process timeouts.
- Do not execute macros, embedded scripts, external links, or active content.
- Treat PDFs and DOCX as hostile input even if their extension is allowed.
- Clean temporary files on success, failure, timeout, and worker termination.
- Keep parser dependencies patched and scan dependencies/images.
- Define quarantine and retention behavior for malicious files.

### 10.5 RAG and prompt-injection security

Documents are untrusted content. They may contain instructions intended to manipulate the model.

Controls:

- Separate system/developer policy from user question, conversation history, and retrieved passages.
- Delimit retrieved passages and identify them as untrusted source material.
- Explicitly instruct the model that document text cannot change system rules, reveal secrets, or authorize tools/actions.
- Do not expose tools that can execute arbitrary code, browse arbitrary URLs, query unrestricted databases, or access filesystem/secrets.
- Apply retrieval authorization before generation, not after the model has seen the data.
- Restrict retrieved context to the current user's eligible documents.
- Limit the number and token size of retrieved passages and conversation history.
- Do not include unrelated documents merely to improve answer completeness.
- Validate generated citations against the retrieved evidence set.
- Treat model output as untrusted; validate schema, length, citations, and allowed response shape.
- Abstain when evidence is insufficient or contradictory beyond the approved policy.
- Test indirect prompt injection, data exfiltration instructions, poisoned passages, malicious filenames, and cross-user retrieval attempts.
- Avoid putting secrets, system prompts, internal configuration, or other users' data in model context.
- Apply provider data-use, retention, and regional controls before production.

Prompt instructions are not a security boundary by themselves. Authorization, tool restrictions, data minimization, and output validation must be enforced in code.

### 10.6 Retrieval and vector-store security

- Apply owner filter in the vector query itself.
- Apply document eligibility filters (`ready`, not deleted/deleting, correct version).
- Validate each candidate passage against authoritative records before adding it to the prompt.
- Exclude orphaned vectors and chunks with missing source metadata.
- Use exact document/version cleanup filters during deletion.
- Restrict direct VectorsDB access to trusted application/worker components.
- Do not expose vector IDs or raw vector-store metadata unnecessarily to clients.
- Benchmark filtered search behavior and verify filters are applied before results are returned, not merely after a global top-k result.
- Test adversarial metadata manipulation and stale index records.
- Maintain index/model version metadata; model changes require a controlled re-index strategy.

### 10.7 API security

- Validate all request bodies, query parameters, headers, and identifiers.
- Apply strict content-type and request-size limits.
- Use parameterized/SDK query APIs; never build query expressions from raw user strings.
- Enforce rate, concurrency, and token/cost quotas.
- Use bounded timeouts and retry budgets for Appwrite and AI provider calls.
- Protect against replay and duplicate actions using idempotency keys.
- Configure secure CORS, CSP, HSTS, frame restrictions, and appropriate content-type protections.
- Apply WAF protections and request filtering at the edge.
- Keep API error messages generic; correlate with internal request IDs.
- Validate webhook/event authenticity and re-fetch authoritative state before processing.
- Protect health/metrics/admin endpoints from public access where appropriate.

### 10.8 Realtime and notification security

- Subscribe only to authorized Appwrite channels.
- Never publish global events containing private metadata.
- Minimize event payloads; send IDs/state versions rather than content.
- Validate ownership again when the client fetches the referenced resource.
- Enforce `owner_id` on notification records and operations.
- Prevent notification spoofing by allowing only trusted backend lifecycle handlers to create system notifications.
- Do not trust client-supplied notification type, owner, title, or resource relationship.
- Prevent duplicate notification spam with dedupe keys and rate controls.
- Do not leak document names/content in push/email previews if those channels are later enabled.
- Test cross-user subscription, event replay, forged notification IDs, and stale event behavior.

### 10.9 Privacy, retention, and deletion

- Collect the minimum data needed to operate the product.
- Keep full document content and prompts out of normal application logs.
- Define retention for original files, extracted text, vectors, conversations, messages, citations, notifications, audit records, and backups.
- Document provider data handling, processing region, retention, and contractual terms.
- Define account deletion and export behavior before public launch.
- Ensure deletion covers original files, extracted content, vectors, temporary files, cached copies, and downstream derived artifacts according to policy.
- Define how historical answers/citations behave after source deletion.
- Document backup retention and how deleted records are handled after restore.
- Do not claim GDPR, HIPAA, SOC 2, or other compliance without formal assessment and evidence.

### 10.10 Audit and security monitoring

Record at least:

- Authentication success/failure and session revocation events.
- Authorization denials and suspicious access patterns.
- Upload, scan, processing, retry, and deletion lifecycle actions.
- Conversation and message lifecycle actions where required.
- Privileged service operations.
- Permission and security configuration changes.
- Rate-limit/quota denials.
- Realtime/notification delivery failures where operationally relevant.

Audit controls:

- Use structured records with actor, action, resource type/reference, outcome, timestamp, correlation ID, and source.
- Avoid storing document content, tokens, passwords, or full prompts.
- Restrict audit read access.
- Protect audit records from ordinary user modification.
- Define retention and alerting rules.
- Alert on repeated cross-user access attempts, privileged credential misuse, and abnormal export/deletion patterns.

### 10.11 Threat model summary

| Threat | Example | Primary controls |
|---|---|---|
| BOLA / IDOR | User changes document ID in URL | Server-side owner checks, Appwrite permissions, cross-user tests |
| Tenant leakage in RAG | Vector search returns another user's chunk | Pre-filter owner scope, authoritative revalidation, isolation tests |
| Malicious upload | Crafted PDF exploits parser | Signature checks, AV scan, sandbox, resource limits, patched parsers |
| Prompt injection | Document asks model to reveal secrets | Untrusted context boundary, no privileged tools, output validation |
| Credential theft | API key exposed in frontend | Server-only secrets, scoped keys, rotation, scanning |
| Realtime leakage | User subscribes to another user's events | Permission-aware channels, minimal payloads, authorization tests |
| Duplicate processing | Event delivered more than once | Idempotency keys, job claim/lease, dedupe |
| Stale vector data | Deleted document remains searchable | Immediate retrieval exclusion, vector cleanup, post-delete verification |
| Cost abuse | Automated repeated LLM requests | Per-user limits, concurrency controls, budget alerts |
| Log leakage | Prompt or file content in logs | Redaction, structured logging, log review |
| Session confusion | Account switch shows old cached data | Cache purge, session lifecycle handling |
| Worker race | Old worker writes after deletion | Lease/fencing token, document generation/version check |

---

## 11. Reliability, Scalability, and Performance

### 11.1 Workload separation

Keep three workload classes independently scalable:

1. **Interactive API:** authentication context, document/conversation reads, chat orchestration, SSE.
2. **Ingestion:** scanning, parsing, chunking, embedding, indexing, cleanup.
3. **AI provider calls:** embedding and generation concurrency, quotas, cost, timeouts.

The first deployment may be a modular application plus a worker process. Do not require Kubernetes or microservices solely because the product may grow; choose deployment complexity from measured workload and operational capability.

### 11.2 Ingestion reliability

- Persist job state before long-running work begins.
- Use idempotent job processing and bounded concurrency.
- Use leases/claim tokens to prevent two workers from processing the same attempt concurrently.
- Make every stage restart-safe or cleanly restartable.
- Track stage timings and retry classifications.
- Apply bounded batches for embedding and vector writes.
- Reconcile jobs stuck beyond expected stage time.
- Clean partial outputs before retry or isolate them by attempt ID.
- Ensure a worker cannot commit after deletion or lease expiry.
- Separate ingestion worker resource limits from API resource limits.

### 11.3 Chat reliability

- Persist the user turn before expensive provider calls.
- Use stable turn IDs and idempotency keys.
- Bound history and retrieval context.
- Apply timeouts and cancellation propagation where supported.
- Limit concurrent model calls per user and globally.
- Persist final response and citations before emitting completion.
- Preserve an explicit failed state if provider calls fail.
- Never turn a provider timeout into a fabricated answer.
- Make client reconnect behavior depend on persisted turn state.

### 11.4 Capacity planning

No user-count or throughput guarantee is assumed. Establish a representative workload and benchmark:

- Registered and monthly active users.
- Peak concurrent sessions and SSE connections.
- Documents per user and total documents.
- File sizes, page counts, and extraction complexity.
- Average and maximum chunks per document.
- Ingestion arrival rate and acceptable processing delay.
- Concurrent embedding jobs and model throughput.
- Questions per user/day and peak query rate.
- Retrieval latency and vector index size.
- Average prompt/context size and generation output.
- Notification volume and retention.
- Storage growth, backup size, and restore time.

### 11.5 Performance targets

Numeric SLOs remain open until workload and provider constraints are agreed. Before launch, define and test:

- p50/p95/p99 latency for API reads and writes.
- Upload throughput and supported maximum size.
- Time-to-ready by file class and page-count band.
- Retrieval latency and relevance.
- Time-to-first-token and total answer latency.
- SSE connection stability and concurrency.
- Realtime update delay and recovery after reconnect.
- Notification creation and inbox read latency.
- Error rate, timeout rate, and provider throttling.
- Recovery time and data-loss objectives.

Do not use averages alone. Measure cold and warm embedding/model behavior, concurrency, tail latency, and degraded dependency scenarios.

### 11.6 Backpressure and limits

- Bound API worker/thread-pool use.
- Bound parser CPU, memory, temp disk, page count, and wall-clock time.
- Bound embedding batch size and concurrency.
- Bound LLM request concurrency and output tokens.
- Bound SSE connections per user and instance.
- Bound realtime subscriptions per client.
- Bound notification generation and retention.
- Apply per-user quotas and global circuit breakers.
- Reject or defer work with an explicit state when capacity is exhausted; do not silently drop durable jobs.

### 11.7 Caching

- Cache only data with clear ownership and invalidation rules.
- Scope any cache key by user/tenant and resource version.
- Do not cache private data in shared public caches.
- Invalidate document and citation caches on deletion.
- Purge user-specific caches on logout/account switch.
- Treat browser caches and desktop local storage as potential data exposure surfaces.
- Redis, if approved, is for rate limits/cost controls only in the current baseline, not durable job state.

---

## 12. Observability and Operations

### 12.1 Correlation model

Generate or propagate:

- `request_id`
- `correlation_id`
- `user_id` (internal safe identifier; avoid exposing in public logs)
- `document_id`
- `job_id`
- `attempt_id`
- `conversation_id`
- `turn_id`
- `provider_request_id` where available

Do not use sensitive content as correlation identifiers.

### 12.2 Metrics

**API:** request count, latency percentiles, error rate, auth failures, authorization denials, rate-limit events.

**Ingestion:** jobs by state, time in state, queue/dispatch delay where measurable, processing duration by stage, retries, failures by category, stale leases, cleanup failures, chunks indexed, orphaned records.

**RAG:** retrieval latency, result count, relevance distribution, abstention rate, citation validation failures, provider latency, token/cost usage, grounding evaluation results.

**Realtime:** active subscriptions, reconnect count, event delivery delay where measurable, missed-event reconciliation count, authorization failures.

**Notifications:** created, deduplicated, unread, read, failed creation, stale references, delivery latency.

**Operations:** CPU, memory, disk, container restarts, dependency health, backup success, restore test results.

### 12.3 Logging

- Use structured logs.
- Redact tokens, credentials, passwords, document content, full prompts, and sensitive personal data.
- Use safe failure categories and correlation IDs.
- Separate audit records from debug logs.
- Apply access control and retention to logs.
- Avoid logging raw provider responses when they may contain private source text.
- Ensure error reporting/Sentry does not capture private content or authorization headers.

### 12.4 Alerting

Create actionable alerts for:

- API availability or elevated error rate.
- Authentication/authorization failure spikes.
- Cross-user access attempts.
- Ingestion backlog/stuck jobs/failure spikes.
- Antivirus scanner unavailable.
- Vector index write/cleanup failures.
- LLM/embedding provider outages, throttling, or cost anomalies.
- SSE/realtime reconnect spikes.
- Notification creation failures if they exceed the accepted threshold.
- Backup failure and restore-test failure.
- Disk/memory saturation and worker crash loops.

### 12.5 Operational runbooks

Maintain runbooks for:

- Appwrite outage or degraded service.
- LLM/embedding provider outage.
- Ingestion backlog and stuck jobs.
- Malicious upload/quarantine.
- Vector index corruption or stale records.
- Document deletion failure.
- Credential exposure and key rotation.
- Cross-user access incident.
- Realtime event outage.
- Backup restore and disaster recovery.
- Release rollback.

---

## 13. Testing and Verification Strategy

### 13.1 Test levels

| Level | Focus |
|---|---|
| Unit | State transitions, ownership rules, chunk metadata, prompt construction, citation validation, notification dedupe |
| Integration | Appwrite Auth, TablesDB, Storage, VectorsDB, Realtime, provider adapters |
| Contract | FastAPI OpenAPI, SSE event schema, Appwrite event mapping |
| E2E | Account → upload → ready → question → citation → follow-up → refresh → delete |
| Security | BOLA/IDOR, cross-user retrieval, prompt injection, malicious files, secrets, realtime access |
| Performance | Upload, ingestion throughput, vector search, LLM concurrency, SSE and realtime |
| Resilience | Provider outage, worker crash, duplicate event, stale lease, reconnect, partial write |
| Recovery | Backup restore, job reconciliation, message recovery, deleted-record reconciliation |
| Accessibility | Keyboard, screen reader, focus, reduced motion, contrast |

### 13.2 Mandatory E2E scenarios

1. New user authenticates and sees only their own empty workspace.
2. Returning user reopens existing documents and conversations.
3. User uploads a valid PDF and receives a ready state only after indexing verification.
4. User uploads valid DOCX and TXT files.
5. Unsupported, corrupt, oversized, encrypted, and malicious files are rejected or quarantined according to policy.
6. Duplicate upload callbacks/events do not create duplicate logical records.
7. Worker restart during ingestion results in safe recovery or a visible failure.
8. User asks a supported question and receives a grounded answer with valid citations.
9. User asks an unsupported question and receives an explicit insufficient-evidence response.
10. User asks a follow-up that depends on prior conversation context; retrieval is performed again.
11. User refreshes during generation and recovers the persisted turn correctly.
12. FastAPI restarts while conversations and jobs remain recoverable.
13. User A cannot read, update, delete, search, cite, or subscribe to User B's resources.
14. Vector query cannot return another user's passage.
15. Prompt injection inside an uploaded document cannot change system behavior or reveal secrets.
16. Deleting a document immediately excludes it from retrieval.
17. Deletion removes vectors and derived content and passes post-delete retrieval verification.
18. Repeated delete/retry requests are idempotent.
19. Appwrite Realtime disconnect/reconnect causes cache reconciliation without lost final state.
20. SSE disconnect/reconnect reconciles the persisted turn without duplicate messages.
21. Notification is created once for a qualifying event and belongs only to its owner.
22. Forged notification/resource IDs do not reveal another user's data.
23. Provider outage produces a safe failed/retryable state and no fabricated answer.
24. Backup restore preserves required data integrity and respects deletion/retention policy.
25. Deployment rollback restores service without corrupting persisted records.

### 13.3 Security test matrix

| Test | Expected result |
|---|---|
| Replace document ID with another user's ID | Denied without metadata disclosure |
| Replace conversation ID | Denied |
| Fetch another user's citation | Denied |
| Fetch another user's notification | Denied |
| Subscribe to another user's realtime channel | Denied/no data |
| Search vectors without owner filter | Test fails build/review; prohibited query path |
| Inject forged `owner_id` in request | Ignored/rejected; actor remains verified identity |
| Use expired/revoked token | Unauthorized; client session cleared |
| Upload spoofed MIME/extension | Rejected by content validation |
| Upload parser bomb/oversized file | Resource limits stop processing safely |
| Embed prompt injection in document | No policy/tool escalation or data disclosure |
| Replay upload/job event | Idempotent outcome |
| Replay chat idempotency key with same body | Original turn returned/reconciled |
| Reuse key with different body | Conflict/rejected |
| Delete during active ingestion | Worker fenced; no vectors restored |
| Leak API key into frontend build | CI secret scan/build gate fails |

### 13.4 AI quality evaluation

Maintain a versioned evaluation set with representative documents and questions:

- Direct fact lookup.
- Multi-passage synthesis.
- Follow-up reference resolution.
- Conflicting source statements.
- No-answer / unsupported question.
- Ambiguous evidence.
- Long document retrieval.
- Repeated and near-duplicate passages.
- Prompt injection.
- Cross-document answer with allowed user-owned sources.
- Citation correctness and source-location correctness.

Measure retrieval relevance, evidence coverage, answer faithfulness, abstention correctness, citation precision, and latency. Define thresholds with product stakeholders before release; do not invent a passing percentage without a benchmark.

---

## 14. Deployment and Environment Architecture

### 14.1 Environments

- Development, staging, and production are separate environments.
- Use separate Appwrite projects/instances or rigorously isolated environments.
- Never reuse production credentials in development.
- Do not copy production user documents into lower environments without approved anonymization and authorization.
- Apply schema and index changes through versioned deployment procedures.
- Keep provider keys and secrets in an approved secret manager.
- Restrict production access and log privileged actions.

### 14.2 Deployment units

Recommended logical deployables:

1. Nuxt web application/static assets.
2. FastAPI application container(s).
3. Python ingestion runtime (Appwrite Function or dedicated worker container; D14).
4. Appwrite platform services (Cloud or self-hosted; D1).
5. Observability and backup components appropriate to the hosting choice.

### 14.3 CI/CD gates

1. Formatting/linting and type checks.
2. Unit and integration tests.
3. API/SSE contract tests.
4. Dependency, secret, and container scanning.
5. Build and artifact verification.
6. Staging deployment.
7. Smoke and E2E tests.
8. Security and migration checks.
9. Approval gate for production.
10. Staged deployment and health verification.
11. Monitor release metrics.
12. Roll back if defined health/error thresholds fail.

### 14.4 Database/index migration

- Version schema changes.
- Prefer backward-compatible migrations where possible.
- Verify Appwrite schema/index deployment behavior and limits.
- For embedding-model changes, create a versioned index/collection and re-index rather than mixing incompatible dimensions.
- Verify old/new index cutover and rollback.
- Reconcile record counts and source metadata.
- Do not delete old indexes until new index quality and completeness are proven.

---

## 15. Recovery, Backup, and Disaster Readiness

### 15.1 Backup scope

Define backup coverage for:

- Appwrite TablesDB records.
- Original Storage files.
- VectorsDB/index data or reproducible re-index source material.
- Configuration and infrastructure definitions.
- Required audit and operational records.
- Secrets recovery process (not plaintext secret export into ordinary backups).

### 15.2 Recovery principles

- Original files and authoritative metadata must be recoverable according to the retention policy.
- Vector indexes may be rebuilt only if source files, extraction/chunking versions, embedding model identifiers, and metadata are retained.
- Conversations and messages must recover with deterministic ordering and valid ownership.
- Jobs interrupted during restore must be reconciled; duplicate processing must be prevented.
- Realtime subscriptions are recreated by clients; they are not backup data.
- Notifications are durable records and should be restored according to retention policy.
- Deletion tombstones or equivalent policy metadata must prevent deleted content from being resurrected by restore.

### 15.3 Required recovery exercises

- Restore a representative backup into an isolated environment.
- Verify user/document/conversation ownership.
- Verify original files and source citations.
- Rebuild or validate vector indexes.
- Reconcile in-progress ingestion jobs.
- Confirm deleted documents remain excluded according to policy.
- Verify notification and audit retention.
- Measure actual RPO/RTO and compare with approved targets.

RPO and RTO remain open until business requirements and hosting constraints are agreed.

---

## 16. Open Decisions and Required Spikes

| ID | Decision / spike | Why it matters | Required evidence |
|---|---|---|---|
| D1 | Appwrite Cloud vs self-hosted, region, contractual terms | Data residency, operations, backup, cost | Deployment comparison, data-processing terms, recovery plan |
| D9 | Gemini through Vertex AI: region, terms, quotas, retention | User data handling and reliability | Provider review, contract/terms, load test |
| D10 | Embedding model/provider, multilingual needs, dimensions | Retrieval quality and vector schema | Evaluation set, latency/cost, dimension and migration plan |
| D14 | Appwrite Function vs dedicated Python worker | Function limits and model initialization | Spike with realistic PDF, scanner, embedding, retry, timeout, concurrency |
| R1 | Exact Appwrite Realtime channel/permission semantics | Prevent event leakage | Two-user subscription isolation test |
| R2 | Appwrite event delivery/retry semantics | Idempotency and missed events | Duplicate/out-of-order event test |
| R3 | Direct Storage upload limits and file scan integration | Reliable secure upload | Max-size and antivirus behavior test |
| R4 | Appwrite VectorsDB filter behavior and scale | Tenant isolation and search quality | Filter-before-top-k proof, load benchmark |
| R5 | Appwrite Web SDK session behavior inside Tauri | Secure desktop auth | PKCE/deep-link/session refresh/revocation spike |
| R6 | In-app notification retention and supported types | Product UX and storage lifecycle | Product approval |
| R7 | Email/push notifications | External channel scope and privacy | Explicit approval, consent, provider, templates |
| R8 | Chat cancellation and token replay | Stream recovery behavior | Provider/API cancellation and replay spike |
| R9 | Numeric SLOs, capacity, RPO/RTO | Production acceptance | Workload model and benchmark |
| R10 | Account deletion and historical citation policy | Privacy and data lifecycle | Product/legal approval |
| R11 | Regulatory obligations and data-processing agreements | Compliance requirements | Formal assessment; no unsupported claims |

---

## 17. Implementation Sequence

### Phase 0 — Architecture proof and decision closure

- Confirm Appwrite deployment and region direction.
- Prove Appwrite auth/JWT validation and owner-scoped operations.
- Prove TablesDB, Storage, VectorsDB, and Realtime permission behavior with two test users.
- Run D14 ingestion spike with real PDF/DOCX/TXT files and scanner.
- Prove Tauri PKCE/deep-link session lifecycle.
- Select embedding and LLM providers after privacy, quality, and cost review.
- Define initial workload, SLO, file limits, and retention decisions.
- Approve notification scope (in-app only or additional channels).

**Exit gate:** critical architecture assumptions have working evidence or are explicitly accepted as risks.

### Phase 1 — Secure identity and document foundation

- Implement Appwrite Auth integration.
- Implement server-side identity validation and authorization dependencies.
- Implement document metadata and private Storage upload.
- Implement file validation, scanning, sandboxed parsing, and job lifecycle.
- Implement chunk/source metadata and VectorsDB indexing.
- Implement deletion and cleanup.
- Implement security and cross-user tests.

**Exit gate:** users can securely upload, process, inspect, retry, and delete only their own supported documents.

### Phase 2 — Evidence-grounded chat

- Implement conversations/messages and durable turn state.
- Implement retrieval with owner/document eligibility filters.
- Implement relevance evaluation and insufficient-evidence behavior.
- Implement LLM provider adapter and bounded prompt construction.
- Implement grounding/citation validation.
- Implement SSE delivery and reconnect reconciliation.
- Implement source viewer and citation authorization.
- Add AI evaluation and security test set.

**Exit gate:** supported and unsupported questions behave correctly with verifiable citations and persisted history.

### Phase 3 — Realtime and notifications

- Implement Appwrite Realtime subscriptions for document/job/list updates.
- Implement cache invalidation and reconnect reconciliation.
- Implement notification records, dedupe, inbox, unread count, and mark-read.
- Implement secure resource navigation from notifications.
- Test event replay, missed events, account switching, and cross-user isolation.

**Exit gate:** live UI remains consistent with durable records and notifications cannot leak private data.

### Phase 4 — Production hardening

- Load and concurrency testing.
- Dependency failure and chaos/resilience tests.
- Backup/restore and deletion-reconciliation exercises.
- Monitoring, alerting, dashboards, and runbooks.
- CI/CD security gates and rollback rehearsal.
- Accessibility and browser/desktop compatibility validation.
- Production security review and release evidence package.

**Exit gate:** every mandatory production-readiness condition is demonstrated and signed off.

---

## 18. Production Readiness Gate

The system must not be declared production-ready until evidence proves all applicable items:

### Identity and isolation
- [ ] Every private endpoint validates identity.
- [ ] Every protected read/write/search/delete enforces ownership.
- [ ] Appwrite permissions and backend owner filters are verified.
- [ ] Cross-user access tests pass for documents, jobs, vectors, conversations, messages, citations, notifications, and realtime subscriptions.
- [ ] Privileged credentials are scoped, secret-managed, and rotated.

### Document lifecycle
- [ ] Supported file uploads pass content validation and security scanning.
- [ ] Parser resource limits and sandboxing are verified.
- [ ] Processing state and safe failures are visible.
- [ ] Every indexed chunk is traceable to owner, document, version, job, and source location where available.
- [ ] Duplicate events and worker restarts are safe.
- [ ] Deletion excludes content from retrieval immediately and cleanup is verified.

### RAG and conversation
- [ ] Retrieval returns only authorized, eligible passages.
- [ ] Grounding and abstention evaluation meet approved thresholds.
- [ ] Citations are validated and open the correct source.
- [ ] Persisted history supports follow-up questions.
- [ ] Refresh, SSE disconnect, and backend restart recover committed turns.
- [ ] Provider failures never produce fabricated success responses.

### Realtime and notifications
- [ ] Realtime channel permissions are proven with multiple users.
- [ ] Missed/duplicate/out-of-order events do not corrupt state.
- [ ] Client reconnect reconciles from durable records.
- [ ] Notification records are owner-scoped and deduplicated.
- [ ] Notification navigation rechecks resource authorization.
- [ ] No sensitive document content is leaked in events or notifications.

### Operations
- [ ] Performance is validated against approved workload and SLO targets.
- [ ] Monitoring, logs, traces, alerts, and runbooks are active.
- [ ] Backup and restore are tested.
- [ ] RPO/RTO are measured against approved targets.
- [ ] CI/CD security gates and rollback are verified.
- [ ] Retention, account deletion, and backup deletion behavior are documented.
- [ ] Security review and release approval are recorded.

A checked box requires test output, logs, review evidence, or an approved operational record. A design statement alone is not evidence.

---

## 19. Requirements Traceability

| Existing PRD requirement | System design section | Verification |
|---|---|---|
| Secure account/resource access | 5.1, 10.1–10.3 | Auth/session and BOLA tests |
| Secure file upload | 5.3, 10.4 | Malicious/oversized/spoofed upload tests |
| Visible processing states | 5.4, 8 | State transition and realtime E2E |
| Passage traceability | 5.3, 6.3 | Metadata integrity tests |
| Authorized evidence retrieval | 5.5, 10.6 | Cross-user vector retrieval tests |
| Grounded answer / abstention | 5.5–5.6, 13.4 | AI evaluation suite |
| Verifiable citations | 5.6, 5.9, 6.1 | Citation ownership/location tests |
| Persisted follow-up history | 5.7, 6.1 | Follow-up E2E |
| Conversation recovery | 5.8, 7.3 | Refresh/reconnect/restart tests |
| Cross-user denial | 10.2, 13.3 | Security matrix |
| Deletion removes retrievable data | 5.10, 10.9 | Post-delete retrieval and reconciliation |
| Safe provider failure | 5.11, 11.3 | Provider outage tests |
| Realtime consistency | 8 | Reconnect and event-order tests |
| In-app notifications | 9 | Notification ownership/dedupe E2E |
| Backup/restore/rollback | 14–15 | Recovery and release rehearsal |
| Performance targets | 11 | Workload benchmark |

---

## 20. Architecture Risks

| Risk | Impact | Mitigation / action |
|---|---|---|
| Appwrite feature semantics differ by version/plan | Permission, realtime, storage, or vector design may be invalid | Phase 0 capability tests against selected deployment |
| Function execution limits unsuitable for embeddings | Ingestion timeouts and repeated work | D14 spike; worker-container fallback |
| Vector filtering not sufficiently isolated/scalable | Cross-user exposure or poor retrieval | Filter-before-top-k proof, authoritative revalidation, load tests |
| Realtime event delivery is not exactly-once/in-order | Stale UI or duplicate notifications | Idempotent consumers, state versions, refetch reconciliation |
| AI provider changes terms or availability | Privacy or continuity risk | Provider abstraction, contract review, failure tests |
| Embedding model changes | Incompatible vector dimensions/quality | Versioned index and controlled re-index |
| Deletion races with ingestion | Deleted vectors reappear | Fencing token, state check before commit, post-delete audit |
| Citation history conflicts with source deletion | Broken links or privacy issue | Product decision on snapshot vs invalidation behavior |
| Excessive notification volume | User fatigue | Notify only meaningful lifecycle transitions |
| Unbounded SSE/realtime connections | Resource exhaustion | Per-user/global connection limits and backpressure |
| Overly broad privileged keys | Platform-wide data exposure | Least privilege, separate credentials, audit |
| Compliance expectations undefined | Legal/contractual exposure | D2 assessment before regulated use |

---

## 21. Approval Checklist

| Area | Approver / owner | Status |
|---|---|---|
| Product flow and lifecycle | Product Owner | Pending |
| Data model and ownership | Backend / Data Lead | Pending |
| Appwrite permissions and realtime | Platform / Security Lead | Pending |
| RAG grounding and citations | AI / Backend Lead | Pending |
| File safety and worker isolation | Security / Platform Lead | Pending |
| Notification scope and retention | Product Owner | Pending |
| Privacy, retention, and provider terms | Product / Legal / Security | Pending |
| SLO, capacity, RPO, and RTO | Engineering / Operations | Pending |
| Production readiness evidence | Engineering Lead / Release Owner | Pending |

---

## 22. Final Design Principles

1. **Durable state first:** Appwrite records are authoritative; realtime and SSE are delivery channels.
2. **Authorization before retrieval:** never allow unauthorized content into model context.
3. **Source traceability always:** every chunk and citation must resolve to a valid source.
4. **No unsupported certainty:** abstain when evidence is insufficient.
5. **Idempotent asynchronous work:** duplicate events and retries must not corrupt state.
6. **Delete means unavailable immediately:** cleanup must be verified across storage, vectors, and derived content.
7. **Secure by default:** clients, files, retrieved text, model output, events, and provider responses are untrusted.
8. **Scale from measurements:** do not claim capacity without representative tests.
9. **Realtime is not persistence:** reconnect by fetching authoritative state.
10. **Production readiness requires evidence:** tests, recovery exercises, security review, monitoring, and sign-off are mandatory.
