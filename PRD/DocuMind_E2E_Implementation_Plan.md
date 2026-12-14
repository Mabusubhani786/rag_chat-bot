# DocuMind E2E implementation plan

**Reviewed 14 December 2026**\
**Baseline** [Product requirements](RAG_Document_Chatbot_E2E_PRD.md), [system design](RAG_Document_Chatbot_E2E_Architecture_System_Design_v1.0.md), and the current repository.

**Complete** means the current implementation delivers the stated capability in its supported path. **Partial** means a working path exists with a listed gap. **Pending** means implementation or approval is outstanding. Production acceptance remains a separate gate.

Of the 64 functional requirements, **39 are complete, 20 are partial, and 5 are pending**. The browser document workflow is the first delivery priority.

## Module status and plan

| Module | Status | First delivery milestone |
|---|---|---|
| [Frontend](#frontend) | Partial | Complete the browser document lifecycle |
| [Backend](#backend) | Partial | Verify ingestion, chat recovery, and source access against the production contract |
| [Database and storage](#database-and-storage) | Partial | Connect private originals to Cloud Storage and verify recovery |
| [Redis](#redis) | Pending | Add distributed rate and cost controls |
| [WebSockets](#websockets) | Pending | Deliver private document status and notification updates |
| [Security](#security) | Partial | Verify identity, tenant isolation, and operational protections in staging |

### Frontend

- **Complete** — Nuxt login screens, workspace route protection, authenticated chat, persisted history, and in-thread citation excerpts. [Login](../frontend/app/pages/login.vue) · [Conversation client](../frontend/app/composables/useConversationApi.ts) · [History](../frontend/app/pages/history.vue)
- **Partial** — Chat consumes the terminal SSE result. Add incremental progress, retry and recovery for interrupted turns, a source viewer, and an eligible-document selector.
- **Pending** — Connect the Documents page to upload, listing, job status polling, retry, download, and delete. Show upload acceptance separately from processing readiness. Add the notifications inbox and realtime client after the backend event contract is ready. [Documents page](../frontend/app/pages/documents.vue)
- **Acceptance** — A signed-in browser user can upload, track, retry, cite, and delete a document. History survives a refresh, and account switching clears the previous user’s private state.

### Backend

- **Complete** — Versioned FastAPI endpoints for profile, document lifecycle, conversations, messages, citations, and health. The Python worker leases jobs, validates and parses supported documents, indexes passages, and cleans up deleted originals and chunks. [API routes](../backend/app/api/v1.py) · [Ingestion](../backend/app/modules/ingestion.py)
- **Partial** — The Firestore path uses the lexical model, checks source quotes, and abstains on insufficient evidence. Approve the production provider, wire it into the Firestore runtime, and verify index completeness before `ready`. The existing Vertex adapter runs in the legacy Appwrite branch. [Chat workflow](../backend/app/modules/chat.py) · [Runtime](../backend/app/core/runtime.py)
- **Pending** — Add durable notification creation, listing, mark-read, and deduplication. Define conversation deletion and retention. Exercise scanner failures, expired leases, interrupted jobs, and provider outages.
- **Acceptance** — Processing and chat failures produce actionable statuses, retries preserve idempotency, and a published answer can be reconciled from the API after a disconnect.

### Database and storage

- **Complete** — Firestore stores profiles, Clerk session metadata, documents, jobs, conversations, messages, and chunks. Owner filters and document/job transactions are implemented. The development project has the default index deployment. [Collection schema](Firestore_Collection_Schema.md) · [Firestore adapter](../backend/app/providers/firestore_platform.py) · [Indexes](../backend/firestore.indexes.json)
- **Partial** — Original files use SQLite shared by the local API and worker. Connect a private Cloud Storage adapter once the project has billing and a provisioned bucket, then verify ownership and metadata-to-object reconciliation.
- **Pending** — Add the notifications collection after its lifecycle is approved. Define expired-session cleanup, conversation/account deletion, backup retention, migration, and restore procedures. Test a restore of records, vectors, and originals.
- **Acceptance** — Restored document, turn, and citation records resolve to the correct owner and source. Index and rules changes can be applied and verified in staging.

### Redis

- **Pending** — Add Redis-backed rate and cost controls after choosing the deployment and quotas. Start with atomic counters with expiration for expensive FastAPI routes, keyed by verified user ID and operation. Document per-route behavior if Redis is unavailable. [Redis counter patterns](https://redis.io/docs/latest/commands/incr/) · [Technology stack Redis scope](RAG_Document_Chatbot_Production_Tech_Stack_v1.4.md#116-redis-scope)
- **Boundary** — Firestore owns durable jobs and workspace data. Keep Redis limited to transient rate and cost controls under the current design.
- **Acceptance** — Multiple API instances share the same limits, expired counters reset, and Redis outages follow the documented behavior without affecting persisted data.

### WebSockets

- **Current** — FastAPI uses SSE for chat. The worker polls Firestore. Browser document polling is the first step toward live job status.
- **Pending** — Add an authenticated WebSocket channel for owner-scoped document status and in-app notification updates. Define the handshake, allowed event types, session expiry, reconnect behavior, and multi-instance delivery before rollout. Keep SSE for chat and use the existing APIs to reload current state after reconnect.
- **Boundary** — Send resource IDs, state, and version information. FastAPI remains responsible for authorizing reads of documents, citations, and notifications. [WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)
- **Acceptance** — Two users receive only their own updates. Duplicate or missed events reconcile against persisted state, and expired sessions lose access.

### Security

- **Complete** — Clerk token verification in FastAPI, protected Nuxt routes, and ownership checks on document, conversation, vector, and citation paths. Server credentials are configured privately. [Clerk verifier](../backend/app/providers/clerk.py) · [Nuxt guard](../frontend/app/middleware/workspace.global.ts) · [Firestore rules](../backend/firestore.rules)
- **Partial** — Invalid and expired tokens are rejected, and file parsing has limits and subprocess isolation. Verify revocation, sign-out and account-switch cleanup, deployed Firestore rules, service IAM, production malware scanning, and parser isolation. [Firestore server authorization](https://firebase.google.com/docs/firestore/security/rules-conditions)
- **Pending** — Add Redis-backed abuse controls and enforce WebSocket origin, session, message size, and subscription checks before enabling realtime access. Complete audit logging, secrets rotation, retention, incident procedures, and the production security review.
- **Acceptance** — Staging tests cover cross-user reads, writes, search, citations, and live updates, plus session expiry, upload abuse, and sensitive-data logging checks.

## Functional requirements coverage

Numbers below refer to the full IDs within the indicated PRD family. A complete item can still require production acceptance.

| PRD family | Complete | Partial | Pending |
|---|---|---|---|
| FR-AUTH | 001, 002 | 003, 004, 006 | 005 |
| FR-DOC | 002, 006, 008, 009, 010 | 001, 003, 004, 005, 007 | |
| FR-ING | 001, 003, 004, 005, 006, 008, 009, 010 | 002, 007 | |
| FR-RET | 001, 002, 003, 004, 007 | 005, 006 | |
| FR-QA | 001, 003, 004, 006, 008 | 002, 007, 009 | 005 |
| FR-CIT | 001, 002, 003, 004, 005, 006, 007 | | |
| FR-CONV | 001, 002, 003, 004, 005, 006, 008 | 007 | 009 |
| FR-UX | | 001, 004, 005, 006 | 002, 003 |

Two implementation details affect that coverage. An unscoped question searches the 40 newest eligible documents, and explicit document IDs are accepted by the API. The chat UI has no document picker. Registration is idempotent for the same file ID, while a fresh upload gets a new ID. Product decisions OD-003 and OD-005 still govern the final duplicate and retrieval defaults.

## Delivery order

| Order | Work package | PRD and architecture alignment | Exit evidence |
|---|---|---|---|
| 1 | **Finish the browser document workflow.** Reuse the existing FastAPI endpoints for upload, library, details, polling, retry, content, and delete. Wire eligible documents to chat scope. | PRD Phase 1 and Phase 3. Architecture Phase 1 and Phase 3 status polling. | Two Clerk users exercise upload through Ready, an actionable failure and retry, and deletion with immediate loss of citation access. Refresh restores the real document state. |
| 2 | **Finish the chat and history workflow.** Add source inspection, incremental SSE status, interrupted-turn reconciliation, and browser tests for follow-ups and reopen. | PRD Phase 2 and Phase 3. Architecture Phase 2. | Supported, unsupported, and multi-source questions show correct evidence. Interrupt and reopen a committed turn without duplication. |
| 3 | **Close identity, data, and AI decisions.** Approve scope and limits, conversation/account retention, workload targets, supported devices, and the production model and storage configuration. Wire Cloud Storage and the selected provider once approved. | PRD Phase 0, Phase 3. Architecture D1, D9, D10, D14, R3, R4, R9–R11. | Firebase/Clerk staging readiness record, private-original upload and restore, scanner proof, and a measured grounding and citation evaluation. |
| 4a | **Add Redis limits.** Agree on quotas and outage behavior, then wire the FastAPI controls. | Technology stack Section 11.6. Can proceed independently of WebSockets once quotas are approved. | Limits hold across API instances and recover after counters expire or Redis reconnects. |
| 4b | **Add in-app notifications and WebSocket status delivery.** Define notification types and retention, build the durable notification API, then wire browser updates. | Architecture Phase 3 and R6. WebSockets extend the document polling baseline from step 1. | Duplicate and missed events converge on the correct state. Notification ownership and session expiry checks pass. |
| 5 | **Run the release gate.** Complete browser and accessibility coverage, capacity and failure testing, observability, recovery, CI/CD and rollback, and security review. Schedule PWA/Tauri after the supported-web scope is approved. | PRD Phase 4. Architecture Phase 4 and Section 18. | An evidence package records approved SLOs, RPO/RTO, load, backup/restore, rollback, and release sign-off. |

### Decisions still needed

- Confirm file limits, quotas, duplicate and replacement behavior, and default retrieval scope. The code defaults to 5 MiB, 150 pages, and 400 chunks. These are implementation defaults. [Backend settings](../backend/app/core/config.py)
- Approve conversation and account deletion, backup retention, and expired-session metadata cleanup. Firestore TTL is excluded from the default deployment after the development project rejected it with billing disabled. [Index configuration](../backend/firestore.indexes.json)
- Confirm production regions, scanner enforcement, model configuration, and cost limits. Keep OCR, multilingual support, sharing, external notifications, and export aligned with the PRD’s open scope decisions.

## Verification ledger

| Evidence | Result and scope |
|---|---|
| Backend pytest suite | **10 passed** on 14 December 2026. Covers upload, PDF/DOCX/TXT processing, retrieval, abstention, citation validation, persisted history, deletion, owner isolation, revision claims, Clerk JWT handling, profile idempotence, and mocked legacy Appwrite behavior. [API E2E tests](../backend/tests/test_e2e.py) · [Clerk tests](../backend/tests/test_clerk.py) · [Profile test](../backend/tests/test_firebase_profiles.py) |
| Live Firestore development checks | Earlier implementation checks exercised the API-to-worker upload/chat workflow, including retrieval, citation creation, and two-user isolation. A separate check reopened history after backend recreation and Clerk session renewal. These smoke runs are separate from the checked-in suite. |
| Frontend verification | The **Nuxt production build passed** on 14 December 2026. Earlier implementation checks covered individual login UI states. The mandatory full signed-in browser lifecycle, authenticated upload UI, recovery under interruption, and production accessibility acceptance still need coverage. |
| Production verification | The repository has no recorded production load results, deployed monitoring evidence, tested backups, rollback rehearsal, or release approval. Keep the architecture readiness gate open. |
