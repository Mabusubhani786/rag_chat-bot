# DocuMind E2E implementation plan

**Reviewed 14 December 2026**\
**Baseline** [Product requirements](../RAG_Document_Chatbot_E2E_PRD.md), [system design](../RAG_Document_Chatbot_E2E_Architecture_System_Design_v1.0.md), and the current repository.

**Complete** means the current implementation delivers the stated capability in its supported path. **Partial** means a working path exists with a listed gap. **Pending** means implementation or approval is outstanding. Production acceptance remains a separate gate.

Of the 64 functional requirements, **41 are complete, 19 are partial, and 4 are pending**. The browser document workflow is the first delivery priority.

## Module status and plan

| Module | Status | First delivery milestone |
|---|---|---|
| [Frontend](frontend.md) | Partial | Complete the browser document lifecycle |
| [Backend](backend.md) | Partial | Validate cloud provider credentials, scanner, and storage in staging |
| [Database and storage](database.md) | Partial | Connect private originals to Cloud Storage and verify recovery |
| [Redis](redis.md) | Partial | Validate deployment and production quotas |
| [WebSockets](websockets.md) | Partial | Connect the browser and validate reconnect at staging load |
| [Security](security.md) | Partial | Verify identity, tenant isolation, and operational protections in staging |

## Functional requirements coverage

Numbers below refer to the full IDs within the indicated PRD family. A complete item can still require production acceptance.

| PRD family | Complete | Partial | Pending |
|---|---|---|---|
| FR-AUTH | 001, 002 | 003, 004, 006 | 005 |
| FR-DOC | 002, 006, 008, 009, 010 | 001, 003, 004, 005, 007 | |
| FR-ING | 001, 003, 004, 005, 006, 007, 008, 009, 010 | 002 | |
| FR-RET | 001, 002, 003, 004, 007 | 005, 006 | |
| FR-QA | 001, 003, 004, 006, 008 | 002, 007, 009 | 005 |
| FR-CIT | 001, 002, 003, 004, 005, 006, 007 | | |
| FR-CONV | 001, 002, 003, 004, 005, 006, 008, 009 | 007 | |
| FR-UX | | 001, 004, 005, 006 | 002, 003 |

Two implementation details affect that coverage. An unscoped question searches the 40 newest eligible documents, and explicit document IDs are accepted by the API. The chat UI has no document picker. Registration is idempotent for the same file ID, while a fresh upload gets a new ID. Product decisions OD-003 and OD-005 still govern the final duplicate and retrieval defaults.

## Delivery order

| Order | Work package | PRD and architecture alignment | Exit evidence |
|---|---|---|---|
| 1 | **Finish the browser document workflow.** Reuse the existing FastAPI endpoints for upload, library, details, polling, retry, content, and delete. Wire eligible documents to chat scope. | PRD Phase 1 and Phase 3. Architecture Phase 1 and Phase 3 status polling. | Two Clerk users exercise upload through Ready, an actionable failure and retry, and deletion with immediate loss of citation access. Refresh restores the real document state. |
| 2 | **Finish the chat and history workflow.** Add source inspection, incremental SSE status, interrupted-turn reconciliation, and browser tests for follow-ups and reopen. | PRD Phase 2 and Phase 3. Architecture Phase 2. | Supported, unsupported, and multi-source questions show correct evidence. Interrupt and reopen a committed turn without duplication. |
| 3 | **Close identity, data, and AI decisions.** Approve scope and limits, conversation/account retention, workload targets, supported devices, and the production model and storage configuration. Wire Cloud Storage and the selected provider once approved. | PRD Phase 0, Phase 3. Architecture D1, D9, D10, D14, R3, R4, R9–R11. | Firebase/Clerk staging readiness record, private-original upload and restore, scanner proof, and a measured grounding and citation evaluation. |
| 4a | **Validate Redis limits in staging.** Confirm production quotas and exercise the existing FastAPI controls during an outage. | Technology stack Section 11.6. Can proceed independently of WebSockets once quotas are approved. | Limits hold across API instances and recover after counters expire or Redis reconnects. |
| 4b | **Connect the in-app inbox and WebSocket status updates.** Use the existing notification API and verify browser reconciliation. | Architecture Phase 3 and R6. WebSockets extend the document polling baseline from step 1. | Duplicate and missed events converge on the correct state. Notification ownership and session expiry checks pass. |
| 5 | **Run the release gate.** Complete browser and accessibility coverage, capacity and failure testing, observability, recovery, CI/CD and rollback, and security review. Schedule PWA/Tauri after the supported-web scope is approved. | PRD Phase 4. Architecture Phase 4 and Section 18. | An evidence package records approved SLOs, RPO/RTO, load, backup/restore, rollback, and release sign-off. |

### Decisions still needed

- Confirm file limits, quotas, duplicate and replacement behavior, and default retrieval scope. The code defaults to 5 MiB, 150 pages, and 400 chunks. These are implementation defaults. [Backend settings](../../backend/app/core/config.py)
- Approve conversation and account deletion, backup retention, and expired-session metadata cleanup. Firestore TTL is excluded from the default deployment after the development project rejected it with billing disabled. [Index configuration](../../backend/firestore.indexes.json)
- Confirm production regions, scanner enforcement, model configuration, and cost limits. Keep OCR, multilingual support, sharing, external notifications, and export aligned with the PRD’s open scope decisions.

## Verification ledger

| Evidence | Result and scope |
|---|---|
| Backend pytest suite | **19 passed** on 14 December 2026 with the Firestore emulator and a real local Redis server. Covers document lifecycle, scanner and index failures, lease recovery, chat recovery, model switching, history deletion, notifications, distributed quotas, and WebSocket isolation and expiry. [API E2E tests](../../backend/tests/test_e2e.py) · [Firestore E2E](../../backend/tests/test_firestore_e2e.py) · [Clerk tests](../../backend/tests/test_clerk.py) |
| Live Firestore development checks | Earlier implementation checks exercised the API-to-worker upload/chat workflow, including retrieval, citation creation, and two-user isolation. A separate check reopened history after backend recreation and Clerk session renewal. These smoke runs are separate from the checked-in suite. |
| Frontend verification | The **Nuxt production build passed** on 14 December 2026. Earlier implementation checks covered individual login UI states. The mandatory full signed-in browser lifecycle, authenticated upload UI, recovery under interruption, and production accessibility acceptance still need coverage. |
| Production verification | The repository has no recorded production load results, deployed monitoring evidence, tested backups, rollback rehearsal, or release approval. Keep the architecture readiness gate open. |
