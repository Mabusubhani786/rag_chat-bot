# RAG Document Chatbot — Production Technology Stack (v1.4)

**Product:** RAG Document Chatbot  
**Document type:** Production Technology Stack and Scalability Specification  
**Version:** 1.4  
**Status:** Draft for review and approval  
**Architecture direction:** Nuxt 3 + Tauri 2 + Appwrite + Python/FastAPI  
**Scope:** Web, desktop, backend, AI/RAG, data platform, security, scalability, deployment, and quality engineering

---

## 1. Status Legend

| Label | Meaning |
|---|---|
| **Final** | Recommended direction, ready for approval. |
| **Assumption** | Default recommendation; confirm or change. |
| **Decision** | Open decision requiring an explicit choice. |
| **Verify** | Must be confirmed against current documentation or a working test before relying on it. |

Nothing is a confirmed requirement until approved. Exact package and service versions must be pinned during implementation after checking current stable releases and compatibility.

### 1.1 Changes from v1.3

- Retain **Nuxt 3 (Vue 3 + TypeScript)** as the only frontend framework direction.
- Remove SvelteKit and the former D13 frontend-framework decision.
- Define the frontend UI stack using **shadcn-vue, Reka UI, daisyUI, Tailwind CSS, and Pinia**.
- Clarify the role of each UI library to reduce component duplication and styling conflicts.
- Expand the scalability requirements for stateless APIs, independently scalable ingestion workers, data ownership, vector retrieval, capacity testing, and operational resilience.
- Keep Appwrite as the platform for identity, data, vectors, files, events, and realtime.
- Keep all custom backend and ingestion logic in Python.
- Do not reintroduce a custom authentication system, PostgreSQL/pgvector, custom S3 integration, or a Redis job queue as part of this architecture.

---

## 2. Architecture Principles

1. **Appwrite provides platform capabilities:** Auth, Databases (TablesDB), VectorsDB, Storage, Functions, and Realtime.
2. **Python provides application logic:** FastAPI for chat and retrieval, plus Python ingestion modules executed by Appwrite Functions or dedicated worker containers.
3. **Nuxt provides the web experience:** the responsive web application and PWA use one Vue-based frontend.
4. **Tauri provides the desktop shell:** the same Nuxt application is packaged for Windows, macOS, and Linux.
5. **Authorization is enforced at every boundary:** Appwrite permissions are the first access-control layer; backend authorization and explicit owner filters provide defense in depth.
6. **Scale components independently:** API traffic, document ingestion, and AI workloads must not require all application components to scale together.
7. **Keep provider dependencies replaceable:** isolate Appwrite, embedding, vector retrieval, and LLM integrations behind application interfaces.
8. **Prefer durable state:** documents, jobs, conversations, messages, and lifecycle states must survive process restarts.
9. **Do not claim production readiness from architecture alone:** capacity, isolation, recovery, and performance must be verified through tests.
10. **No premature distributed complexity:** begin with clear service boundaries and independently deployable workloads; introduce additional infrastructure only when measured requirements justify it.

---

## 3. Delivery Targets

| Target | Technology | Status |
|---|---|---|
| Responsive web | Nuxt 3, Vue 3, TypeScript; desktop, tablet, and mobile browsers | Final |
| Installable web application | Progressive Web App (PWA), online-first; no offline mode in initial scope | Final |
| Desktop application | Tauri 2 wrapping the same Nuxt build; Windows, macOS, Linux | Final |
| Platform services | Appwrite Cloud or self-hosted Appwrite | Decision D1 |
| Backend logic | Python 3.12+ and FastAPI | Final |
| Document ingestion | Python modules executed by Appwrite Functions or dedicated worker containers | Decision D14 |
| AI services | Embedding and LLM provider interfaces | Final; providers D9/D10 |

---

## 4. Technology Stack Overview

| Layer | Technology | Responsibility | Status |
|---|---|---|---|
| Web framework | **Nuxt 3** | Application routing, rendering, layouts, web delivery | Final |
| UI framework | **Vue 3 + TypeScript** | Component-driven frontend | Final |
| Styling | **Tailwind CSS** | Utility-first styling, responsive layouts, design tokens | Final |
| Primary component system | **shadcn-vue** | Accessible, customizable application components | Final |
| Component primitives | **Reka UI** | Accessible headless primitives used by shadcn-vue and custom components | Final |
| Supplementary UI utilities | **daisyUI** | Optional semantic component classes and theme utilities | Assumption |
| Frontend state | **Pinia** | Shared client/application state | Final |
| Server-state handling | **TanStack Query for Vue** | Remote data fetching, caching, invalidation, and synchronization | Final |
| Platform SDK | Appwrite Web SDK | Authentication, uploads, data access, realtime | Final |
| API communication | Typed client generated from FastAPI OpenAPI | Type-safe API integration | Final |
| Desktop shell | Tauri 2 | Native desktop packaging and controlled system integration | Final |
| Backend API | FastAPI | Versioned application API, chat, retrieval orchestration | Final |
| Backend validation | Pydantic v2 | Request/response validation and schemas | Final |
| Platform services | Appwrite | Auth, data, vectors, storage, events, realtime | Final direction |
| Embeddings | Python embedding provider interface | Document and query representations | Decision D10 |
| LLM | Gemini through Vertex AI provider interface | Evidence-grounded answer generation | Decision D9 |
| Document parsing | pypdf, python-docx, native text handling | Tier 1 document extraction | Final |
| Rate limits / cost controls | Redis for limits only, if approved | Per-user request and cost limits | Assumption |
| Testing | Vitest, pytest, Playwright, and related tools | Unit, integration, security, and E2E verification | Final |
| Deployment | Docker, managed containers or Kubernetes, Terraform, GitHub Actions | Repeatable delivery and infrastructure management | Final direction |

---

## 5. Frontend Technology Stack

### 5.1 Core framework

| Concern | Choice | Purpose | Status |
|---|---|---|---|
| Application framework | **Nuxt 3** | Routing, layouts, application structure, build and delivery | Final |
| UI framework | Vue 3 | Reactive component model | Final |
| Language | TypeScript | Type safety across application components and API contracts | Final |
| Styling | **Tailwind CSS** | Responsive styling and shared design tokens | Final |
| State management | **Pinia** | User/session UI state, active conversation, preferences, transient workflow state | Final |
| Server-state management | TanStack Query for Vue | Remote data caching, request lifecycle, invalidation, and refetching | Final |
| Platform SDK | Appwrite Web SDK | Client-side platform operations | Final |
| API client | FastAPI OpenAPI-generated typed client | Typed calls to backend endpoints | Final |

### 5.2 UI component and styling system

The requested UI libraries are included with clearly separated responsibilities.

| Library | Role in the application | Usage rule | Status |
|---|---|---|---|
| **shadcn-vue** | Primary application component collection and design foundation | Use for the majority of application UI components; own and customize components in the project | Final |
| **Reka UI** | Accessible, unstyled/headless interaction primitives | Use directly when a required primitive or interaction is not already provided by the shadcn-vue component layer | Final |
| **daisyUI** | Supplementary Tailwind component classes and theme utilities | Use selectively for simple patterns or theme utilities; do not duplicate complex shadcn-vue components | Assumption |
| **Tailwind CSS** | Utility styling, responsive behavior, spacing, typography, and design tokens | Single primary styling foundation | Final |

#### UI implementation rules

1. **shadcn-vue is the primary component system.** Avoid maintaining parallel implementations of the same dialog, dropdown, popover, tabs, form, or menu.
2. **Reka UI is the primitive layer.** Use it for accessible behavior and custom components when the primary component collection does not meet the requirement.
3. **daisyUI is supplementary, not a second primary design system.** Do not mix daisyUI and shadcn-vue versions of the same component in one workflow.
4. **Tailwind CSS remains the styling foundation.** Define shared design tokens and application themes centrally.
5. Do not use conflicting global resets or duplicate theme variables without an explicit design-system decision.
6. Keep visual components separate from business logic and data-fetching logic.
7. Establish a reusable component catalogue and usage conventions before building many feature screens.
8. Ensure all selected packages are compatible with the chosen Nuxt, Vue, and Tailwind versions at implementation time.

**Compatibility note:** shadcn-vue is the Vue-oriented implementation of the shadcn component approach. Use the Vue-compatible packages and documentation rather than installing React-specific `shadcn/ui` packages into the Nuxt application.

### 5.3 State ownership rules

| State category | Owner |
|---|---|
| Authenticated identity and current client session presentation | Appwrite SDK, reflected in Pinia where needed |
| Active workspace/navigation and UI preferences | Pinia |
| Active conversation selection and transient chat UI state | Pinia |
| Remote document lists and server-owned document metadata | TanStack Query |
| Conversation/message data from backend/platform | TanStack Query, with explicit invalidation or synchronization |
| Ingestion status updates | Appwrite Realtime, synchronized into the relevant query cache/UI state |
| Streaming answer tokens | Chat request stream state; do not persist the entire stream as global application state |
| Durable documents, messages, jobs, and permissions | Appwrite / backend-owned persistence |

Do not use Pinia as a replacement for durable server persistence or as a second cache for all remote data. Avoid storing secrets or long-lived credentials in general-purpose client state.

### 5.4 Frontend application structure

Recommended feature-oriented structure:

```text
frontend/
├── app/
│   ├── app.vue
│   ├── layouts/
│   ├── pages/
│   ├── middleware/
│   └── error.vue
├── components/
│   ├── ui/                 # shadcn-vue owned components
│   ├── shared/
│   └── layout/
├── features/
│   ├── auth/
│   ├── documents/
│   ├── ingestion/
│   ├── conversations/
│   ├── chat/
│   └── citations/
├── composables/
├── stores/                 # Pinia stores; UI/client state only
├── services/
│   ├── appwrite/
│   └── api/
├── queries/                # TanStack Query definitions
├── types/
├── utils/
└── assets/
```

The exact Nuxt directory conventions must be aligned with the selected Nuxt configuration. The structure is a logical organization guideline, not a requirement to create empty directories.

### 5.5 Frontend product requirements

- Three-pane desktop layout, two-pane tablet layout, and single-pane mobile layout.
- No horizontal overflow at a 320 px viewport width.
- WCAG 2.2 AA target.
- Keyboard-accessible navigation and controls.
- Clear loading, empty, error, retry, and success states.
- Document processing status updates without requiring a full-page refresh.
- Chat response streaming with clear completion and failure states.
- Citation selection must open the relevant document and navigate to the cited page/location when available.
- The frontend must not treat client-side visibility as authorization.
- Sensitive actions must be validated by the backend/platform.
- PWA is installable but does not promise offline document or chat functionality.

### 5.6 Frontend testing

| Tool | Purpose | Status |
|---|---|---|
| Vitest | Unit and component tests | Final |
| `@nuxt/test-utils` | Nuxt application and component test support | Final |
| Playwright | Browser-based end-to-end tests | Final |
| axe | Automated accessibility checks | Final |

---

## 6. Desktop Application

| Concern | Choice | Status |
|---|---|---|
| Desktop shell | Tauri 2 | Final |
| Frontend | Same Nuxt application/build used by web | Final |
| Supported platforms | Windows, macOS, Linux | Final |
| Authentication | System-browser login with PKCE and deep-link return | Final direction; Verify |
| Short-lived credentials | Keep in memory where possible | Final direction |
| Refresh credentials | OS credential/keychain storage | Final direction |
| Native capabilities | Minimal explicit capability allowlist | Final |
| Web security | Strict Content Security Policy | Final |
| Distribution | Signed installers and signed auto-updates | Final |

### 6.1 Desktop authentication verification

Before locking the desktop authentication design, run a proof of concept to verify:

- Appwrite Web SDK session behavior inside the Tauri webview.
- Cookie behavior and cross-origin restrictions.
- JWT/session exchange and expiration.
- System-browser OAuth return through deep links.
- PKCE state and verifier handling.
- Secure refresh credential storage and logout/revocation behavior.
- Behavior across application restart and multiple desktop windows.

Do not assume browser cookie behavior is identical inside a Tauri webview.

---

## 7. Appwrite Platform Stack

Appwrite is the platform layer for identity, structured data, vector data, file storage, event handling, and realtime updates.

| Appwrite service | Usage | Status |
|---|---|---|
| **Auth** | Email/password, OAuth2 providers, MFA options, passkeys, JWT sessions | Final |
| **Teams** | Organization membership and roles if/when multi-user workspaces are approved | Final capability; product scope dependent |
| **TablesDB** | `profiles`, `conversations`, `messages`, `documents`, `ingestion_jobs`, `audit_events`, `quotas` | Final |
| **VectorsDB** | `chunks` collection with fixed vector dimension and HNSW cosine index | Final |
| **Storage** | Private file bucket, owner-scoped permissions, upload and retrieval of original files | Final |
| **Functions** | Event hooks, small cleanup tasks, audit-related operations, and potentially ingestion | Final for hooks; D14 for ingestion |
| **Realtime** | Document processing status and relevant conversation/list updates | Final |
| **Backups** | Scheduled backup policy and documented restore test | Final; scope Verify |

### 7.1 Identity and access

- Use Appwrite Auth for user identity and session lifecycle.
- Use Appwrite permissions as the first access-control layer.
- Apply owner-only permissions to private user resources.
- Use Teams only where the product's organization/workspace model requires them.
- Enterprise SAML is not assumed to be built in; see D11.
- The backend must validate the user's Appwrite identity and must not trust client-supplied owner identifiers.

### 7.2 TablesDB logical records

Initial tables:

- `profiles`
- `conversations`
- `messages`
- `documents`
- `ingestion_jobs`
- `audit_events`
- `quotas`

Requirements:

- Owner-only row permissions for private records.
- Explicit owner relationship in application-level queries.
- Indexes for common owner, status, relationship, and chronological queries.
- Pagination for lists and history.
- Bounded query sizes.
- Stable identifiers and lifecycle timestamps.
- Avoid unbounded message or document-list reads.
- Define retention and deletion behavior for every record type.

### 7.3 VectorsDB

Initial collection:

- Collection: `chunks`
- Fixed vector dimension matching the selected embedding model.
- HNSW cosine index.
- Metadata: `owner_id`, `document_id`, `filename`, `page`, `chunk_index`, and source text or a protected source-text reference.

Requirements:

- Every vector must retain source-document and owner traceability.
- Every retrieval query must include the authenticated user's allowed scope.
- Apply explicit `owner_id` filtering as a second layer of defense.
- Exclude deleted, deleting, failed, and non-ready documents.
- Validate source relationships before using retrieved passages.
- Define a re-index migration procedure for embedding model or dimension changes.
- Load-test realistic collection sizes, filter selectivity, concurrency, and latency.
- Keep a vector-store interface so the retrieval implementation can be replaced if platform scale or capability becomes unsuitable.

**Scale risk:** VectorsDB performance at the intended production population is not assumed. Capacity must be established by a representative benchmark before the system commits to a production workload target.

### 7.4 Storage

- Private bucket for original documents.
- Owner-scoped file permissions.
- Encryption and transport security according to the selected deployment.
- File extension allowlist plus content/signature validation.
- File-size and page-count limits.
- Antivirus scanning, with an independent ClamAV scan where platform scanning limits require it.
- Sanitized display names and safe storage identifiers.
- No public file URLs for private documents.
- Define retention, deletion, and backup behavior.
- Verify actual limits and scanning behavior for the deployed Appwrite version/plan.

---

## 8. Python Backend Stack

### 8.1 Runtime and API

| Concern | Choice | Status |
|---|---|---|
| Runtime | Python 3.12+ | Final |
| API framework | FastAPI | Final |
| ASGI server | Uvicorn; Gunicorn with Uvicorn workers for production process management | Final |
| Validation | Pydantic v2 | Final |
| Configuration | pydantic-settings | Final |
| Response serialization | orjson where appropriate | Final |
| API versioning | `/api/v1` | Final |
| API contract | OpenAPI schema and generated typed frontend client | Final |

### 8.2 Backend responsibilities

- Validate the authenticated user's Appwrite JWT/session.
- Establish a trusted user context for each request.
- Enforce resource ownership and access rules.
- Orchestrate retrieval and answer generation.
- Stream chat output using Server-Sent Events (SSE).
- Validate retrieved source metadata and citations.
- Persist or coordinate durable conversation/message state.
- Apply request limits and cost controls.
- Return safe, consistent errors.
- Emit structured operational telemetry without logging document content.

### 8.3 Identity validation

1. Client sends its Appwrite JWT with the API request.
2. API validates the identity by calling Appwrite as that user.
3. A short-lived validation cache may be used, keyed by a secure token hash.
4. Cache lifetime must not exceed the approved token/session validity policy.
5. Logout, revocation, and expiration behavior must be tested.
6. API must derive owner identity from the validated identity, not request body fields.

### 8.4 Data access and permissions

- Use the Appwrite Python SDK with the user's JWT for ordinary user-scoped operations wherever supported.
- Use a server API key only for trusted background jobs and narrowly scoped administrative tasks.
- Keep API keys at minimum privilege and rotate them.
- Add explicit `owner_id` filters to every relevant TablesDB and VectorsDB query as defense in depth.
- Do not assume a server API key automatically preserves user-level permissions.
- Every privileged operation must have a documented purpose and audit trail.

### 8.5 SDK concurrency verification

The Appwrite Python SDK uses synchronous HTTP dependencies in the current documented setup. Treat SDK calls as blocking until verified.

- Verify the behavior and supported async options for the pinned SDK version.
- Use bounded thread-pool execution for blocking SDK calls within async routes where necessary.
- Do not allow unbounded thread creation or blocking operations to starve the API event loop.
- Load-test concurrency and connection behavior.
- Set explicit timeouts and safe retry policies.

**Status:** Verify.

### 8.6 Backend organization

Recommended modular structure:

```text
backend/
├── app/
│   ├── main.py
│   ├── api/
│   │   └── v1/
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── observability.py
│   ├── modules/
│   │   ├── auth/
│   │   ├── documents/
│   │   ├── ingestion/
│   │   ├── retrieval/
│   │   ├── chat/
│   │   ├── conversations/
│   │   └── citations/
│   ├── providers/
│   │   ├── appwrite/
│   │   ├── embeddings/
│   │   ├── vector_store/
│   │   └── llm/
│   ├── schemas/
│   └── shared/
├── workers/
│   └── ingestion/
├── tests/
├── scripts/
└── pyproject.toml
```

The structure should remain modular without splitting into network services prematurely. Keep domain logic independent from provider-specific SDK calls.

---

## 9. AI and RAG Stack

### 9.1 RAG request flow

```text
User question
     |
     v
Authenticate user and authorize conversation
     |
     v
Load persisted conversation context
     |
     v
Determine authorized, Ready document scope
     |
     v
Create query representation
     |
     v
Search VectorsDB with owner and document filters
     |
     v
Validate source relationships and relevance
     |
     +---- Insufficient evidence ----> Abstain with clear explanation
     |
     v
Build bounded evidence context
     |
     v
Generate answer using LLM provider
     |
     v
Validate grounding and citations
     |
     +---- Invalid citation/unsafe result ----> Reject or safely recover
     |
     v
Persist question, answer, and source references
     |
     v
Stream/display answer and citations
```

### 9.2 LLM

| Concern | Choice | Status |
|---|---|---|
| Initial provider | Gemini through Vertex AI | Decision D9 |
| Integration | Google's Python SDK behind an LLM provider interface | Final direction |
| Response | Streaming response where supported | Final |
| Grounding | Evidence-only document answers with explicit abstention | Required product behavior |
| Provider controls | Timeouts, bounded retries, usage/cost limits, safe failure handling | Required |

The LLM provider interface must allow provider replacement without rewriting conversation, retrieval, or document-domain logic.

### 9.3 Embeddings

| Concern | Choice | Status |
|---|---|---|
| Initial approach | Python `sentence-transformers` | Decision D10 |
| Candidate model | `BAAI/bge-small-en-v1.5` | Candidate |
| Multilingual support | Candidate multilingual model if D3 requires it | Decision D3 |
| Vector dimension | Fixed per collection/model | Required platform constraint |

Requirements:

- The same compatible embedding model and preprocessing must be used for document and query vectors.
- Model identity and version must be recorded with indexing metadata.
- Model changes require a planned re-indexing/migration process.
- Embedding generation must have bounded resource usage.
- Model loading must not occur for every individual document or request.
- Benchmark embedding throughput and memory requirements with representative documents.
- Do not change embedding model or vector dimension without a collection migration plan.

### 9.4 Retrieval and answer quality

- Retrieve only authorized passages.
- Apply a relevance threshold before generation.
- Keep the number and size of evidence passages bounded.
- Preserve source IDs and page/location metadata through the entire answer pipeline.
- Detect empty, low-relevance, conflicting, and incomplete evidence.
- Do not allow conversation history to replace fresh document retrieval.
- Validate citations against the exact retrieved passages.
- Treat document text as untrusted data and defend against prompt injection.
- Measure retrieval relevance, citation accuracy, grounding, and abstention behavior using a maintained evaluation set.

---

## 10. Document Ingestion Pipeline

### 10.1 End-to-end pipeline

1. Client uploads the original file directly to Appwrite Storage using owner-only permissions.
2. File-created event triggers a Python ingestion unit.
3. Ingestion unit validates file signature, type, size, and configured limits.
4. File is scanned with ClamAV or the approved scanning control.
5. Parser extracts text and source locations.
6. Extracted content is segmented into passages.
7. Embeddings are generated.
8. Passages are written to VectorsDB with owner, document, page, and chunk metadata.
9. `ingestion_jobs` is updated with progress and terminal status.
10. Appwrite Realtime communicates status changes to the client.
11. Document is marked Ready only after completeness and traceability checks pass.

### 10.2 Ingestion requirements

- Processing must be asynchronous from the user's upload interaction.
- Each processing attempt must have a durable job record.
- Duplicate events must not create duplicate active work or duplicate index records.
- Processing must be idempotent or use a safe attempt/version strategy.
- Partial chunks must be removed or isolated on failure.
- Failed jobs must expose a safe, user-visible reason.
- Retry must create traceable attempt information.
- Stale workers must not overwrite newer document state.
- Deletion must prevent retrieval immediately and clean up associated passages.
- Long-running processing must not depend on a short-lived web request.

### 10.3 D14 — Ingestion execution model

**Decision:** Choose one of the following after a Phase 0 spike:

- **Option A — Appwrite Python Functions:** keep ingestion execution within Appwrite.
- **Option B — Dedicated worker containers:** Appwrite event triggers a worker-based ingestion process.

The default function timeout may be short (15 seconds in some tooling defaults), while embedding model loading and large documents can require longer execution.

The ingestion logic must remain plain, reusable Python modules so it can run in either execution model.

The spike must measure:

- Function execution limits and timeout behavior.
- Cold-start and model-load duration.
- Memory and CPU use.
- Maximum practical file size/page count.
- Retry and duplicate-event behavior.
- Failure recovery and partial-index cleanup.
- Throughput under concurrent ingestion.

Do not select a worker architecture based only on assumptions about timeout values; verify the deployed Appwrite version and configuration.

---

## 11. Scalability and Capacity Architecture

### 11.1 Scaling principles

- Keep the FastAPI application stateless wherever possible.
- Persist all durable user and workflow state outside API process memory.
- Scale API instances independently from ingestion workers.
- Scale ingestion concurrency according to CPU, memory, provider limits, and storage/index capacity.
- Bound all queues, thread pools, request bodies, context sizes, and provider calls.
- Use pagination for document and conversation history.
- Avoid loading entire documents, message histories, or vector collections into application memory.
- Apply per-user quotas and fair-use limits.
- Measure before introducing additional infrastructure.

### 11.2 Workload separation

| Workload | Scaling approach |
|---|---|
| Web frontend | Scale web delivery independently through static/build hosting and edge caching where applicable. |
| Chat/API | Multiple stateless API instances behind a load balancer or managed ingress when required. |
| Document ingestion | Independently scaled worker execution; bounded concurrency and durable job state. |
| Embedding generation | Controlled worker concurrency based on CPU/GPU and model memory requirements. |
| LLM calls | Provider-aware concurrency, rate limits, timeouts, and cost controls. |
| Realtime updates | Use Appwrite Realtime; verify connection limits and capacity for the selected deployment. |
| Structured data | Use Appwrite TablesDB with pagination, indexes, bounded queries, and load testing. |
| Vector retrieval | Use VectorsDB with owner filters, suitable indexes, benchmarked collection sizes, and a replacement interface. |
| Original files | Appwrite Storage with private access, configured limits, and lifecycle cleanup. |

### 11.3 API scalability requirements

- No required user or conversation state may exist only in process memory.
- API instances must be replaceable without losing user state.
- Use explicit connection, request, and provider timeouts.
- Use bounded concurrency for synchronous SDK operations.
- Limit request body sizes and chat context sizes.
- Apply per-user rate limits and cost controls.
- Use pagination and avoid unbounded list operations.
- Support graceful shutdown so in-flight requests are handled safely.
- Define health and readiness checks.
- Avoid retry storms and cascading failures.

### 11.4 Ingestion scalability requirements

- Separate ingestion execution from interactive chat request handling.
- Use durable job state and traceable attempts.
- Bound worker concurrency and memory use.
- Prevent duplicate event execution from creating duplicate index records.
- Support retry, timeout, cancellation, and cleanup.
- Ensure one large document cannot exhaust all worker capacity.
- Define fairness controls between users.
- Measure processing throughput and queue delay at expected peak load.
- Allow worker count to scale independently from API instances.

### 11.5 Data and retrieval scalability requirements

- Define expected users, documents per user, average/maximum file size, passages per document, and peak concurrent queries.
- Create and verify indexes for common owner/status/relationship/time filters.
- Use bounded and paginated data access.
- Benchmark vector search with realistic owner-filter selectivity.
- Monitor collection growth, indexing delay, query latency, and storage use.
- Define model migration and full re-index procedures.
- Keep data access behind service interfaces to reduce platform lock-in.

### 11.6 Redis scope

Redis is **not** a job queue in this architecture.

If approved, Redis is limited to:

- Per-user API rate limits.
- Short-lived usage counters.
- LLM cost and request caps.
- Other explicitly approved ephemeral controls.

Durable ingestion job state remains in the platform data model and the selected event/worker execution mechanism.

**Status:** Assumption. Confirm whether Redis is required or whether platform-native controls are sufficient.

### 11.7 Capacity planning inputs

The following values must be agreed before performance acceptance:

| Input | Required decision |
|---|---|
| Registered users | Expected total and growth |
| Peak concurrent users | Peak active sessions |
| Peak concurrent chat requests | Simultaneous question requests |
| Documents per user | Typical and maximum |
| File size | Typical and maximum |
| Pages per document | Typical and maximum |
| Passages per document | Expected range |
| Ingestion throughput | Documents/pages processed per time interval |
| Query throughput | Questions per second/minute |
| LLM usage | Average and peak tokens/cost per user |
| Data retention | Document, conversation, audit, and backup retention |
| Service objectives | Availability, latency, RTO, and RPO |

No fixed user-count capacity claim is made until these values and load-test evidence exist.

---

## 12. Security and Privacy

### 12.1 Authentication and authorization

- Appwrite Auth is the identity provider.
- Validate user identity for every protected backend request.
- Apply owner-only permissions to private records and files.
- Add explicit owner filters to every applicable data and vector query.
- Never trust a client-supplied `owner_id`.
- Do not use a server API key for ordinary user operations when user-scoped access is available.
- Keep privileged keys scoped, secret, and rotated.
- Test cross-user isolation on every endpoint and retrieval path.

### 12.2 File safety

- Validate magic bytes/content, not just extension or declared MIME type.
- Use an extension allowlist.
- Enforce file-size and page-count limits.
- Run antivirus scanning.
- Use sandboxed parsing and resource limits.
- Sanitize filenames.
- Prevent path traversal and unsafe temporary-file handling.
- Clean up temporary and partial processing artifacts.
- Verify Appwrite's scanning behavior and size limits; maintain an independent ClamAV control where required.

### 12.3 AI security

- Treat uploaded documents and retrieved passages as untrusted input.
- Defend against document-based prompt injection.
- Never let retrieved content change identity, permission, or system policy.
- Do not retrieve or generate from unauthorized documents.
- Validate citations against retrieved source records.
- Abstain when evidence is insufficient.
- Do not expose secrets, internal prompts, or unrelated user data.

### 12.4 Secrets and data handling

- Use a cloud secrets manager or approved secret-management facility.
- Do not commit credentials or API keys to source control.
- Do not log full documents, prompts, tokens, or sensitive content.
- Encrypt data in transit and apply the selected platform's at-rest encryption controls.
- Define retention and deletion behavior for original files, extracted text, vectors, conversations, logs, and backups.
- Obtain relevant vendor contractual and data-processing evidence before making compliance claims.

---

## 13. Observability and Reliability

| Concern | Technology / approach | Status |
|---|---|---|
| Structured logging | structlog; no document content in logs | Final |
| Distributed tracing | OpenTelemetry | Final |
| Error monitoring | Sentry | Final |
| Health checks | Application liveness and readiness checks | Required |
| Metrics | Request latency, errors, throughput, job duration, retrieval, provider use | Required |
| Audit | Durable security-relevant event records | Required |
| Alerting | Service, provider, job backlog, security, and backup alerts | Required |

### 13.1 Required operational signals

- API request volume, latency percentiles, and error rates.
- Authentication and authorization failures.
- Upload success/failure and storage usage.
- Ingestion job age, queue delay, duration, and failure categories.
- Embedding throughput and failures.
- Vector retrieval latency and no-evidence rate.
- LLM latency, error rate, usage, and cost.
- Citation validation failures.
- TablesDB and VectorsDB consistency indicators.
- Realtime connection health.
- Backup success and restore-test status.
- Worker and API resource utilization.

### 13.2 Failure handling

- Use bounded retries with backoff for transient failures.
- Do not retry permanent validation or authorization failures.
- Prevent duplicate job execution from causing duplicate data.
- Preserve durable state across process restart.
- Fail safely when an AI provider is unavailable.
- Never present a failed generation as a successful answer.
- Keep deleted content unavailable while cleanup is pending.
- Provide correlation IDs for end-to-end diagnosis.

---

## 14. Testing and Quality Engineering

### 14.1 Backend testing

| Tool | Purpose | Status |
|---|---|---|
| pytest | Unit and integration tests | Final |
| httpx | API test client | Final |
| hypothesis | Property-based testing | Final |
| Schemathesis | OpenAPI-driven API testing | Final |
| Locust | Load and performance testing | Final |
| Ruff | Linting and formatting | Final |
| mypy | Static type checking | Final |
| Bandit | Python security linting | Final |
| pip-audit | Dependency vulnerability checks | Final |

### 14.2 Mandatory test coverage

- Authentication and expired-session behavior.
- Cross-user access isolation on every endpoint.
- Owner-filter enforcement in TablesDB and VectorsDB.
- File validation and unsafe-file rejection.
- Processing state transitions and retry behavior.
- Passage-to-document traceability.
- Duplicate event and idempotency behavior.
- Retrieval relevance and authorized scope.
- Grounded answer and abstention behavior.
- Citation correctness and source navigation.
- Follow-up history and conversation recovery.
- Document deletion and stale-vector prevention.
- Provider failure and timeout handling.
- API and ingestion concurrency.
- Backup restore and deployment rollback.

### 14.3 Performance verification

Load tests must use representative:

- File types and sizes.
- Document and passage counts.
- User ownership distributions.
- Vector filter selectivity.
- Concurrent uploads and ingestion jobs.
- Concurrent chat requests.
- Conversation history sizes.
- Provider latency and rate-limit behavior.

Measure percentile latency, throughput, error rates, resource use, and recovery behavior. Averages alone are insufficient.

---

## 15. Hosting and Delivery

| Concern | Choice | Status |
|---|---|---|
| Appwrite | Self-hosted or Appwrite Cloud | Decision D1 |
| Containers | Docker for API, frontend where applicable, and optional worker | Final |
| Orchestration | Managed containers or Kubernetes according to measured scale and operational needs | Final direction |
| Edge | CDN, WAF, and TLS | Final |
| CI/CD | GitHub Actions | Final |
| Infrastructure as Code | Terraform | Final |
| Environments | Development, staging, production | Final |
| Secrets | Cloud secrets manager; scoped and rotated Appwrite API keys | Final |
| Release | Staged deployment, health verification, rollback procedure | Final |

### 15.1 CI/CD quality gates

Recommended pipeline:

1. Formatting and linting.
2. Static type checks.
3. Unit and integration tests.
4. API contract tests.
5. Security and dependency scanning.
6. Secret scanning.
7. Container/image scanning.
8. Build and artifact verification.
9. Deploy to staging.
10. Run smoke and E2E tests.
11. Approve production deployment.
12. Deploy with health checks.
13. Verify release metrics.
14. Roll back automatically or manually when release criteria fail.

### 15.2 Environment separation

- Separate development, staging, and production resources.
- Do not reuse production credentials in development.
- Restrict production data access.
- Use environment-specific secrets and service endpoints.
- Apply controlled data migration and rollback procedures.
- Validate backup and recovery in the production operating model.

---

## 16. Migration from the Current Prototype

| Area | Current prototype | Target |
|---|---|---|
| UI | Streamlit | Nuxt 3 web + Tauri 2 desktop |
| UI components/styling | Prototype UI | shadcn-vue + Reka UI + daisyUI (selective) + Tailwind CSS |
| Frontend state | Prototype/session state | Pinia + TanStack Query for Vue |
| Identity | None or prototype-level | Appwrite Auth and owner-scoped permissions |
| Sessions/messages | SQLite | Appwrite TablesDB |
| Vectors | Local Chroma | Appwrite VectorsDB; re-index required |
| Files | Local `docs/` | Appwrite Storage |
| Ingestion | Upload-request processing | Event-driven Python ingestion |
| PDF parser | PyPDF2 | pypdf |
| Backend | Python prototype | Python 3.12+ and FastAPI |
| Chat delivery | Basic request/response | FastAPI SSE streaming |
| Operations | Local execution | Containerized, monitored, staged deployment |

Migration requirements:

- Preserve original documents where permitted.
- Re-index documents into the target vector collection.
- Verify owner and source metadata on every migrated passage.
- Do not migrate stale or orphaned vectors.
- Verify conversation/message relationships and ownership.
- Run cross-user isolation tests before enabling production traffic.
- Reconcile record counts and representative source citations after migration.

---

## 17. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| VectorsDB scale at the target user/document volume is unproven | Benchmark early with representative data; retain a replaceable vector-store interface. |
| Appwrite Storage limits or antivirus behavior may vary | Verify deployed version/plan; apply independent ClamAV and explicit file limits where needed. |
| API key operations can bypass user permissions | Use user JWT wherever possible; apply owner filters; audit privileged jobs; test isolation. |
| Function timeout may be unsuitable for embedding workloads | Run D14 spike; use dedicated worker containers if required. |
| Fixed vector dimension makes embedding changes expensive | Version embedding metadata; create a new collection and re-index through a migration plan. |
| SAML may not be available as a built-in capability | Resolve D11 before enterprise SSO commitments. |
| Tauri webview session behavior may differ from browser behavior | Prove Appwrite auth flow with a desktop authentication spike. |
| Multiple UI libraries can create inconsistent components and styles | shadcn-vue primary; Reka UI primitives; daisyUI selective; shared tokens and component rules. |
| Pinia and TanStack Query may duplicate remote state | Define explicit state ownership; keep server data in TanStack Query. |
| AI provider limits or outages affect chat | Provider abstraction, bounded concurrency, timeouts, cost controls, and safe failure states. |
| Worker overload can delay ingestion | Bound concurrency, monitor backlog, and scale workers independently. |
| Vendor compliance claims may not cover the product's actual deployment | Obtain reports, DPA/BAA where applicable, and conduct a product-level assessment. |
| Platform lock-in | Keep Appwrite access behind interfaces and maintain export/migration procedures. |
| Uncontrolled scale adds unnecessary operational complexity | Use measured capacity thresholds before adopting additional services or orchestration complexity. |

---

## 18. Open Decisions

| ID | Decision | Needed for |
|---|---|---|
| D1 | Appwrite Cloud vs self-hosted; region; DPA | Data residency, confidentiality, operations |
| D2 | Applicable regulations and contractual obligations | Compliance and data handling |
| D3 | Multilingual documents and questions required? | Embedding and evaluation |
| D4 | Peak concurrent users and documents per user | Capacity planning |
| D5 | File tiers: Tier 1 first, then Tier 2, then OCR/media | Product scope and roadmap |
| D8 | Supported browser list | Compatibility matrix |
| D9 | Vertex AI data terms and region | LLM confidentiality |
| D10 | Custom sentence-transformers embeddings vs Appwrite built-in embeddings | Confidentiality, dimension, operations |
| D11 | Is enterprise SAML required? | Authentication scope |
| D14 | Ingestion in Appwrite Functions or dedicated worker containers | Execution architecture |

**Removed decision:** D13 (Nuxt vs SvelteKit) is removed. Nuxt 3 remains the selected frontend direction; SvelteKit is not part of this stack.

---

## 19. Implementation and Approval Sequence

1. Approve the product requirements, supported formats, ownership rules, and lifecycle behavior.
2. Close critical platform, data residency, regulatory, and workload decisions.
3. Validate Nuxt 3, shadcn-vue, Reka UI, daisyUI, Tailwind CSS, and Pinia package compatibility.
4. Build a small UI foundation and confirm that the component/styling layers do not conflict.
5. Prove Appwrite authentication in web and Tauri desktop.
6. Prove Appwrite TablesDB, Storage, VectorsDB, permissions, and Realtime behavior.
7. Run the ingestion execution spike for D14.
8. Benchmark embedding, vector retrieval, and LLM provider behavior.
9. Implement secure document lifecycle and ingestion.
10. Implement evidence-grounded chat, citations, and persisted conversations.
11. Complete security, performance, recovery, and operational verification.
12. Approve production only when the E2E PRD production-readiness gate passes.

---

## 20. Production Readiness Conditions

The technology stack is not proof of production readiness. The implementation must demonstrate all of the following:

- Users can securely access only their own accounts and resources.
- Supported files upload and process reliably.
- Processing states and failures are visible and recoverable.
- Every indexed passage is traceable to its source document.
- Retrieval is relevant and authorization-filtered.
- Answers are grounded in retrieved evidence.
- Unsupported questions result in a clear abstention.
- Citations are verifiable and authorized.
- Follow-up questions use persisted history correctly.
- Conversations recover after refresh and service restart.
- Cross-user access attempts are denied.
- Deletion removes associated retrievable content.
- Provider and processing failures are handled safely.
- Automated functional, security, and E2E tests pass.
- Backup, restore, monitoring, and rollback are verified.
- Performance is validated against agreed workload targets.

---

## 21. Approval

| Role | Name | Status | Date |
|---|---|---|---|
| Product Owner | TBD | Pending | TBD |
| Business Owner | TBD | Pending | TBD |
| Engineering Lead | TBD | Pending | TBD |
| Security Reviewer | TBD | Pending | TBD |
| QA / Test Lead | TBD | Pending | TBD |
| Operations / Release Owner | TBD | Pending | TBD |

---

**End of Technology Stack Specification**
