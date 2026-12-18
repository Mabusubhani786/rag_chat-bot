# Qivo RAG chatbot architecture

The [PRD](PRD.md) and [approved checklist](REQUIREMENTS_REVIEW.md) define the private document-to-answer product. The [technology stack](TECH_STACK.md) selects providers, and the [physical schema](IMPLEMENTATION/SCHEMA.md) defines TablesDB ownership. All verified active accounts use identical capabilities and limits. Ownership and account/session state govern access.

## System design

```mermaid
flowchart LR
    U[Verified account owner] --> WEB[Vue workspace]
    WEB --> API[FastAPI owner-scoped API]
    WEB --> AUTH[Appwrite Auth and session-bound JWT]
    API --> AUTH
    API --> REC[(Private TablesDB rows)]
    API --> CTRL[(Independent privacy controls)]
    API --> OBJ[(Private Cloudinary artifacts)]
    REC --> W[Render workers]
    W --> OBJ
    W --> REC
    W --> VEC[(Private VectorsDB index)]
    W --> CTRL
    W --> EMB[Private llama.cpp BGE encoder]
    W --> AI[Private llama.cpp Qwen3 candidate]
    API --> MAIL[Python SMTP activation email]
    REC --> RT[Appwrite Realtime recipient revision]
    RT -. Refetch hint .-> WEB
```

FastAPI owns validation, current authorization, admission, transactions and response contracts. Appwrite Auth is the identity authority. TablesDB holds durable Qivo records across 14 application tables and a control table in an independent Appwrite project. Private Cloudinary assets hold exact originals and safe derived files. Render workers process documents and answer questions. The answer model receives bounded, authorized evidence and has no tool access to accounts, storage or networking.

The repository includes the authentication routes, schema migration runner, provider checks, private model adapters and generated OpenAPI contract. Remaining product routes, workers and live provider validation are tracked in the [module plan](IMPLEMENTATION/PLAN.md).

## Account access and private data

- Validate the Appwrite bearer JWT against its current session and check Qivo account state and consent before private access. Enforce the 24-hour absolute and 30-minute idle limits. Ownership comes from the verified session and stored parent links.
- Qualify every private query by owner. Check conversation/document ancestry and exact version eligibility before reading child records. Cached data, opaque IDs and browser state confer no access.
- Keep Appwrite table grants empty for product records. The browser reads only its own Realtime signal row when that mechanism is enabled. FastAPI authorizes all data delivery and product mutations using protected credentials.
- Deployment, recovery and incident tooling uses infrastructure identities outside the Qivo workspace and product API. It processes minimized operational metadata and does not expose private content as a browsing surface.
- Use explicit revision checks and immutable operation keys. Separate current domain state, durable jobs, exact artifacts and independently recoverable privacy decisions.

## Workflows

| Flow | Data path and completion condition |
| --- | --- |
| WF-01/02 Account and recovery | Register pending → send an expiring temporary password over Python SMTP → prove email ownership → set a permanent password and activate → sign in with Appwrite session/JWT. Refresh issues a new JWT from the existing session. Session revocation invalidates prior access. Password recovery is planned. |
| WF-03 Admission | Resolve uniform quota policy → reserve against the owner and accepted UTC period → commit operation and receipt atomically → settle or release exactly once. |
| WF-04–06 Upload and processing | Stage bounded bytes → validate format and privately store exact artifact → commit version and job → scan, parse, chunk with anchors, embed and index → verify and publish one eligible generation. Cancel/delete or a newer worker fence blocks stale publication. |
| WF-07–09 Question and evidence | Create or reopen owned chat → pin one eligible document's version, indexing generation and embedding revision → reserve question and enqueue → embed query → run filtered vector search → resolve and check canonical chunks → validate model output → publish result and exact citations. |
| WF-12 Messages and history | Reopen ordered user messages with durable answer attempts and their available replies. Recheck source access for previous answers. Take context only from history still available to this account. |
| WF-10/11 Deletion | Commit current restriction → reconcile domain state and enqueue purge → acknowledge safe receipt → verify active removal and copy expiry. On source deletion restrict dependent answer payloads before later delivery. |
| WF-16 Inbox and status | Commit workflow state and a durable notification intent. Deduplicate inbox entries, persist explicit read acknowledgments and refresh with an owner-only Realtime hint. Polling recovers missed events. Signup and recovery mail use generic templates and scoped secrets. |
| WF-17/18 Interruption and restore | Keep accepted work durable, reclaim expired leases and reconcile by operation ID. Restore into isolation, apply the latest independent control checkpoint and prove no deleted rows become accessible. |

## API surface

Product routes use `/api/v1`. Public auth actions return generic identity results. Every private route applies the same current-session and owner checks. Paginate list endpoints with an opaque owner-bound cursor. Accept a stable operation key for retried uploads and questions, and reject stale conditional mutations safely. Use typed request, response and error models and stable operation IDs.

FastAPI serves Swagger UI at `/docs` and the live schema at `/openapi.json`. From `backend`, run `uv run --locked python -m app.export_openapi` to regenerate the tracked [OpenAPI 3.1 file](../backend/openapi.json). Add `--check` to check for drift. The export covers liveness and the [implemented authentication routes](../backend/README.md#4-account-authentication).

| Area | Endpoints relative to `/api/v1` |
| --- | --- |
| Account | `POST /accounts`, `POST /accounts/verify`, `POST /accounts/verification-requests`, `POST /accounts/activate`, `POST /sessions`, `GET /sessions/current`, `POST /sessions/refresh`, `DELETE /sessions/current`, `POST /recovery-requests`, `POST /credential-resets` |
| Own account controls | `GET/PATCH/DELETE /me`, `POST /me/email-change-requests`, `POST /me/email-change-confirmations`, `POST /me/credential-changes`, `POST /me/consents`, `GET /me/usage`, `GET /me/sessions`, `DELETE /me/sessions/{id}`, `POST /me/session-revocations` |
| Upload | `POST /upload-intents`, `PUT /upload-intents/{id}/content`, `POST /upload-intents/{id}/complete`, `DELETE /upload-intents/{id}` |
| Document and evidence | `GET /documents`, `GET/DELETE /documents/{doc}`, `GET /documents/{doc}/versions`, `GET/DELETE /versions/{v}`, `GET /versions/{v}/original`, `GET /versions/{v}/preview`, `POST /versions/{v}/acknowledge`, `POST /versions/{v}/retry`, `POST /versions/{v}/cancel` |
| Chat and answers | `GET/POST /conversations`, `GET/DELETE /conversations/{c}`, `GET/POST /conversations/{c}/turns`, `POST /scope-previews`, `GET /question-attempts/{a}`, `POST /question-attempts/{a}/stop`, `POST /turns/{t}/attempts`, `GET /answers/{ans}`, `GET /answers/{ans}/citations/{cit}` |
| Notifications | `GET /notifications`, `PATCH /notifications/{id}` |
| Lifecycle/status | `GET /deletion-requests/{id}`, `POST /privacy-requests`, `POST /privacy-requests/status`, `GET /health/live` |

## Chunking and vector retrieval

1. Normalize extracted text and preserve source mappings. Start with structure-aware chunks of roughly 400 embedding tokens with up to 64 tokens of overlap within a logical section. Check the real tokenizer length, including special tokens. Split oversize paragraphs and table groups while preserving headings and exact locators. Use measured quality to adjust these defaults.
2. Write canonical chunks to TablesDB and compute embeddings locally with the pinned model. Stage one vector per chunk under a new indexing generation. Use deterministic keys for idempotent retries. Validate dimension, completeness and canonical references, then atomically publish the ready generation in TablesDB only if the job fence and current control state permit it. Reconcile orphaned staged vectors after interruptions. VectorsDB readiness is independent of the TablesDB commit.
3. Embed the question with the pinned BGE model revision and its search instruction. Use Appwrite VectorsDB cosine search with the owner and exact version-generation scope key as joint filters. Verify in staging that the provider applies both filters with ranking. Request bounded results and resolve the returned IDs to authorized canonical chunks in TablesDB. The index stores only vectors and opaque references.
4. Deduplicate overlap, assemble a bounded evidence context and validate material claims against the selected chunks. History can resolve a follow-up reference within the active scope. Similarity and prior AI text do not establish evidence. Authorized exact-term retrieval may supplement vector results for names, codes and numbers when evaluation justifies it.
5. If scoped retrieval is unavailable or unverified, return a retryable service status. A healthy search with weak or missing evidence can abstain. Report the difference in tests and metrics.

## Chat messages and inbox contracts

| Operation | Read or write contract |
| --- | --- |
| Send message | `POST /conversations/{c}/turns` accepts `question`, source selection and an idempotency key. Assign a sequence and commit the user turn, first attempt, source snapshot, quota reservation and work intent together. Return the stable turn and attempt IDs with pending status. |
| Read history | `GET /conversations/{c}/turns` reads an owner-bound page of turns in sequence order, each with attempts ordered by attempt number. A turn carries the user message. Each attempt carries typed status, outcome, and a reply only when it is currently deliverable. Restricted replies return a safe tombstone. |
| Regenerate or interrupt | A new retry creates a new attempt under the existing turn. Stop targets one attempt and fences late workers. Refresh or transport retries reuse the prior accepted turn, and technical failure remains distinct from an AI abstention. |
| Read inbox | `GET /notifications` returns an owner-bound, newest-first page, a read flag and timestamp per item, and the total unread count across all visible unexpired items. Compute the flag from `read_at`. Apply the same visibility conditions to the page and unread count. |
| Mark one item read | `PATCH /notifications/{id}` accepts `{"read": true}`. Verify owner and lifetime, set `read_at` once with a guarded write, and return the saved state. Missing, expired and foreign IDs return the same safe result. |

Create one notification per owner and logical event using the unique event key. Publish only a revision hint after inbox changes commit. Vue Query refetches authoritative data on reconnect, and Pinia holds presentation state. Opening the inbox never performs a write. On logout, detach subscriptions and clear cached messages and notifications before another account signs in. Links from notifications authorize their target independently.

### Authorization for chat, history and notifications

| Request | Required authorization |
| --- | --- |
| List chats or inbox | Verify the current Appwrite session and active, verified Qivo account. Derive the owner from that identity before querying or counting. Bind pagination cursors to that owner and query. |
| Send, retry, stop or read an attempt | Check the referenced chat, turn and attempt all belong to the same authenticated owner. Check current chat state and privacy controls before any mutation. Resolve authorized document scope on the backend. |
| Read a stored reply or open a citation | Recheck current source dependencies, exact version and resource permissions before returning text, locators or bytes. A stored answer is not a grant of access. |
| Read or mark a notification | Match the owner and verify the notification is currently visible before returning it or updating `read_at`. Opening a chat or document from the inbox goes through that resource's own authorization check. |
| Receive Realtime hints | Require a current Appwrite session and an exact recipient row grant. The hint carries only a revision. Persistent inbox data, unread counts and history come from authorized API reads. |

Missing or invalid authentication returns `401`. An authenticated account blocked by lifecycle or consent receives a safe account-level denial. Missing and foreign private IDs receive the same `404` response. Fail closed when current privacy decisions cannot be confirmed. Service workers carry a narrowly scoped owner/resource/attempt purpose and recheck privacy before publishing.

## RAG publication and recovery

- Parse in isolated workers with restricted input size, archive expansion, CPU and time. Treat file bytes and text as untrusted. Keep exact citations with partial or conflicting evidence.
- The private llama.cpp adapter returns structured claims with evidence IDs from the supplied context. Before publishing, verify each claim's support and resolve its citations to canonical locators. Commit the answer, source dependencies, quota settlement and terminal state through a guarded publication flow. Batch staging when provider transaction limits require it. Recheck control state before publication and delivery.
- Revoke durable access before purging vector records, canonical chunks and artifacts. Keep protected access closed on uncertain control state. Restore TablesDB and reconcile the latest independent control watermark before rebuilding VectorsDB from eligible chunks. If a model changes, use a separate compatible collection and re-embed before switching the ready generation.
