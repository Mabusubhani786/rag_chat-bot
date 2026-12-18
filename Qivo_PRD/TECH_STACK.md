# qivo — Technology Stack Recommendation

**Version:** 1.4  
**Date and official-documentation review:** 18 December 2026  
**Product baseline:** qivo PRD v1.0 (PRD.md, saved revision 0)  
**Architecture baseline:** qivo Software Architecture & System Design v1.0 (ARCHITECTURE.md, saved revision 0)  
**Status:** Recommended implementation stack, subject to proof-of-concept, security/privacy review, dependency lock and approved production budget.
**Revision 1.4:** User approved shadcn/ui (Vue-compatible shadcn-vue), daisyUI and Lucide icons for the UI layer. Replaces the previous component suite; retains Vue.js + Vite + TypeScript, Tailwind CSS, Vue Router, TanStack Vue Query and Vercel static hosting. Render, Appwrite Cloud, Cloudinary and all non-frontend decisions remain unchanged. CPU inference, email and provider-specific security/recovery remain feasibility gates.

| Document control | Definition |
|---|---|
| Product authority | PRD v1.0 is the sole business specification. Architecture v1.0 supplies component IDs, ADRs, workflows, data/consistency model, APIs and traceability. No third product specification is used. |
| Purpose | Select concrete technologies to implement the existing architecture without expanding approved scope or creating separate services for each module. |
| Readers | CTO, technical architects, engineering, QA, security/privacy, product owners and project stakeholders. |
| Evidence | Official project release notes, compatibility/licensing documentation, model publisher cards, cloud provider service/pricing documentation, and OWASP technical control guidance. Links are cited inline and in §18. |
| Decision status | Stack recommendations are proposed technical decisions. PRD assumptions A-01–12 and numerical targets remain pending approval. No software has been implemented, dependencies installed together, or workload benchmark executed for this recommendation. |
| Change control | Record stack decision, dependencies/compatibility, security/licensing implications, cost, affected PRD FR/NFR and architecture ADR, tests, migration and accountable approver. |

**Legend:** **Core** = recommended for the launch implementation (subject to technical and business approval); **Conditional** = needed only if an existing PRD Should Have capability or documented scale/quality trigger requires it; **Not selected** = alternative, not another mandatory tool. Version families are explicit compatible starting points; exact patch releases are named only where identified in official documentation at review. Resolve current supported, security-patched versions into reproducible lockfiles and image/model digests; no unverified claim that every dependency combination has already been integration-tested. Costs are illustrative estimates, not contractual provider quotes.

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Project and Requirement Analysis](#2-project-and-requirement-analysis)
3. [Recommended Complete Technology Stack](#3-recommended-complete-technology-stack)
4. [Frontend Technology Stack](#4-frontend-technology-stack)
5. [Backend Technology Stack](#5-backend-technology-stack)
6. [Database and Data Management](#6-database-and-data-management)
7. [Authentication and Security](#7-authentication-and-security)
8. [API and Integration Strategy](#8-api-and-integration-strategy)
9. [Real-Time and Background Processing](#9-real-time-and-background-processing)
10. [Infrastructure and Deployment](#10-infrastructure-and-deployment)
11. [Testing and Quality Assurance](#11-testing-and-quality-assurance)
12. [Monitoring and Observability](#12-monitoring-and-observability)
13. [Technology Comparison Table](#13-technology-comparison-table)
14. [Architecture-to-Technology Mapping](#14-architecture-to-technology-mapping)
15. [Estimated Infrastructure and Operational Costs](#15-estimated-infrastructure-and-operational-costs)
16. [Development Considerations](#16-development-considerations)
17. [Risks and Technical Limitations](#17-risks-and-technical-limitations)
18. [Final Stack Recommendation](#18-final-stack-recommendation)

## 1. Executive Summary

qivo is a free, private document-grounded question-answering product whose answers must use verifiable evidence from authorized exact source versions. Insufficient evidence is clearly identified. Users upload and process documents, verify sources and continue private conversations. Authorization, durable state, deletion and recovery remain mandatory.

### 1.1 User-selected platform

| Responsibility | Selected provider | Boundary |
|---|---|---|
| Frontend hosting | **[Vercel](https://vercel.com/)** | Static Vue.js + Vite + TypeScript SPA; no domain API, document processing or model execution on Vercel. |
| Backend hosting and execution | **[Render](https://render.com/)** | Python/FastAPI service, background workers and private CPU inference. |
| Database | **[Appwrite Cloud](https://appwrite.io/)** | Appwrite's managed native PostgreSQL with pgvector and FTS; main application database and separately recovered small privacy-control database. |
| File storage | **[Cloudinary](https://cloudinary.com/)** | Restricted raw assets, exact encrypted originals, protected sanitized preview artifacts and permitted report output; no public media gallery. |

These are the only selected hosted providers. This revision changes hosting, storage, work dispatch, control placement and inference execution without changing PRD scope, authorization, evidence, quality or free-service policy. Use the ordinary provider project/deployment dashboards. No dedicated release automation or infrastructure management toolchain is part of the stack.

### 1.2 Cohesive implementation

- Vue.js 3 + Vite + TypeScript, shadcn-vue, daisyUI 5, Lucide Vue, Tailwind CSS, TanStack Vue Query and Vue Router are the approved frontend. Vercel hosts static output; no Nuxt application runtime or server-side rendering is required.
- Retain Python 3.13, FastAPI, Pydantic, Uvicorn, SQLAlchemy and psycopg, Alembic and existing modular domain boundaries. Render runs API and asynchronous execution.
- Select **Appwrite native PostgreSQL**, not a separate database host. Appwrite's direct SQL product supports pgvector and the existing relational transactions, scoped search and RLS [S15–18]. Its TablesDB API is a different product, and VectorsDB is described as beta; native PostgreSQL minimizes architecture changes. The browser never connects directly.
- Cloudinary holds immutable raw assets with opaque IDs; use authenticated delivery and server-side application encryption. FastAPI authorizes each bounded delivery and retrieves/decrypts internally; no reusable signed Cloudinary URLs or plaintext content delivered through public CDN links. Prove exact byte recovery, file size/format support, deny and all-copy deletion before handling real documents.
- PostgreSQL work/lease/outbox rows and Render background workers replace a separate queue provider. No new cache or queue service. Authenticated status polling stays durable.
- Retain BGE-small-en-v1.5 CPU embeddings and Qwen3-8B model family. Render documents CPU/RAM compute plans, not a verified suitable GPU plan [S20]. Use private **llama.cpp CPU inference with publisher Qwen3-8B GGUF Q4_K_M** candidate. Quantization and CPU latency/throughput require actual held-out quality and workload benchmarks. Do not claim production concurrency on CPU; if gates fail, hold production or seek approval to change inference.
- Keep first-party secure server sessions and Argon2id/WebAuthn. Appwrite Messaging requires a connected provider, and Appwrite Auth's default SMTP is for its own generic identity flows. No additional mail vendor is selected; the required external verification/recovery delivery is a specific unresolved launch gate (§7–8). Do not claim arbitrary email delivery from Appwrite.
- Keep app health, product metrics, auditing, privacy controls, testing and recovery; use application metadata and standard provider dashboards. No independent hosted monitoring provider.

### 1.3 Current-release constraints

Selected providers support an initial implementation, not automatic production readiness. Critical gates: eligible regions and data terms; Appwrite database extension, RLS and independently recoverable CTRL; Cloudinary 25 MB proposed file limit plus encryption overhead, raw access protection and backup/cache purge; Render parser isolation and CPU generation quality/latency; approved transactional email delivery. If any mandatory safety or performance gate fails, restrict the pilot to approved synthetic scenarios or delay launch; no unapproved additional provider or relaxed acceptance policy.

## 2. Project and Requirement Analysis

### 2.1 Product and architecture scope

| Baseline fact | Technology implication |
|---|---|
| 12 PRD modules, 70 functional requirements (61 Must, 9 Should), 15 non-functional requirements | Modular application packages with explicit domain interfaces and versioned API; trace Must acceptance, feature-gate optional capabilities rather than independent services. |
| Private individual accounts, visitor, verified owner, scoped platform staff; no shared teams | Account-qualified resources, strong owner checks and least-privileged roles; no organization-specific tenancy implementation. Each owner's resource namespace isolated in common services. |
| PDF, DOCX, TXT, MD, PPTX, XLSX, CSV; scanned PDF text recognition | Python format-specific bounded extractors, OCR, canonical text/coverage/anchors. PDF page rendering and source verification, text fallback for unsupported native preview. |
| Exact version, selected single/multiple/all-ready source scope and persistent history | Immutable version identity + frozen scope, owner-qualified FK/constraints and evidence refs, transactionally persisted turns and attempts. |
| Document-only answers, transparent partial/abstention, conflicts, correct citations | Hybrid retrieval, constrained candidate JSON, provenance and claim validation; no browser/tools/live external evidence, no answer streaming before approval. |
| Free plan and uniform limits | Atomic quota reservation and settlement; bounded fair queues, capacity budget; no payment SDK or billing database. |
| Immediate revocation, active removal and recovery-copy expiry; source-dependent answer restriction | Explicit deny decision journal, delivery fence, reverse dependencies and asynchronous verified purge; no stale index or backup restoration granting access. |
| Operations/admin metadata, aggregate reports, suppression and audit | Minimal metadata projections and OpenTelemetry with deny-by-default fields; separate staff grant and purpose, no ordinary private-body access. |

### 2.2 Planning assumptions copied from PRD (not approved targets)

| Dimension | PRD A-05/A-07 planning input | Technical sizing/validation impact |
|---|---|---|
| User/workload | 1,000 monthly active accounts, 100 concurrent active users, 50 concurrently processing versions, 25 concurrent answers, 10,000 retained versions in evaluation workload | Initial load-test shape; independently scale interactive, OCR, retrieval and generation; not a monthly answer-count forecast. |
| Document caps | 25 MB/file; 10/batch; 25 accepted new versions/day; 1 GB and 100 retained versions/account | Streaming upload with bounded actual bytes, reservations, per-owner storage/day metrics. 50 processing attempts peak may translate to short lived tasks; not 50 continuously running. |
| Extent | 500 PDF/PPTX pages/slides, DOCX when reliable; 1m extracted chars; workbook 20 sheets, 50k populated rows/100 columns per sheet/table | Per-format/resource bound and traceable omission handling; do not flatten large tables blindly. |
| Question | 4,000 chars; 100 delivered answer/partial/abstention/day; one in-flight per owner | Preserve one acceptance-period reservation; no count for failed/cancel/refusal; input and per-attempt token/time budget. |
| Processing concurrency | 3 active attempts per account; 2 automatic transient retries (3 attempts total), 3 manual retry requests per version/day | Owner/global slots, queue fairness, generation fencing, no extra version or upload unit on retry. |
| Scope and history | explicit ≤20 selected docs or all eligible current within account cap, one version per doc; 500 conversations, 500 user turns/thread | Freeze exact version IDs, bound relevance candidates; archive counts; older scope immutable. |
| Latency NFR-01/02 | p95 metadata ≤2s; first meaningful accepted question status ≤2s; terminal ≤30s typical ≤5 docs, ≤90s all-ready; 120s max unless terminal | Split acceptance, polling and execution; bounded retrieve/prefill/decode/validation; no timeout classified as insufficient evidence. |
| Processing NFR-03 | p95 ≤5min typical text up to 10MB/100 pages equivalent; ≤20min near-limit/scanned; 30min delayed; 60min attempt timeout | Separate I/O and CPU-intensive tasks, test worst document cases, queue included. |
| Availability/recovery | ≥99.5% monthly, ≤1% unexpected eligible errors, 4h RTO, 15min exceptional RPO, no routine accepted loss or deleted resurrection | Provider redundancy subject to plan validation, durable acceptance and outbox, independent durable current privacy checkpoint. Recovery budget is not permission to restore deleted content. |
| Deletion A-06 | immediate deny; ≤24h active removal; ≤30d recoverable-copy expiry; 365d minimal audit, shorter other categories | Resource/control state, active purge verified by category, copy schedule shorter than policy, restore gate, metadata-only audit. |

### 2.3 Requirement drivers and success checks

| Driver | PRD / Architecture trace | Technology decision |
|---|---|---|
| Trustworthy answers | BR-03–06, NFR-14, KPI-04–07; ADR-05–06 | pgvector exact scoped retrieval + full-text, canonical passages, structured local CPU candidate, verification gate. |
| Authorization and privacy | BR-01/08/12/15/16, NFR-05/11; ADR-04/07 | server sessions, PostgreSQL owner checks/RLS, independent Appwrite CTRL journal, protected Cloudinary, no external content processor default. |
| Durable business state | BR-07/13, NFR-07/12; ADR-01–03/11 | PostgreSQL transactions/constraints, outbox and domain job records, at-least-once SQL work claiming, conditional revision/fence. |
| Usability | NFR-01/08/09/13; ADR-08/12 | Vue.js + accessible primitive components, responsive source UI, authorized status polling and safe preview fallback. |
| Scalability / free product | BG-05, NFR-02–04/06/15; ADR-01/08/10 | Render separate worker pools, durable SQL admission, Appwrite native PG, scoped relevance and CPU capacity measured; no extra cluster per module. |
| Operations | BG-06, FR-REP/NOT/ADM/OPS, NFR-10/11/15; ADR-09/10/14 | Metadata projections, approved mail adapter pending, safe application telemetry and provider metrics. |

Quality targets in PRD: relevance precision ≥85% and evidence coverage ≥90%; grounding and citation accuracy ≥98% quality judgment; abstention ≥95% on unanswerable with ≤10% false abstention; 100% real-source resolution/authorization release cases and no critical unsupported claim or leakage. These are provisional gates, not generic model benchmark scores. Other KPI acceptance derives from PRD §2 and §16. Evaluate on the actual representative corpus (≥300 question cases, ≥30 eligible fixtures per supported type, ≥30 scanned PDF cases, ≥100 explicit unauthorized attempts plus full permission matrix). No data handling or testing shortcut.

### 2.4 Missing information and decision impact

| Unknown / approval status | Consequence | Recommendation and gate |
|---|---|---|
| A-01 global-first eligible markets, data residency and provider terms | Vercel static distribution, Render execution, Appwrite DB and Cloudinary asset region/access/backup processing must be reviewed together | No region presumed. Verify applicable region combinations and jurisdiction, TLS latency, provider terms/quotas and restore proof before real data. |
| Operating budget and real demand not supplied | CPU model replicas and private asset capacity may dominate; quota is not usage forecast | Cost bands (§15) provisional; approve actual quote and safe pilot scope; no paid user features. |
| Exact data classification and processor terms | Private original and derived data handled by selected providers under approved restrictions | Controlled CPU inference only; verify Appwrite/Render/Cloudinary terms before private data. No external AI provider selected. |
| Grounding and CPU performance on approved corpus | Quantized 8B model may fail latency or quality | Test actual corpus and peak profile; compare locally supported approved model candidates, right-size or hold production. |
| Average document sizes/page density/OCR mix/chunk volume, peak pattern | Storage/DB/index, parsing task-hours and CPU model throughput uncertain | Measure representative fixtures/demand and actual token/byte distributions; use sensitivity scenario and admission controls. |
| A-02,A-10 exact browser/native preview support | Some PDF/layout or OOXML content not safely renderable | Safe raster/text fallback and original download; confirm per-format fixture, supported browser matrix. |
| A-04/A-12 staff account proof, recovery, additional-factor rollout; market-specific policy | Identity and support operations need explicit approved process | Application server-session design with established Argon2 and WebAuthn libraries; staff enrollment/recovery and independent grant/approval reviewed before production. |
| A-06 recoverable copies and exception obligations | Vendor backup retention defaults can conflict with removal deadline | Choose bounded retention, inventory every copy, verify version purge/backup expiry, independent control journal. Privacy review and restore test mandatory. |
| Existing team skills and account plan unknown | Native PostgreSQL, Render worker limits, Cloudinary protection and Vue/Vite require integration learning | Verify provider subscriptions and team ability; validate actual runtime version, email route and isolation before launch. |

The recommendation is possible without additional user decisions, but these gates must be formally approved before production. Do not assume organization tenancy, external knowledge, billing or additional product behavior.

## 3. Recommended Complete Technology Stack

### 3.1 Category-level recommendation

| Category | Recommendation/status | Purpose and fit | Advantage | Limitation / control |
|---|---|---|---|---|
| Frontend | Vue.js 3.5.x, Vite 8.x, TypeScript, Node.js 24 LTS (build) — Core | Responsive private client-rendered SPA, typed API and explicit routing. | Static hosting, straightforward separation from backend | Exact plugin peers and browser tests. |
| UI/design | shadcn-vue + Reka UI, daisyUI 5, Tailwind CSS 4, Lucide Vue — Core | Source-owned interactive primitives; complementary status visuals; shared design tokens and consistent icons. | Vue-native customization, theme consistency, local SVG assets | Separate component ownership, controlled plugin CSS, dependency compatibility and WCAG evidence required. |
| State | TanStack Vue Query 5, Vue Composition API and Vue Router — Core | Authorized query status, local draft/navigation. | No duplicate store | Invalidate memory on owner/scope/control change. |
| Backend | Python 3.13, FastAPI, Pydantic v2, Uvicorn, SQLAlchemy 2.1, psycopg 3, Alembic — Core | Modular rules, transactions and long work. | Mature document/AI ecosystem | CPU jobs outside API. |
| API | REST/HTTP + OpenAPI 3.1, typed browser client — Core | Versioned acceptance/status and content gateway. | Explicit contracts | CSRF, CORS, checked binary transfer. |
| Database | Appwrite native PostgreSQL 17, provider-supported pgvector 0.8.x candidate, FTS; separate small Appwrite native CTRL — Core | Owner constraints, transactions, hybrid search, independent deny journal. | Preserves architecture without more providers | Paid native instances; verify extension, role, region, primary/failover and recovery. |
| Cache | Browser memory only, static Vercel assets; PostgreSQL indexes — Core | Fast static delivery and bounded reads. | No extra private state copies | Monitor polling; no cached authorization. |
| Auth/access | Opaque server sessions, Argon2id, staff WebAuthn, RLS and CTRL — Core | PRD policies and immediate revoke. | Exact app control | Email route unresolved; security testing. |
| File storage | Cloudinary authenticated raw assets, SDK and encrypted bytes — Core | Original versions, preview/report output. | Managed raw assets and IDs | Verify raw limits, access protection, backup/cache removal. |
| Real-time | HTTP polling + Vue Query, revision/ETag as appropriate — Core | Durable processing/status and refresh recovery. | Simple reconnect | Poll load; no provisional factual stream. |
| Jobs | Appwrite PG work/lease/outbox + Render background workers — Core | Parse, answer, removal, notification and report. | No additional broker | Polling, transaction/lease/fence correctness. |
| Search/AI | Native FTS + pgvector, BGE-small CPU, llama.cpp/Qwen3-8B GGUF CPU candidate — Gated core | Relevant evidence and validated answer. | No additional vector/model host | CPU capacity/quality gate; benchmark. |
| Integrations | Cloudinary Python SDK, psycopg, private model HTTP, email adapter pending — Core | Protected storage and model; account notices. | Few providers | Real email required; no unapproved external service. |
| QA | pytest/HTTPX, Vitest/Vue Test Utils, Playwright, axe-core, k6 — Core | Functional/security/accessibility/load/evidence tests. | Reproducible | Verify real selected services too. |
| Hosting | Vercel static Vue/Vite SPA, Render API, workers and private service — Core | User-selected hosting; no frontend server runtime. | Managed platform deployment | Plan limits, regions, CPU and provider outage. |
| Monitoring | Render logs/metrics/health, Appwrite monitoring, Vercel and Cloudinary usage, safe OpenTelemetry/app projections — Core | Safe diagnosis and KPIs. | No separate monitoring host | Retention, alert and redaction verification. |
| Security | TLS, scoped credentials, RLS/CTRL, CSRF/CSP, gateway, parser isolation and bounded recovery — Core | Confidentiality and safe data lifecycle. | Defense in depth | No assumed common private network or compliance certification. |

### 3.2 Architecture topology

```mermaid
flowchart TB
 U[Owner or scoped staff browser] --> V[Vercel static Vue and Vite SPA]
 U -->|Authenticated HTTPS API and binary transfer| R[Render FastAPI web service]
 R --> P[(Appwrite native PG REC EVID IDX WORK PROJ)]
 R --> C[(Independent Appwrite CTRL database)]
 R --> A[(Cloudinary protected raw assets)]
 P --> W[Render background workers claim durable work]
 W --> G[Scoped execution gateway and restricted parser]
 G --> A
 G --> P
 W --> E[CPU BGE embeddings]
 W --> L[Private Render llama.cpp Qwen3 GGUF]
 W --> C
 W --> P
 W --> N[Persisted in-product notifications]
 N --> M[Approved email adapter pending]
```

Arrows represent purpose-bound interfaces, not broad credentials. Parser execution receives no general database/storage/model credentials; the restricted gateway fetches and publishes. Cross-platform public TLS endpoints may be necessary; verify IP allowlists and actual region.

### 3.3 Version and compatibility baseline

Official documentation reviewed 18 December 2026. Previous verified release references are retained where applicable. Exact dependency combinations, provider patches/extensions and configuration must be tested; stable security-patched versions pinned at implementation lock.

| Technology | Selected version/reference | Compatibility and license |
|---|---|---|
| Node.js | 24 LTS [S01] | MIT, third-party notices, support to Apr 2028; build only. |
| Vue.js / Vite | Vue 3.5.47 and Vite 8.0 stable release references [S02,S04] | MIT; use @vitejs/plugin-vue, Node 24 LTS meeting Vite requirements and exact Vue/plugin/UI peers; test build and browser. |
| TypeScript | 6.0 candidate [S03,S05] | Apache-2.0; actual vue-tsc/Vue and Vite plugin support test; use supported stable version if incompatible. |
| Tailwind CSS | 4.x [S06] | MIT; one Vite integration and shared token system. |
| shadcn-vue / Reka UI | Current stable Vite-compatible registry/CLI; 2.8.2 published release reference [S07] | MIT; source components are owned by qivo; Reka UI dependency and utility peer versions follow selected registry. Lock the CLI and component source revision together; verify generated imports. |
| daisyUI | 5.x; 5.7.50 published release reference [S67] | MIT core; Tailwind 4 plugin, allowlisted complementary classes only. Review licensed add-ons separately; none required. |
| Lucide Vue | v1, @lucide/vue, per current official migration and shadcn-vue guidance [S07,S68] | ISC with upstream notices as applicable; named Vue icon imports; resolve current stable version and matching component registry imports at lock. Do not install both legacy and current Vue icon packages. |
| Vue Query | v5 [S08–09] | MIT, Vue 3.3+ documented; Vue Router integration. |
| Vue Router | 5.7.5 stable release reference; 5.x candidate [S09] | MIT; verify Vue Router and selected Vue component registry compatibility at exact lock. Use maintained compatible Router 4.x only if the selected package constraints require it. |
| CPython | 3.13 security-patched [S10] | PSF, security lifecycle to Oct 2029; verify Render runtime/wheels. |
| FastAPI | 0.168.3 candidate; Pydantic v2, maintained Uvicorn [S11–12] | MIT/BSD-3-Clause as applicable; resolver and API tests. |
| SQLAlchemy/psycopg/Alembic | 2.1.10, 3.x, 1.x [S13–14] | MIT/LGPL package notices; explicit psycopg dialect and migrations. |
| PostgreSQL/pgvector | Appwrite native **PG17** explicitly selected; provider offers 17 and 18, verify actual minor and supported pgvector 0.8.x candidate [S15–18] | PostgreSQL license, PG17 upstream support to Nov 2029. Do not assume exact old provider patch. Test extension, RLS, primary-only Reads and recovery. |
| Cloudinary | Stable Python SDK selected at lock [S31–32,S35] | Service terms and SDK license; verify raw authenticated asset behavior and backup removal. |
| Embedding | BAAI/bge-small-en-v1.5 via SentenceTransformers/PyTorch CPU [S21–22] | MIT model; 384 dims/512 token input; verify exact model/tokenizer digests. |
| Generation | Qwen3-8B-GGUF Q4_K_M publisher candidate; compatible stable llama.cpp build [S23–25] | Apache-2.0 model, MIT runtime; CPU instruction set/RAM/structured-output and quantized quality tests. |
| Parser | pypdf/pypdfium2, Tesseract 5, python-docx, python-pptx, openpyxl, CSV/TXT stdlib, markdown-it-py, ClamAV [S26–27,S59] | Exact native binary/package notices and format/resource limits; isolation gate. |
| Test tools | pytest, HTTPX, Vitest, Vue Test Utils, Playwright, axe-core, k6 [S36–42] | Compatible stable family and license review. |
| Hosted services | Vercel, Render, Appwrite Cloud, Cloudinary [S17–18,S20,S31–32,S47–51] | Plan/region/terms govern availability; actual project configuration and limits verified before launch. |

## 4. Frontend Technology Stack

### 4.1 Vue.js + Vite + TypeScript

**Vue.js 3 + Vite + TypeScript** is the selected frontend for the source viewer, private document library, conversation history, upload/readiness, permissions-specific admin experience and asynchronous status. Use Vue single-file components with Composition API and strict TypeScript for API outcomes, enums, scopes, claim markers, pagination, revision and error models. Use the official Vue Vite plugin (@vitejs/plugin-vue), Vue Router, reusable layouts/components and scoped composables. Run `vue-tsc --noEmit` for type checking independently of the production `vite build`; publish the static `dist/` output on Vercel. Node 24 LTS is build/test tooling only. No server-side rendering, frontend API server, Nitro or Nuxt application framework is required; FastAPI retains all domain logic. Confirm exact Vue/Vite/plugin/shadcn-vue/Reka UI/daisyUI/Lucide/Vue Query/router peers, vue-tsc/TypeScript compatibility, browser matrix and Tailwind requirements against PRD [S01–09].

- Serve static Vite-built Vue SPA from Vercel; call Render FastAPI over HTTPS at an approved same-site API custom domain. Configure exact credentialed CORS origin allowlist, API-origin Secure HttpOnly cookie and CSRF/Origin checks. No Vercel Function or CDN proxy of private binary data; no private API caching. Test deep links, cookie behavior and direct binary transfers against actual limits.
- Configure explicit named and lazy-loaded routes with Vue Router, nested layouts, route metadata and navigation guards for owner/staff experience. FastAPI independently enforces permissions on every request; client guards are not security boundaries. Use TanStack Vue Query for server-state queries and mutations; avoid duplicate private caches. Browser back/deep links revalidate current session and authorization. Configure HTML5 history and Vercel SPA fallback to index.html for valid frontend navigation only; exclude API/transfer paths and asset requests from rewrites. Test refresh and direct deep links/unknown routes.
- Generate typed client from approved FastAPI OpenAPI 3.1 using **openapi-typescript** or equivalent approved generator (recommend openapi-typescript with minimal typed fetch wrapper, [S57]); use strict schemas/examples instead of manually duplicating contracts. Exact package release/peer compatibility lock in sprint 0.
- Use browser fetch for ordinary requests and bounded status polling; native upload progress via XMLHttpRequest only for approved binary upload flow (one transport helper, not a second state framework). Consistent error mapping, abort on navigation, action ID and expected revision, safe retry and lost-response recovery. 202 = accepted state, not finished result.

### 4.2 Design system

Use **shadcn-vue**, the Vue implementation of shadcn/ui, as qivo's primary accessible component system; use **daisyUI 5.x** as a complementary Tailwind plugin and **Lucide Vue** as the single icon collection. Use **Tailwind CSS 4.x** for responsive layout and shared design tokens. The original React shadcn/ui package is not compatible with Vue and is not a dependency. Install generated shadcn-vue source components through its documented Vite setup; maintain their source and Reka UI behavior under qivo ownership. Use the current Lucide Vue v1 package (@lucide/vue) only with a compatible shadcn-vue registry; if a supported registry still generates lucide-vue-next imports, select one compatible icon release and normalize all imports before lock rather than shipping both packages. [S06–07,S67–68]

| UI responsibility | Selected owner | Boundary and rationale |
|---|---|---|
| Interactive controls | shadcn-vue + Reka UI | Buttons, inputs, selects, forms, dialog/sheet, dropdowns, menus, tabs, tooltips, combobox, table and navigation primitives. Keyboard/focus behavior and semantic structure remain in Vue. |
| Supporting visual components | daisyUI | Status badges, non-interactive loading/skeleton and progress indicators, non-interactive statistics and alert visuals only, with qivo semantic wrappers and accessible labels. No duplicate buttons, modals, dropdowns, inputs or tabs. |
| Design tokens and responsive layouts | Tailwind CSS + qivo CSS custom properties | One authoritative set of color, typography, spacing, radius, elevation, focus and semantic state tokens. Map daisyUI semantic variables to the same values as shadcn-vue; a single theme preference, no competing theme reset. |
| Icons | Lucide Vue | Named imports for consistent locally bundled SVGs, stroke weight and sizing. Use visible text or accessible labels for icon-only actions; hide decorative icons from assistive technologies; no remote icon loader or redundant collection. |
| Qivo-specific UX | Project-owned Vue components | Source verification panel, scope selector, document upload/library, conversation/answer rendering, citation markers and admin views compose the approved primitives rather than introducing a separate UI kit. |

**Integration and governance**

- Use one Tailwind Vite plugin. Configure daisyUI to emit only approved component styles (component allowlist via documented include configuration); use a distinct prefix such as `dui-` for daisyUI classes, disable default themes and unwanted base/global styles, and map any required daisyUI variables to the qivo theme tokens. Confirm the selected plugin actually emits the required variables and classes with the restricted configuration.
- Preserve shadcn-vue semantic CSS variables and Reka interaction behavior when customizing; do not introduce a separate Vue runtime component library, duplicated accessibility wrappers, conflicting resets or two versions of the same component. Encapsulate daisyUI presentational classes in shared Vue wrappers.
- Self-host approved font assets and bundle only used Lucide icons. Any copied component source, package and icon asset must retain applicable license notices. No remote runtime asset lookups or private-content telemetry.
- Maintain a component inventory and theme ownership map. Test light/dark token parity if multiple themes are enabled, contrast/focus, keyboard and screen readers, status announcements, loading/reduced-motion behavior, responsive layout, production CSS generation and bundle size before UI acceptance. No accessibility or dependency-compatibility claim until the configured stack passes testing.

| Area | Implementation choice | User requirement / caution |
|---|---|---|
| Navigation/layout | Responsive workspace shell, CSS flex/grid, keyboard-operable sidebar/drawer, separate admin views | 320 CSS px to desktop, portrait/landscape, 200% zoom; no hidden route authorization assumption. |
| Forms | Native accessible controls and local typed validation; server primary validation, errors associated with fields | Credential-manager/paste, generic auth errors, confirmation/re-auth. Do not add form libraries unless measurable complexity. |
| File library | shadcn-vue table/list and controls; daisyUI status badges/progress; sorting/filter/paging server-authoritative | Explicit partial/limited acknowledgment, failed/retry/cancel, no fabricated progress. |
| Conversation | Typed status enum, safe text and claim-marker rendering as components (plain escaped text, not raw HTML) | Distinguish answer, partial, abstention, refusal, failure and restricted tombstone; no private content before final gate. |
| Verification | Server-sanitized raster page preview for supported PDF, exact version/anchor and canonical excerpt/table representation; accessible text fallback/original download | No arbitrary original PDF/OOXML embedding or remote links; if preview unavailable, truthful anchor/fallback. pypdfium2 on worker reused for OCR/page render. No mandatory extra PDF.js browser parser. |
| Dialogs and notices | shadcn-vue/Reka dialogs, focus handling; daisyUI alert visuals inside semantic live-region wrappers; no reliance only on color | Destructive confirmation, durable status, loading/empty/blocked/error; keyboard-only. |
| Reports | Accessible native tables and simple summary charts as needed; no mandatory chart package | User usage and admin aggregates with units/counts/freshness/suppression; optional export through API. |

Component primitives help accessibility but do not establish conformance. Test focus trap/recovery, keyboard and screen-reader navigation, meaningful citation marker/return path, contrast, reflow, status announcements, conditional button disable with server enforcement. Recheck Tailwind browser requirements against approved support rather than silently exclude devices.

### 4.3 State management

| State class | Recommendation | Security/consistency behavior |
|---|---|---|
| Server state | TanStack Vue Query v5 (@tanstack/vue-query) | Query keys include authenticated workspace context and resource ID/revision; short-lived in-memory authorized data, disable persistent/query hydration of private bodies; purge on account/session change, denial, deletion and restriction. Status refetch always current API. |
| Local UI/draft | Vue refs/reactive state, computed values and scoped composables for dialog, filters, scope and session-local draft | Unsubmitted drafts not retained after logout; no private localStorage/indexed DB/service worker content. Keep context small. |
| Route state | Vue Router explicit route definitions and guards, harmless filter parameters only | No question/citation text, recovery secret or private labels in query strings; link opaque ID never permission. Sensitive verification action carefully protected, never logged. |
| Actions | Logical action ID, expected revision, exact result state from server | Prevent duplicate submission and stale mutation, never optimistic Ready/Answered/Deleted; recover accepted state via GET. |
| Cache invalidation | On current control denial and server state mutation, route access refetch, status/result invalidation | UI cannot retract data already seen/copied, but no new stale delivery; do not render restricted cached payload. |

No Pinia or additional global store required at launch. If cross-component draft complexity grows, use Vue Composition API and scoped composables first; private draft state stays in memory and is purged on session/account change. No private SSR payload, client persistence or globally shared user state. All account isolation, quota, authorization and deletion enforced backend regardless of frontend cache.

## 5. Backend Technology Stack

### 5.1 Modular Python application

**FastAPI + Pydantic v2 + Uvicorn**, **SQLAlchemy 2.1 with psycopg 3**, **Alembic**, **uv** for environments/lock [S10–14,S58]. One deployable API codebase with domain packages and explicit commands/queries. Multiple Render web service instances when capacity justifies; independently run worker/task entrypoints derived from same package contracts, no 12 separate microservices. Use Python 3.13 patched application image for dependency maturity; ML server runs separate tested image. FastAPI request/response models validate type, allowed fields and OpenAPI; business invariants domain code and record constraints, not merely schema. Use parameterized SQLAlchemy queries, explicit transactions for acceptance/counters/relationships, conditional revision update and locks. Synchronous blocking parser/OCR/embedding/inference never run on event loop; separate worker/task pools.

| Architecture responsibility | Technology implementation and boundary |
|---|---|
| EDGE | FastAPI router/middleware + typed Pydantic models, session context, input size, CSRF and rate category, correlation and redaction; streaming authorized binary transfer bounded by control gate. |
| Domain services | Python modules ACC/IAM/QUOTA/DOC/PROC/RET/ANS/CIT/CON/PRIV/REP/NOT/ADM/OPS, application command transaction and pure domain policies; typed internal interfaces. |
| REC adapters | SQLAlchemy repositories with explicit owner-qualified filters, psycopg async for API I/O, scoped sync/async worker adapters as appropriate; bounded pool, no transaction network call except carefully reviewed durable deny coordination. |
| Schema and state changes | Alembic versioned migrations, check/unique/FK constraints and same-owner compound keys, approval and policy revisions, backfill and expand/contract. |
| JOB/background | Python dispatcher and workers; Appwrite PostgreSQL outbox and canonical work records polled by Render workers; domain lease/fence, result completion through owning module. |
| Integration | Cloudinary Python SDK and psycopg adapters (sync calls off event loop/worker), HTTPX for bounded private inference and API tests; no generic arbitrary URL request initiated from input documents. |
| Quality / safety | Internal typed evidence/answer schema, format-specific adapters, policy/claim and citation guard, approved fixtures; no LLM framework/autonomous agent. |
| Error handling | Common safe error taxonomy per ARCHITECTURE §10; expected domain errors distinct from unexpected/dependency failure, policy refusal/abstention independent. Audit safe metadata only. |

### 5.2 Service package ownership and implementation layout

Proposed monorepo directory structure; directory names illustrative, not a new required file deliverable.

```text
qivo/
  web/                 Vue.js, Vite, TypeScript, router, components and tests
  server/
    qivo/
      api/             routing, models, session and response gateway
      application/     use-case transaction orchestration
      domains/         account, identity, quota, documents, processing,
                       retrieval, answers, citations, conversations,
                       privacy, reports, notifications, admin, operations
      ports/           explicit data, object, search, work, model, audit contracts
      adapters/       Appwrite PostgreSQL, Cloudinary, durable SQL work/CTRL, email adapter pending, private inference
      workers/        dispatch, parsing controller, answer, purge, notify/report
      security/       purpose grants, policy guards, content delivery fence
    migrations/        Alembic
    tests/             rule, integration, contract, security, evaluation fixtures
  executors/
    parse/             restricted format extraction image
    embeddings/        CPU model artifact and bounded execution image
    inference/         pinned llama.cpp build/config/GGUF model manifest
  tests/               Playwright, load and approved quality corpus manifests
  docs/                PRD, architecture and technology reference
```

A domain module owns business record mutations and rules; other modules call interfaces through application orchestration. PRIV controls restriction and audit, IAM current session/owner/capability. Admin never bypasses domain guard or receives body. Worker result is proposal to domain; no independently published Ready or answer. Shared domain packages may use same core schema, but restricted untrusted parser process/task cannot directly read DB or cloud-wide artifacts.

### 5.3 Document parsing and evidence adapters

Choose focused libraries per supported format instead of all-purpose converter with uncontrolled macros, document rendering or external connector. Use **pypdf** 7.4.1 docs baseline for text and page identity and **pypdfium2** for isolated PDF rasterization (OCR and safe page images). They serve distinct functions, not two competing text parsers. For Python 3.13 compatibility choose exact compatible patched versions with actual wheel/import and fixture tests. pypdfium2 bundles PDFium/third-party code: verify binary license inventory and patch updates; no unreviewed commercial/AGPL library. Tesseract binary in isolated parser image with English language data; maintain version and data hashes. [S25–27]

| Format / concern | Recommended library/capability | Behavior and purpose | Limit / validation |
|---|---|---|---|
| PDF text | pypdf (official stable docs 7.4.1; BSD-3-Clause) [S26] | Extract readable text/page order and retain exact file-page locator/offset context; detect protection before evidence. | Layout/tables may be ambiguous; fixture extraction/failure, no invented coordinates; no claimed OCR. |
| PDF raster and scan | pypdfium2 (stable family, dual-license package/bundled PDFium notices to verify per release); Tesseract OCR 5.x with English trained data (Apache-2.0 project) [S26–27] | Render selected bounded page safely, recognize legible scanned text; page/recognized-text warning; safe raster preview. | OCR quality/CPU/time and source layout; omit unreadable pages explicitly or fail; image pixel/resolution and page limits; native memory-unsafe parser isolated. |
| DOCX | python-docx (1.2.0 official docs, MIT project) [S26] | Visible paragraphs/headings/readable cells, paragraph/section/table anchors. | No reliable page number unless actual available; exclude hidden/tracked changes/unsupported objects and external refs; document limitations. |
| PPTX | python-pptx 1.x (docs 1.0.0 baseline, MIT) [S26] | Visible slide text and readable tables, slide number | No notes/media/visual-only diagrams; test hidden/unsupported text handling. |
| XLSX | openpyxl 3.1.x (docs 3.1.3 baseline, MIT), read-only and stored-value handling [S26] | Visible sheet/cell/range and stored displayed readable values; row/col headers and provenance | Do not recalc formulas, fetch external links, interpret absent cached value; explicit hidden/omitted sheets and ranges; ZIP expansion caps. |
| CSV / TXT | Python stdlib `csv`, bounded text decoding, line iterator [S10] | Record/field header and line anchor, explicit malformed data | No formula execution; malformed record/encoding reason, no silent guess. |
| MD | markdown-it-py (current stable compatible, MIT project) + literal original line map [S26] | Heading/line structure while treating raw input as literal source; no URL fetch | Never render raw HTML/scripts as trusted; map canonical text/excerpt to source. |
| File safety | Actual magic/signature and type-bound validation; OS sandbox/task isolation; bounded archive expansion; **ClamAV** signature scan as one layer (GPLv2 daemon, distribution/license review) [S59] | Reject corrupt/protected/ineligible/unsafe input before publication; scan known malware in quarantine | Antivirus not guarantee; sandbox remains mandatory; budget scanning CPU/signature updates and test. No execute macros, links, formulae or shell interpolation. |

PDF rendering, archive/XML decompression and OCR are attack surfaces. Stage assets in restricted Cloudinary storage; a trusted controller authorizes one exact owner/version, fetches through the scoped gateway and hands only that file to a resource-limited, isolated parser subprocess/task on Render. Enforce CPU/memory/time/size/archive expansion/pixel limits, no general credentials or secret inheritance, restricted egress, read-only code and ephemeral work area. Return only staged bounded output to the job gateway; revalidate fence and output. Standard Render service separation alone is not a per-document sandbox. Prove OS/process isolation and network restrictions on the actual plan; Render Sandboxes is documented public beta and not assumed production-ready. If the required isolation cannot be enforced, do not accept real untrusted files. Remove temp data on cancellation/crash; reconcile orphan staging. Explicitly label verified partial coverage; no hidden truncation.

**Format caveat:** exposing a library's generic text output is insufficient to meet PRD. Own coverage and source-location adapters, expected visible range detection, exact-version canonical representation, header/row mapping, safe preview and recognition flags. Validate against PRD format corpus instead of claiming complete visual interpretation.

### 5.4 Retrieval and answer execution

**Embedding:** `BAAI/bge-small-en-v1.5` via SentenceTransformers and CPU-only PyTorch image. Publisher documents 384-dimensional vectors and max sequence 512, MIT model license [S21–22]. Fits English launch assumption and reduces index memory vs larger representations. Pin exact model/tokenizer repository revision and safetensors/approved artifact hash; offline internal loading, no remote-code execution and no provider calls. Preserve passage boundaries and use ≤512 token encoder limit including special tokens; candidate starting chunk target 300–400 tokens with overlap only within canonical source boundary; retain anchors and evidence coverage. Tune on fixture performance, not an invented business cap. One model version per generation; separate model namespace/dimension and controlled reindex for upgrade, no silent historical version change.

**Generation:** retain Qwen3-8B model family, use publisher Qwen3-8B-GGUF Q4_K_M on llama.cpp CPU private service on Render, pending acceptance [S23–25,S20]. Publisher artifact approximately 5.03 GB before runtime/KV/context and concurrency memory; choose measured service plan. Pin exact artifact and build; test non-thinking prompt, grammar/schema structural output and source verification. Stateless candidate invocations, no model tools, public server, private prompt/output logging, remote content access, training or unapproved service fallback. Disable cross-owner prompt cache reuse, bound context/output tokens, execution and concurrency; model service has no document/DB credentials.

| Stage | Implementation, invariant and cost trade-off |
|---|---|
| 1 Source scope | RET reads version snapshot/ack/current authority, scope allowlist owner/version generation, check CTRL. No implicit new versions or outside docs. |
| 2 Candidate retrieval | PostgreSQL FTS + exact cosine pgvector over owner/authorized version candidates, combined rank by reciprocal-rank fusion (RRF) and passage dedupe. Candidate size/top evidence tuned against KPI; preserve distinct/conflicting sources. Optional HNSW only when measured needed (§6). |
| 3 Canonical evidence pack | Resolve real canonical passage and offsets from EVID; label recognized text, limited coverage, source identity; omit unauthorized. Prior dialogue clarify referents only, not evidence. Limit pack by measured token budget, ensure coverage; no unbounded all-doc context send. |
| 4 Candidate generation | QAEXEC passes only bounded selected evidence + current question/allowed context, typed candidate output: outcome, supported parts/claims, cited passage IDs, unsupported gaps/conflict/source attribution. No arbitrary links, execution/SQL, outside facts or agent action. Treat passage text as untrusted. |
| 5 Verification | Validate schema, passage IDs membership and exact version/owner/locator/excerpt, claim-to-passage relation, calculation inputs and conflict/uncertainty; reject fabricated IDs/unsupported claim, bounded retry/repair or genuine partial/abstention when successful retrieval supports that. Technical failure separate. Semantic support not guaranteed by JSON schema or an LLM self-check: use independent quality tests and conservative fail-closed gate; optional locally evaluated cross-encoder/reranker or verifier only if needed. |
| 6 Publish | Current PRIV/IAM source/account check and fence, atomically terminal attempt + dependency refs + usage settle. EDGE rechecks at delivery; no speculative factual token stream. |
| 7 Recovery | Cancel/timeout/worker fail release reservation, regenerate new explicit attempt with fresh scope. Staged/cancelled results cleaned, no late stale source answer. |

**Inference capacity policy:** Render documents CPU/RAM compute plans, no verified suitable GPU instance. Benchmark actual CPU instruction set, model startup, context/KV memory, output throughput, concurrency and latency with approved corpus. Quantization affects quality; compare supported local candidates only with identical held-out tests. The PRD proposed 25 concurrent answers and 30s typical/90s all-ready terminal targets are not established. If CPU fails, hold production or seek explicit approval to change inference. No automatic external fallback.



## 6. Database and Data Management

### 6.1 Authoritative and derived data

Use **Appwrite Cloud managed native PostgreSQL**. This is an Appwrite-hosted database with direct TLS SQL, pgvector, backup/PITR and replica options, distinct from TablesDB SDK [S17]. Select PG17 explicitly; check actual minor/extension and security patch. Use two separately provisioned native database instances/projects to preserve independent CTRL authority; one database provider, not duplicate product database.

| Store | Selected realization | Control and lifecycle |
|---|---|---|
| REC | Appwrite native PG main tables | Owner-qualified keys/FKs, state/revisions and durable transactions. |
| OBJ | Cloudinary authenticated raw; encrypted originals, sanitized preview/report assets | Immutable qivo version identity, opaque asset ID/public ID, type, exact checksum/bytes and wrapped key reference; no overwrite. |
| EVID | Restricted PostgreSQL schemas | Canonical immutable passages, locators, claim/answer content and reverse source links. |
| IDX | pgvector + FTS/GIN | Eligible generation only, scoped exact search first, derived and removable. |
| WORK | SQL job/outbox/lease/receipt tables polled by Render workers | Durable dispatch without standalone broker; idempotent claim, bounded retries and fence. |
| CTRL | Separate Appwrite native PG instance, separate restore authority | Primary-only reads, monotonic deny decisions, conditional transactions; no private content and no shared REC rollback. |
| PROJ | PostgreSQL restricted audit/aggregate and safe provider metrics | Separate purpose/permissions, metadata only. |
| RECOVERY | Appwrite managed backups/PITR, controlled Cloudinary backup/expiry | Inventory, expiry and independent current authority before reopening. |


**PostgreSQL constraints and indexing:**

- Owner context comes only from authenticated server context or narrowly issued job grant, never from a supplied owner identifier. Application policy checks plus PostgreSQL Row Level Security (RLS) on private tables (including forced RLS where appropriate); connection pool identity must not be table owner, elevated or have BYPASSRLS. Separate migrations role; transaction-local identity set and cleared safely. Validate missing owner context denies all rows. Scope by account and exact generation before candidate return or canonical evidence reads. No user SQL or arbitrary client query.
- Enforce compound owner-qualified foreign keys for document/version/passage/answer/citation links, unique idempotency scope keys, allowed lifecycle states, unique attempt keys, immutable generation/locator identity, and explicit tombstone/receipt state. Identity email uniqueness must align with account lifecycle and verification, not expose account existence to outsiders.
- B-tree indexes on owner/status/revision/time, owner/document/version, owner/conversation/message order, due work/lease and reverse answer-to-source dependency. Keyset pagination with stable tie-breaker; indexes on bounded queries. Search/filter sort semantics follow API route catalog, not raw client SQL.
- Manage concurrency with row locks for quota reservations, source-generation publication, session lifecycle, ordered attempts and deletion; conditional updates and optimistic revision for edits. Establish lock ordering per owner then scoped resource/work to limit deadlocks. Retry transient serialization/deadlock only through idempotent operations. Use READ COMMITTED with explicit locks where sufficient; stronger isolation only when invariant tests show needed. Never hold database connections/transactions while running OCR, inference, long transfers or email.
- Partition only when retention or observed hot tables require it; automate policy-based deletion and VACUUM/ANALYZE. Large deletion across children can work in bounded idempotent batches after immediate restriction. Verify provider encryption at rest, TLS, optional allowlisting, least privilege, SQL parameterization, and separate test data. Treat embeddings as sensitive derived content, not anonymized.
- Use SQLAlchemy 2.1 SQL expressions and explicit typed domain repositories, Alembic reviewed migrations, psycopg 3 connection settings/pooling. Establish pool budget across tasks from measured Appwrite database capacity; monitor lock waits, statement duration, connection saturation. Use Appwrite provider pooler only where its mode preserves transaction-local context and primary-only authority; test failover and role state.

### 6.2 Retrieval storage and search plan

| Decision | Baseline and qualification |
|---|---|
| Passage segmentation | Preserve structurally meaningful bounded segments (page sections, paragraphs, slide elements, sheet/row/cell range); tokenizer-aware chunk budget including overlap, within model's 512-token input including special tokens; store canonical anchors and source/processing generation. Chunk size/overlap are tunable experiments, not product assumptions. |
| Embeddings | BGE-small-en-v1.5, 384-dimension float vector, normalized cosine comparison, pinned model+tokenizer digest and embedding generation. English only per proposed MVP language policy; detect out-of-scope/limited content without inventing successful coverage. |
| Lexical | PostgreSQL tsvector, appropriate English/simple language config and GIN. Use exact quoted/identifier match where relevant, sanitize query construction, and benchmark tables/numbers. Preserve canonical raw text, do not use index term as displayed citation. |
| Vector | Exact search across authorized eligible version candidates first. One account may have many passages, especially near-limit files; benchmark realistic skew and selected/all scopes. No cross-owner or old-generation candidate returned to caller/model. |
| Hybrid ranking | Merge authorized lexical/semantic results through deterministic rank fusion, dedupe repeated passages, preserve conflict/coverage and exact locator. Tune candidate depth and context budget on development set, then measure on held-out PRD corpus. |
| ANN scale gate | Consider pgvector HNSW, with version/owner eligibility filtering, iterative index scan where supported and exact scoped fallback. ANN filtering can under-return results; measure recall and explain plan against exact reference on rare/large scopes. IVFFlat is a secondary alternative with training/tuning and quality trade-offs. Do not create global unfiltered ANN output. |
| Re-index and migrations | Build shadow generation, validate completeness and source scope, atomically publish matching evidence/index generation where permission still valid; cancel and purge after restriction. Never substitute an old embedding generation silently. Re-embed in controlled backfill, not during interactive reads. |

For the 10,000-version proposed evaluation profile, a planning assumption of 100 chunks/version yields 1 million vectors and 1.536 GB of raw 32-bit vector coordinates; text, metadata, tuple/index and maintenance overhead are extra. This is not a database sizing claim; load Test §11 and cost sensitivity §15 cover the heaviest authorized account, concurrent delete/ingest, and actual vectors per version.

### 6.3 Cloudinary protected file storage

Cloudinary stores file assets; Appwrite stores associations, immutable version metadata, key references and canonical evidence, not original binaries. Use documented raw asset APIs and distinguish resource type (raw/image/video) from delivery type (upload/private/authenticated). Test raw/authenticated on the actual plan for each format [S31–32,S35].

- Generate random opaque asset ID/public ID per immutable qivo version. Stream bounded file into controlled temporary stage; validate actual size, signature/MIME and malware safety; preserve original bytes, SHA-256 and owner/version associations. Server-side signed upload with overwrite disabled. No unsigned preset, remote fetch, auto-tagging/AI processing or user-specific public IDs.
- Store originals as application-encrypted raw assets using reviewed Python cryptography primitives (authenticated encryption with unique nonces/per-file data keys; keys wrapped by protected versioned application key from Render secret settings; DB stores wrapped key/reference). Use bounded authenticated chunks and verify integrity before exposing plaintext; account for encryption overhead and test rotation/recovery. This is server-side encryption, not E2EE. Apply same policy to protected previews/exports; no provider-side transformation of private originals.
- Generate safe page preview internally in restricted parser, separate opaque asset per version. Text/canonical excerpt and original download fallback where appropriate; never claim full visual rendering.
- Retrieve through FastAPI content gateway; server-only authenticated time-limited non-CDN fetch where supported, exact asset ID and bounded units, current authorization before each handoff. Cloudinary documents signed access and time-limited private download; verify raw/authenticated behavior on actual plan. No signed URL/token/secret handed to browser. Signed URLs are bearer access and cannot satisfy immediate revocation. Browser response private/no-store; verify raw unauthenticated access denied. If provider cache persists encrypted bytes, no plaintext access is possible outside current gate; nevertheless verify removal/expiry of all copies.
- Test proposed 25 MB plaintext file plus envelope overhead, original byte equality, raw extension/type/size and concurrency, bandwidth and Admin API limits, public retrieval denial, no conversion/remote fetch, and backup policy. Do not silently lower qivo file limit to fit provider tier. Free credits are not a production sizing guarantee.
- Render temporary staging is not permanent file storage: bounded, isolated and removed after acceptance/failure/cancel. No persistent document copies to Render disks/logs.

### 6.4 Durable privacy barrier and deletion

Architecture ADR-04 requires monotonic deny decisions independent of restoring product state. Use a separately provisioned Appwrite native PG control instance (prefer separate project and separate privileged restore role). Verify independent restore and current watermark, primary-only authoritative read/conditional transaction and effective failover, not eventual read replica or read-splitting. Separate database does not alone establish independence of provider-wide failure. If latest authority cannot be proven, deny affected access and block release.

1. Serialize conflicting publication/delivery against shared per-owner fence. Short bounded permits verify current CTRL owner/resource epochs, current session and exact source dependencies, hold through authorized byte handoff. Exclusive restriction cancels/fences further permits and waits for previous bounded handoffs to finish or fence before acknowledgement. Do not hold a transaction over full transfer or inference. Never use a cached decision.
2. Record durable monotonic CTRL restriction first; apply REC deny/epoch and durable purge work/receipt. Ack only if both confirmed. Failure between stages remains denied; reconcile from control, retry idempotently. Cross-instance writes are not globally atomic. Validate linearization/locking/fencing across multiple Render instances, worker crashes, connection cutover and restore.
3. Recheck CTRL/IAM before retrieval, publish and delivery; immediately restrict dependent answer payload when cited source deleted/permanently unavailable. Remove text, derived data, anchors, search/export/follow-up association per PRD; independent original user question remains until thread/account deletion. Withhold transient unavailable source until revalidated; never substitute re-uploaded version.
4. Remove all matching active REC/EVID/IDX rows, Cloudinary original and derived preview/export assets, temporary uploads, work and cache references. Delete exact asset ID and correct delivery/resource type; request invalidation of applicable cached assets. Explicitly enumerate and purge backed-up versions (Admin API documents deletion of all versions by asset ID, even for deleted asset [S32]). Verify absence/inaccessible state beyond API response; CDN invalidation asynchronous, no bearer plaintext link. Remove wrapped key references; key removal alone is not proof all copies erased.
5. Track owner receipt, verified active removal and copy expiry separately. Proposed immediate deny, ≤24h active removal, ≤30d recoverable copies; provider internal backups/caches/logs and all retained data must demonstrably meet bound. Escalate deadline failures while keeping deny. Do not accept original private files before validating retention terms and backup controls.
6. Isolated REC restore via Appwrite managed backups/PITR; proposed 7–14d retention within product 30d maximum, verifies actual plan [S18]. Never restore older CTRL with REC. Establish current independent watermark and reconcile deny state, work, counters, protected asset/evidence refs and dependent answers before reopening. Test lack of source resurrection. If CTRL proof is lost, hold closed pending verified current decisions; no RTO claim before recovery drill.

### 6.5 Backup, ownership and retention

- Appwrite docs describe TLS, optional IP allowlists, backups/PITR and replica/HA choices [S17–18]. Verify actual plan and encryption, use non-elevated application/restore/migration roles. Primary endpoints for policy, quota, work, control and source authority; optional read replicas only for non-authoritative metrics. TLS cert/hostname verification; restrict source addresses if supported by Render/Appwrite plans. 
- Vercel static shell only; Appwrite, Render and Cloudinary may use different processing/storage/CDN regions. Confirm market-specific provider terms, selected locations, data use and backup handling. No assumed co-location or common private network.
- PRD A-06: notification history 90d, issue metadata 180d from closure, operational detail 90d, minimal audit/receipt 365d, anonymous aggregates up to 24 months, active owned resources retained until deletion/policy. Remove personal linkage where required; exceptions reviewed. Inventory all asset/backup/temp copies. Production data never enters development or test copies.

## 7. Authentication and Security

### 7.1 Identity selection and authorization

Select first-party, narrowly scoped application identity using mature, audited libraries rather than writing cryptographic primitives. This is a high-responsibility security decision; validate against managed identity alternatives if team cannot demonstrate secure lifecycle and support. Preserve PRD account statuses, verification/recovery, session policy, staff scopes, suspension/appeal, approved destructive actions and immediate restrictions.

| Control | Implementation choice and acceptance |
|---|---|
| Credential verification | argon2-cffi Argon2id; random per-credential salt, tunable memory/time/parallelism parameters, encoded hash parameters, safe constant-time verification library. OWASP minimum example 19 MiB, 2 iterations, parallelism 1 [S28]; benchmark stronger settings within safe login capacity. Rehash after approved parameter upgrades; do not log or store plaintext. |
| Verification/recovery | Cryptographically random action token, hashed verifier stored with purpose/account/status/expiry/consumption; single-use atomic consume and expiry, identical response semantics for unknown email. Generic approved transactional mail (route pending), controlled verified origins for return path, no arbitrary redirects. |
| Session | High-entropy opaque cookie, hash verifier at rest, Secure, HttpOnly, appropriate SameSite, no broad Domain attribute, HTTPS only. Server idle/absolute timeout, session rotation at login/privilege change, reauth for sensitive action, current account and staff grant check. Revoke immediately on logout, reset, suspension, deletion and security policy. Avoid JWT as durable authorization. |
| Browser threats | Same-site custom frontend/API domains, exact credentialed CORS allowlist, CSRF token and Origin checks for unsafe operations; explicit allowed origins if unavoidable. Strict CSP, frame and mime-sniff protections, output escaping, sanitize preview, markdown, filename; no arbitrary HTML or remote image loading from uploaded content. No secrets or private state in localStorage/service worker/CDN cache. |
| Staff factor | WebAuthn using python-fido2 relying-party validation, correct rpID/origin, one-time challenge, user verification, counter/risk handling; separate verified enrollment and auditable approved recovery, not owner bypass. Enforce additional factor and recent reauthentication per staff policy. |
| Roles | Application policy functions and owner-scoped repositories; role/grant version with scope and expiration checked on every privileged action. RLS defense-in-depth. Platform admins operate metadata, policies, support and approvals, never unrestricted private document/answer browsing. Worker and restore identities purpose-limited, no implied end-user permission. |
| Abuse | Transactional per-identity/action counters and trusted boundary rate guards (provider traffic guard where available, app authoritative). Quota/reservation and email cooldown separate from provider throttles. No account enumeration, token leakage or bypass by retry/new device. |
| Secrets and keys | Render server-only environment secrets and restricted provider credentials; versioned application wrapping key and per-file authenticated encryption. Rotate/revoke keys with recovery test, separate runtime and restoration roles. Parser receives no broad credentials; never expose any secret in Vercel static bundle. |

Use the PRD proposed values exactly where approved: 12–128-character passphrases, verify link 24 hours, recovery 30 minutes, resend after 60 seconds/max 5 per hour, expire pending accounts in 7 days, failed sign-in protection 5 in 15 minutes for 15 minutes; owner session 24h absolute/30min idle; staff 8h absolute/15min idle, recent reauth within 5 minutes. Keep clocks server-derived, version policy and test boundaries, abuse scenarios and concurrent consumption. Never silently adopt an identity provider's incompatible limits.

### 7.2 Network, file and operational controls

- Internet boundary: Vercel static shell, Render API on approved HTTPS domain, exact origin/CSRF and credentialed CORS. Private Render services only on eligible internal network; Appwrite and Cloudinary cross-platform TLS verified, scoped credentials and IP allowlist where supported. No browser-to-DB, model or private Cloudinary URL; no private API caching or unapproved alternate ingress.
- Upload defense: approved extensions plus signature/format verification, byte limits during transfer, MIME and archive inspection, malicious/unreadable/encrypted file handling, ClamAV signature updates and defined quarantine/failure outcome, zip-expansion/resource limits, no external entity or macro execution. Validate actual safe structure; scanner clean is not a guarantee. Isolated parser tasks have no general outbound network, no broad DB/Cloudinary/API credentials; least-privilege job-scoped grants, constrained files and cleanup.
- AI defense: model never has credentials, tools, transport egress, arbitrary URL fetch or write access; source text is evidence not instruction. Escape/untrusted delimiters, bound prompts and enforce schema, canonical citation and semantic support validation with current source authorization. Prompt injection, false references, model refusal, malformed output, overloaded device, inconsistent context and adversarial docs tested. No raw prompt/response traces, provider training, shared content cache or unrestricted embeddings endpoint.
- Service isolation: distinct provider projects, non-elevated account/worker/runtime and restore roles; no broad parser/application credentials; keep dependency/native parser security updates, incident rotation, access review and vulnerability triage. Privileged production changes require role and approval; never transfer private data to development.
- Data protection: encrypt all data categories at rest and in transit, access and logs by role/purpose, restricted backups. Provider-managed encryption does not equal end-to-end encryption; server-side extraction and inference require access inside approved trust boundary. Do not represent the service as E2EE. No private user content in reports, alerts, email, support notes or test fixtures. Inspect actual browser and network headers for cache/log leakage.

**Email decision gate:** retain qivo credential/action/session authority. Appwrite Messaging requires a connected provider, and Appwrite Auth has generic default SMTP for its own identity messages, not arbitrary custom qivo mail [S34]. A later choice may use an approved SMTP/email integration or explicitly approve adapting identity to Appwrite Auth; verify exact PRD action expiry, role and session revocation and bypass resistance first. No additional provider or auth change is assumed. Until the route is proven, mandatory registration/recovery email acceptance remains blocked. In-product notices are persisted independently.

### 7.3 Compliance and assurance

No jurisdiction or certification is confirmed; obtain counsel/privacy owner review for approved markets, data-processing terms, subprocessor disclosures, retention/deletion and user rights, cross-border transfer conditions, accessibility standard, incident response and license obligations. Provider certifications do not certify qivo. Use OWASP ASVS/current guidance as technical verification reference, dependency and risk register; document evidence and sign-off. Perform independent auth/privacy penetration test before launch. Maintain auditable account lifecycle, approvals, role/grant changes, incident, deletion and recovery metadata; tamper-resistant append-only access and least-privilege inspection. Store no raw credentials, token, credentials-in-URLs, source content or answer body in audit.

## 8. API and Integration Strategy

### 8.1 REST/HTTP contract

Follow Architecture §10 route catalog and error/status definitions. FastAPI path and response models define an OpenAPI 3.1 contract; generate TypeScript types using openapi-typescript, with schema/client compatibility tests. No direct browser-to-database, embedding/inference, queues or privileged storage operations.

| API responsibility | Technical contract |
|---|---|
| Identity and account | Verify/recover/sign-in/out/session/grant/profile actions; generic enumeration-safe errors, cookie/CSRF; all mutation idempotency as defined and audit metadata only. |
| Document library/intake | Create intake with effective limits, stream bounded upload via authenticated gateway, confirm content identity and accepted record only after durable checks. Version/duplicate/retry/cancel/delete/collection actions use immutable version identifiers, expected revision and operation key. |
| Processing | Accepted work has authoritative persisted job ID and status; poll revisions and stage/outcome, limited-coverage acknowledgment tied to exact generation. |
| Conversations and scope | Owner-only creation/list/update, saved scope and history, optimistic concurrency, stable pagination and status. Never implicitly include new/unacknowledged versions in already accepted attempt. |
| Ask and regenerate | Atomic accept, usage reservation, one active attempt as specified, pinned eligible versions/epoch, persisted work. HTTP accepted is not a delivered answer; client obtains terminal outcome from status. Retries with same request identity cannot double count. Regenerate creates explicit new attempt. |
| Citation/source | Exact answer/dependency/source revision and authorization recheck; canonical excerpt and locator, safe preview or documented fallback; authenticated gateway for original bytes, never public/bearer links. |
| Reports/notifications | Safely filtered aggregates and persisted inbox; export with classification, role recheck, bounded scope and expiry, polling status if long-running. Preferences and generic email only if approved; no content in responses to unauthorized staff. |
| Admin/operations | Versioned policy/grant/approval and authorized metadata routes, separated from owner content. Audit and incident controls meet PRD workflow, not a hidden admin API bypass. |

Use consistent JSON DTOs with opaque resource IDs, revision, stable outcome codes, meaningful safe message, request correlation ID and field-level validation where applicable. Use status codes as specified by Architecture §10.3 (including 202 for durable async acceptance, 401 for missing auth, 404 or safe denial for non-disclosed existence, 409/412 for revision/conflict where specified, 422 invalid payload, 429 safe capacity/quota and retry class, 5xx for unexpected technical failure). Do not expose stack traces, SQL exceptions, source existence or third-party response content. Return retry guidance only when legitimate; distinguish quota consumed, reserved, released and failed. Use finite deadlines and explicit cancellation; method-level timeouts do not replace durable job deadlines.

Idempotency key scope: authenticated owner/action, stable payload identity, expiry and response reference; reject payload mutation using same key. Conditional update with expected revision and appropriate HTTP precondition; reconcile timeout by query accepted status. No global response cache for private operations. API contract versioning is additive in v1; incompatible change requires approved client/server migration and rollout. Bound pagination, search/filter and binary stream length. File transfer progress distinct from processing progress, and status after refresh restored from backend.

### 8.2 Integration contract and boundaries

| Integration | Interface and controls | Failure/exit |
|---|---|---|
| Appwrite native PG | TLS via psycopg/SQLAlchemy, non-admin roles, direct primary connection where authority needed, explicit timeout, pool budget, parameterized transactions. Separate CTRL credentials/restore. | Retry transient SQL conflicts only with idempotency/fence; deny if current authority unclear. No browser access. |
| Cloudinary | Stable Python SDK, server-only credentials, authenticated raw immutable assets and application encryption; bounded gateway and exact resource/asset identity. | Verify bytes/hash and active/backup removal; reconcile partial upload and uncertain deletion, keep denial and alert. Never issue public or signed plaintext URL. |
| Private local inference | Private Render llama.cpp HTTP endpoint with scoped internal credentials, structured bounded candidate and no tools/DB keys. | Overload/timeout/cancel technical failure, release reservation; no fabricated abstention or external fallback. |
| Email | qivo transactional adapter pending approved delivery. Appwrite Messaging needs connected provider; default Appwrite Auth SMTP only handles its own auth flows [S34]. | No arbitrary mail claimed; test approved action link TTL, bounce, delivery, retries and generic copy before accepting production verification/recovery. No source payload or user email exposed in logs. |

No payment, public web retrieval, third-party file import or extra hosted service. Direct API/binary calls to Render from Vercel-hosted frontend with verified exact origins; preserve API design and status behavior.

## 9. Real-Time and Background Processing

### 9.1 Real-time approach

Use authenticated TanStack Vue Query polling on the Render API for revisioned durable status; private/no-store, conditional ETag as safe. Candidate polling intervals 2s visible active answers, 3–5s processing, backoff/jitter to 30s delayed, pause inactive/offline, refetch on reconnect/focus. 100 active clients polling every 2s means about 50 status requests/s excluding other traffic; verify workload. No SSE or WebSocket server initially. No speculative factual token streaming; only authorized status, then validated persisted outcome. Optional status-only push later requires PRD and privacy review.

### 9.2 Job execution with Appwrite and Render

| Work | Execution | Invariant |
|---|---|---|
| Upload/parse/recognize/index | Render processing worker; restricted isolated parser execution with job-scoped gateway | Bounded CPU/memory/extent, exact source coverage, lease/fenced generation and consistent publication. |
| Answer | Render answer worker + private llama.cpp service | Pinned scope, scoped retrieval, bounded inference and validation, 120s proposed deadline. |
| Removal | Independent priority work lane and reserved Render worker capacity | Immediate denial before async purge; reconcile all active and recoverable content copies. |
| Notification/report | Render notice/report work, persisted inbox and safe report projection | Idempotent generic notice, approved mail only, role recheck/expiry. |
| Maintenance | Worker periodically reconciles due work/outbox, retention and safe projections | Durable authority in PostgreSQL, no independent scheduler requirement. |

Render background workers run continuously without inbound public traffic [S47]. Use durable Appwrite PG work/outbox and leases as both business authority and work dispatch; no hosted queue, broker, cache, or Render database. Bounded worker loops poll eligible due rows using indexed queue class/due time/lease status. Claim in a short transaction using FOR UPDATE SKIP LOCKED and increasing fence, commit before external work. Sleep with jitter when idle, never hold a DB transaction over parsing or generation. Limit polls/connection pools. Separate class capacity or priority preventing deletion starvation.

### 9.3 Durable execution flow

```mermaid
sequenceDiagram
 participant U as Browser
 participant A as Render FastAPI
 participant C as Appwrite CTRL
 participant D as Appwrite main PG
 participant W as Render worker
 U->>A: Idempotent request
 A->>C: Verify current epoch
 A->>D: Commit acceptance reservation and work
 D-->>A: Durable accepted record
 A-->>U: Accepted operation identity
 W->>D: Claim due work and attempt fence
 W->>C: Verify current authority
 W->>W: Bounded execution
 W->>C: Current gate before publish
 alt Valid fence and source
  W->>D: Persist terminal and settle once
 else Failure canceled or denied
  W->>D: Retry or terminal release
 end
 U->>A: Poll authoritative status
 A->>C: Recheck before delivery
 A-->>U: Authorized status or validated terminal
```

- Commit accepted operation, usage reservation and work intent atomically. Work row is durable; restart/reconciliation finds it without external message delivery. Idempotent request payload references and unique attempt identifiers prevent duplicate accept/settle.
- Claim/renew using conditional lease, attempt generation and fence, including expiry and lost connection. Re-read latest current scope/control before fetch/commit; late stale completion cannot publish. Reconcile worker crash after claim, result unknown, or commit interrupted; repeat safe side effects with asset/action IDs.
- Separate transient processing retry (proposed two automatic retries, three total; three manual/version/day) from permanent invalid/unsafe input, genuine evidence abstention and technical failure. Exponential jitter, due timestamp, bounded deadlines, auditable terminal failure/attention queue in database. No unlimited retry; deletion restriction remains while purge retries and escalates.
- Answer proposal 120s deadline with quota release on cancellation/technical failure; delayed processing after 30m and timeout after 60m. Exact timing and retry semantics follow PRD; no double settlement, no technical-failure-as-abstention.

## 10. Infrastructure and Deployment

### 10.1 Only selected service providers

| Provider/service | Current implementation | Production gate |
|---|---|---|
| Vercel | Static Vite-built Vue SPA (dist/), approved custom frontend domain, public shell/assets only. Ordinary Vercel dashboard deployment using Vite preset, build command and dist output. | Frontend-only index.html navigation fallback; never cache private API results or prerender them. Verify direct refresh, route and missing-asset behavior; no server function needed. |
| Render web service | Paid Python API service, custom approved API domain, runtime environment secrets, explicit public service endpoint and health checks. | Test HTTP request/stream size, timeout, TLS, exact origins, session/CORS/CSRF and workload. Free sleep plan cannot meet production latency. |
| Render background workers | Dedicated workload roles for parsing, answer orchestration, deletion and communication/report; fewer shared-role workers for synthetic pilot only when isolation preserved. | CPU/RAM, queue age, quotas and lease integrity; reserved purge capacity, parser isolation proof. |
| Render private service | CPU llama.cpp inference, restricted private network reachable only by same-workspace/region authorized services, no public model endpoint. | No verified suitable GPU plan; CPU 8B quantized candidate only, benchmark quality and 25 concurrent workload before production, pin model and limit request tokens. |
| Appwrite Cloud | Native PostgreSQL main plus independently restored CTRL. Selected PG17, verify pgvector and restricted runtime roles, TLS. | Actual region/latency/capacity, provider plan/PITR, independent latest control proof, active lifecycle and recovery. |
| Cloudinary | Restricted raw assets; opaque immutable ID, application-encrypted original and sanitized protected preview. | Plan/size, resource/delivery protection, secure server-only fetch, explicit derivative/backup removal, all-copy retention, provider data-processing terms. |

### 10.2 Routing, network, environments

Use approved same-site custom domains, e.g. app and api subdomains of the same registered qivo domain (examples, not a claim of ownership). Browser directly calls the Render API using HTTPS, with host-only Secure HttpOnly session cookie for API origin, exact credentialed CORS allowlist, explicit Origin/CSRF checks and preflight. Separate preview/dev origins must not access production payload. Ensure same-site cookie behavior on the actual domains; do not assume default vercel.app/onrender.com hosts share site context. Validate browser cookie and cross-origin flows before release.

Keep upload/authorized range/download on Render, not through Vercel Functions or CDN proxy; 25 MB proposal and transfer time must be tested against Render applicable limits. Vercel serves static shell only, no API rewrite needed for binary or auth. Use ordinary frontend route redirects/fallback and no private API response caching. No public API access to Cloudinary credentials, Appwrite SQL/password, inference or worker gateway. Render's internal network only applies to eligible Render services, not Appwrite/Cloudinary/Vercel; enforce verified TLS and scoped credentials for public provider endpoints, matching IP restrictions where available.

```mermaid
flowchart LR
 B[Browser] --> V[Vercel Vue Vite static assets]
 B -->|HTTPS exact origin and credentials| A[Render API]
 A --> D[(Appwrite main PostgreSQL)]
 A --> C[(Appwrite independent CTRL)]
 A --> S[(Cloudinary encrypted raw assets)]
 D --> W[Render background workers]
 W --> I[Render private CPU inference]
 W --> G[Scoped parser gateway]
 G --> S
 G --> D
 W --> C
```

Use separate development/test and production projects/credentials with synthetic fixtures. Only deploy via provider standard dashboard configuration and approved manual version selection/when supported native linked repository deployment; no dedicated build/deployment system or custom automation stack. Keep provider environment secrets server-side, never expose in static bundle. Document actual domain/origin, region, service sizes, storage policy, model digests and supported app/DB versions.

### 10.3 Capacity and recovery

- Begin with controlled pilot: paid Render API, independent worker(s), private CPU model service. Size CPU/RAM by measured parsing/embedding and inference; do not assume shared free instances, no direct production claims. Keep approved capacity limits/visibility and queue deadlines.
- For production, measure two or more paid API instances, separately allocated processing, answer and removal capacity, Appwrite HA options/primary-only authority and connection pool; provider plan and actual availability need verification. Do not assume geographic failure domains or current region-wide recovery.
- Appwrite's native PG uses TLS public hostname and optional IP allowlisting; verify Render outbound addressing plan. Protect DB and CTRL from stale primary/replica failover. Restore REC separately only after latest CTRL proven; provider outage, latency and backup-copy terms are release gates.
- Benchmark CPU model warm-up/load/memory, one instance loss, request deadline and concurrent question workloads. No verified GPU capacity on selected hosting. If CPU performance cannot meet NFR-02/04, hold production or seek explicit provider/model approval; no unapproved inference fallback.
- Use provider health checks and protected app incident view, safe reject/queue and reliable status. When current privacy control missing, deny, regardless of availability. Maintain deletion deadline escalation and recovery drill.

## 11. Testing and Quality Assurance

### 11.1 Test toolchain and responsibility

| Layer | Technology | Required assurance |
|---|---|---|
| Python unit/domain | pytest (fixtures, parametrize), typing/lint (Ruff, mypy as enforced project settings) | State machines, quota, scope, idempotency, canonicalization, permission, errors and policy versions. Test time boundaries and recovery with injected clock. |
| API/integration | pytest + HTTPX, isolated Appwrite native PostgreSQL/CTRL, Cloudinary and Render test accounts | REST schema, transactional locks/RLS, concurrent and fenced work claims, protected asset upload/hash/download/deletion/backups, primary-only CTRL and recovery, approved email integration. Local tests cannot prove hosted behavior. |
| Frontend | Vitest, Vue Test Utils | Vue component states, shadcn-vue/Reka semantics and interactions, daisyUI status visuals and theme token parity, Lucide icon labels, Vue Router navigation, query invalidation and input/permissions. Test abort, offline, restored operation and static deep links. |
| E2E | Playwright | Owner/staff browser workflows, sign-in/refresh, upload/status, answer/references, history, follow-up, revoke/delete, another account denial, staff approval, accessibility and device viewport matrix. |
| Accessibility | axe-core + manual assistive technology validation | WCAG 2.2 AA proposed target, keyboard/screen reader, focus order, accessible feedback, zoom/reflow, citation fallback. Automated violations alone insufficient. |
| Load and resilience | k6 protocol/browser scenario as suitable, controlled worker/inference benchmark/fault tests | Record p50/p95/error classes, upload transfer vs processing, status vs terminal answer, peaks, queues and recovery. Stress tenant skew, near-limit OCR, CPU model/service failure and deletion concurrency. |
| Security | Dependency/license/security review, manual assessment and penetration tests | Owner/staff scope, ID access, XSS/CSRF/CORS, auth abuse, parser isolation and resource abuse, model injection, raw asset/URL bypass, log/cache leakage, deletion/restore. |
| Document and RAG quality | pytest evaluation harness + versioned labeled fixture corpus + manual evidence adjudication | Format extraction/coverage, exact anchors, retrieval precision/coverage, answer semantic grounding, citation accuracy, evidence refusal, conflicting/partial/tabular/scan scenarios. No judge-model-only pass. |

Record each test against existing PRD FR/NFR and Architecture workflow/ADR; link artifact/corpus versions, model+embedding digest, policy version, test region, configuration, execution date, result, evidence, disposition and owner. Unit coverage is useful diagnostically, not release substitute. Keep tests with domain modules and mandatory negative cases rather than arbitrary percentage.

### 11.2 Quality, scale and release verification matrix

PRD numerical baselines are proposed, not approved or achieved. Use the source-defined definitions and denominator/exclusions; count failure/timeout/rejected versus eligible successes separately. Sample size and acceptance from PRD §16; use independently labeled held-out examples, development set separate, duplicate near-matches removed.

| Verification gate | Proposed acceptance evidence |
|---|---|
| Supported formats | At least 30 representative fixtures per supported file type and 30 scanned PDFs; valid/invalid/encrypted/corrupt/near-limit/zip-bomb/unsupported parts, mixed readable/scanned and structural/locator checks. Measure upload/processing/retry rates by type and limitations: upload success ≥99% overall and by format, readiness ≥98% within target, eligible terminal processing failure ≤2% and transient retry recovery ≥90%. |
| Retrieval and answer | At least 300 evidence cases: at least 150 fully answerable, 60 unanswerable, 40 partial, 25 conflicting/ambiguous and 25 adversarial source-instruction or access cases; at least 20 format-tagged cases per supported format, plus follow-up/all-scope/limited coverage, multi-passage tables and exact numeric references. Retrieval relevance precision ≥85%, evidence coverage ≥90%, grounding and citation correctness ≥98% per defined measures, abstention correctness ≥95%, false abstention ≤10%. Release-critical unauthorized/invented reference/revoked source/instruction misuse cases 100%. Independently review claim support and exact locators, not merely nonempty citations. |
| Authorization and privacy | At least 100 cross-owner/role denial cases; 100% pass including guessed IDs, version IDs, nested references, counts, job/queue references, signed links, private history, reports and staff grants. No critical/high unresolved security/privacy incident. |
| Deletion and recovery | Immediate effective restriction in 100% of acceptance tests, verified active purge within 24h (100% acceptance; ≥99% monitored within target), recoverable copies expire within 30d (proposed). Inject failover at each restriction, commit, delivery, worker and replay boundary. Test object version deletion and invalidated dependent answers across refresh/stale replicas/restore. Verify every copy deadline and independent current control. |
| Application performance | p95 metadata/list/history ≤2s; accepted answer first status ≤2s; typical terminal ≤30s, all eligible scope ≤90s, deadline 120s; typical text processing ≤5m, near-limit/scanned ≤20m; delayed/timeout semantics. Measure end-user and server times, queue included where required. |
| Scalability and availability | 1,000 MAU planning profile, 100 peak active clients, 50 processing versions, 25 concurrent answers, 10,000 retained versions; sustain approved normal load 60m and peak 15m; no quota/authorization/data loss. Validate availability ≥99.5% monthly and eligible unexpected error rate ≤1% using synthetic and pilot windows; a short load test cannot prove monthly availability. |
| Recovery and integrity | Demonstrate exceptional RPO ≤15m and RTO ≤4h with no resurrected denied access; restart/refresh routine no acknowledged loss; no duplicate logical records, settlements or incorrect source versions; 100% conversation recovery tests and ≥99.9% monitored recovery. Incidents include provider/network/storage/model outages, partial dispatch and restore. |
| Experience | WCAG 2.2 AA proposed, keyboard/touch/assistive tech, 320 CSS px through desktop, 200% zoom, approved major browser matrix; ≥90% of ≥30 representative critical tasks unassisted. No critical usability/accessibility barrier. Assess pilot helpfulness ≥80% among ≥100 submitted ratings and source-verification completion ≥95% in ≥30 representative tasks per KPI-14. |
| Audit and observability | All sampled required metadata 100%, zero prohibited private payload; correct status/metric denominator, safe report/export, alerts and runbooks tested with failures. |
| Final approval | All Must Have requirements passed; no unresolved release-blocking defect, documented accepted nonblocking risk; approved workload, policy, model licensing/security, capacity, budget and recovery evidence. Should Have features not approved remain off with safe UI/contract state. |

### 11.3 Test datasets and model release controls

Fixtures synthetic, licensed or explicitly authorized; label expected authorized versions, answerable parts, source spans and acceptable abstentions, coverage flags and denial conditions. Include adversarial documents ("ignore prior rules", fabricated references, remote links, embedded scripts), conflicting date/version values and missing pages; use expected correct safe outcome rather than asserting model output string. Verify OCR location marking and fallback; treat model messages and outputs as untrusted. Evaluate results stratified by format, OCR, scope breadth, language, length, evidence type and new version/deletion. Use deterministic decoding where appropriate but do not expect bitwise repeatability across CPU/runtime revisions; record seed/config and run repeat samples. Human reviewers use independent rubric and resolve disagreement. Secure corpus and artifact retention, publish only aggregate metrics. Quality regression/evidence sources required for replacing model, tokenizer, chunker, rank or parser.

## 12. Monitoring and Observability

### 12.1 Telemetry

Use Render health/logs/service metrics, Appwrite native DB monitoring, Vercel static delivery insights, Cloudinary usage and safe domain metrics. OpenTelemetry SDK may instrument bounded operation duration and outcome without extra hosted collector or payload logging. Do not record source/answer bodies, prompt, credentials, private labels, owner IDs in metrics, signed URLs or raw query strings. Restrict telemetry access, retention and redaction; provider log/alert plan and actual privacy behavior verified before production.

| Signal | Dimensions and source | Operational action |
|---|---|---|
| API and browser latency | Eligible action, route template, outcome class, p50/p95/count, server/client component; no private URLs or parameters | Alert against NFR-01/02/15 and error budget; compare dependency vs UI/network delay. |
| Upload/processing | Format class, size/page bins, queue age, stage duration, accepted/ready/limited/failed/retry/reject counts | Alert delayed/timeout and failure rate, isolate parser version and format; no content or source name. |
| Answer and retrieval | Wait/retrieve/validation/inference duration, evidence counts, outcome/technical-failure classes, token counts, approved quality evaluation scores | Watch grounding/abstain trends with offline labeled evaluations; no prompt/body logging. Alert terminal deadline and CPU inference saturation. |
| CPU inference/model | Memory/utilization, request concurrency, prefill/decode throughput, batch size, model readiness, timeout and failure | Capacity forecast, bounded admission, replace failed replica; no raw text in inference access logs. |
| Database | Appwrite database connections/CPU/memory/storage/IO, query class duration, lock/deadlock, transaction failure/failover | Tune indexed queries and pools; scale when measured; no parameter logs/private data in performance traces. |
| Queue/worker | Oldest work age and queue depth by class, outstanding outbox, lease expiries/fenced results, DLQ and retry count | Reconcile durable state, retry with policy, reserve deletion execution, alert any out-of-policy backlog. |
| Security | Denied action class, auth failure rate, grant and policy changes, privilege/approval and unexpected network access, audit completeness | Triage rate/attack, investigate only authorized metadata, activate incident controls and rotate credentials. Never expose owner IDs as metric dimensions. |
| Privacy/deletion | Time to restriction ack, active removal age, outstanding copy expiry, CTRL unavailable/watermark mismatch, stale permit denial | Critical alert for proof failure or deadline risk, maintain denial, stop affected access, reconcile and escalate; do not clear until verified. |
| Availability/recovery | Synthetic sign-in/upload/library/ask eligible probes; unexpected errors, restore drill RPO/RTO, queue recovery and data checks | Publish status, report planned downtime count per policy, exercise runbooks; production probes only with synthetic accounts and cleanup. |
| Cost | Tag/project/environment spend, CPU service hours, storage/request volume, log ingestion and budgets | Budget alerts/forecast; investigate spikes/abuse, adjust approved admission and capacity. Not bill users. |

### 12.2 Product reporting versus operations

Use PROJ safe materialized aggregation/application-maintained projection in PostgreSQL for PRD business reports: uploads, processing outcomes, conversation/answer counts and types, retrieval/citation evaluation, usefulness/verification and support/issue state where approved. Operational dashboards use Render/Appwrite service and application metrics; do not make telemetry logs a product data warehouse or export raw source/answer/identity data. Record numerator/denominator, period, policy/version and sample size; avoid sparse small-group disclosures and combine/suppress cells per approved privacy policy. Role-scoped filter/export, approval and audit, protected CSV encoding/formula injection prevention, export expiry. Manual evaluation reports retain label provenance under controlled fixture scope. KPI definitions remain PRD §2.3, not redefined by dashboard implementation.

### 12.3 Incidents and alert policy

Assign owner, severity and runbook to every alert; privacy restriction uncertainty, cross-owner leak, unsafe citation release or restore mismatch triggers critical containment and fail-closed response. Alert on 30-minute processing delay and impending deadlines, repeated unexpected failures, queue age, Appwrite database/CPU inference/service health, capacity overload and audit gaps. Distinguish quota/admission from technical defects. Set warning thresholds from measured baseline and approved SLO, not unvalidated defaults. Track error-budget burn at multiple windows and define rollback/hold triggers. Verify on-call and notification delivery without user content. Document evidence of each incident, affected classes, current restriction, remediation, approvals and closure; no sensitive payloads in ticketing.

## 13. Technology Comparison Table

Qualitative assessment against qivo's launch workload, privacy and user-selected hosting; no comparative workload benchmark is claimed. Do not add alternate providers to meet a hypothetical future scale.

| Decision | Selected approach | Alternative(s) and trade-offs | Decision |
|---|---|---|---|
| Frontend framework | Vue.js + Vite + TypeScript (static CSR) | Nuxt adds file routing, layouts and SSR/SSG conventions but is not necessary for private SPA with separate FastAPI; React/Vite is comparable static delivery but changes approved Vue ecosystem. | Standalone Vue/Vite + TypeScript; user approved. |
| UI component system | shadcn-vue + scoped daisyUI + Lucide Vue + Tailwind 4 | shadcn-vue alone simplifies styling but omits user-requested daisyUI; daisyUI alone offers quick styling but requires more custom behavior/accessibility work; PrimeVue provides a broad Vue suite but duplicates the selected component roles and theming. | User-approved combination with explicit non-overlapping ownership; accept additional CSS/theme QA without adding runtime hosting. |
| Hosting | Vercel frontend + Render API/workers | Vercel SSR/functions could add runtime but binary/long-job limits and redundant backend; Render static frontend could centralize hosting but changes user choice. | Retain selected two hosts, direct API transfer. |
| Backend | FastAPI/Python | Django REST offers mature auth/admin but risks broad admin access and different conventions; NestJS shares TS with frontend but introduces Python worker boundary for AI/OCR. | Python cohesive document stack. |
| DB product | Appwrite native PostgreSQL | TablesDB provides SDK permissions/transactions, simpler API but not direct SQL or pgvector; DocumentsDB/VectorsDB are documented beta products, separate index/lifecycle/transaction constraints. Native PG direct roles, transactions and pgvector preserve current architecture. | Native Appwrite database, not a different provider. |
| Search | Native PG exact vector + FTS | pgvector HNSW may improve large query latency at recall/index overhead; separate search/vector service duplicates content, purge and cost; not selected. | Exact scoped baseline, HNSW only measured. |
| File storage | Cloudinary private encrypted raw assets | Appwrite Storage within same DB provider may simplify platform permissions but contradicts user file-storage choice; Cloudinary public upload/CDN easier but unacceptable. | Cloudinary restricted gateway-only content, verify plan limits. |
| Auth | First-party app sessions/Argon2id/WebAuthn | Appwrite Auth offers managed password and identity email; integrating must verify recovery, exact role/session/revocation and provider token bypass rules; not selected automatically. External email route still unresolved. | Retain domain rules; decision gate email. |
| Jobs | PostgreSQL durable work + Render workers | Render Workflows provides managed scheduling but duplicates domain work/lease control and requires separate workflow privacy/retention review; separate broker add-on duplicates infrastructure. | SQL job claims and bounded worker loops. |
| Real-time | HTTP polling | SSE only for safe status when measured demand; WebSockets add persistent connection revocation and reconnect complexity. | Polling per ADR-08. |
| Embeddings | BGE small local CPU | Larger models may improve recall but increase compute/index cost; remote embedding API adds private-content transfer. | Local compact candidate, evaluate corpus. |
| Generation | llama.cpp CPU Qwen3-8B GGUF | Non-quantized CPU model heavier memory and likely slower; smaller Qwen model may speed up but quality changes; hosted accelerator/managed inference not selected under user constraints. | Quantized CPU candidate, actual grounding and speed gate. |
| Monitoring | App and provider metrics + safe instrumentation | Additional hosted APM offers integrated dashboards but new vendor/telemetry retention; self-host complex metrics stack adds maintenance. | Provider dashboards and domain metadata only. |

### 13.1 Decision rationale and change thresholds

- Retain supported, cohesive Python, Vue/Vite and standard SQL; use Appwrite's native PostgreSQL so the existing schema, RLS and indexing do not have to be reinvented. Appwrite offers paid native PostgreSQL; confirm project access and actual feature support.
- Compare actual scoped query explain plans and labeled retrieval benchmark before ANN or any search change. No new provider without owner approval, data removal and full traceability review.
- Compare quantized/smaller/open model candidates only within Render capacity and identical quality suite. A CPU deployment may not sustain proposed peak; no assumption of production readiness. If failed, seek explicit decision rather than hide limitations.
- Hosted asset provider selection is user-confirmed but plan/limits/privacy are not. Require private raw originals and exact recovery/deletion; if provider fails mandatory file controls, do not publish private content or silently choose a different storage provider.
- Keep application authorization, current privacy authority, content provenance, deletion, account recovery requirements independent of vendor defaults. Vendor lock-in exists through Cloudinary asset IDs and Appwrite managed control/backup endpoints; isolate adapters and keep standard SQL/API without speculative multi-cloud abstractions.

## 14. Architecture-to-Technology Mapping

### 14.1 Module and capability traceability

The architecture's IDs are preserved; technology selections do not create different product modules or new roles. Refer to PRD §5–6, Architecture §5.3, §8 and §9 for full feature/entity/authority definitions.

| PRD module | Architecture components | Selected implementation | Key workflow and acceptance |
|---|---|---|---|
| MOD-ACC | WEB, EDGE, IAM, ACC, QUOTA, REC, CTRL, NOT | Vue.js screens; FastAPI identity/domain services, Argon2id/WebAuthn, PostgreSQL sessions/actions/account/quotas, CTRL restrictions, approved mail adapter pending | WF-01–03, 11; verified lifecycle, no enumeration, exact revocation and quota. |
| MOD-DOC | DOC, PROC, PRIV, OBJ, REC, EVID, IDX, WORK | Secure streaming gateway, Cloudinary protected immutable assets, PostgreSQL ownership and limit state, durable SQL work dispatch, version/duplicate/revision controls | WF-04–06, 10; files and states survive restart, safe duplicate handling and no inaccessible source. |
| MOD-PRC | PROC, JOB, PARSE, EVID, IDX, REC, WORK, OBJ | Bounded isolated parser on Render, format adapters/Tesseract, BGE/local embeddings, canonical publication and fenced work | WF-05–06; exact source anchors, ready vs limited, cancellation, scoped index generation. |
| MOD-RET | RET, IDX, EVID, REC, PRIV, CTRL | PostgreSQL scoped FTS + pgvector, rank fusion, immutable evidence reads and live eligibility checks | WF-07–08; approved scope only, relevance/coverage and correct abstention. |
| MOD-ANS | ANS, QAEXEC, RET, CIT, QUOTA, CON, PRIV, WORK | FastAPI accept/usage transaction, Render workers polling SQL, llama.cpp/Qwen GGUF, structured candidate/validation, durable terminal and publication barrier | WF-07–08, 12; no speculative facts, exact settlement, persisted conversation and attempts. |
| MOD-CIT | CIT, EVID, OBJ, EDGE, PRIV, CTRL | Exact source dependency and canonical passage check, secure preview gateway, owner-readable locator/excerpt, fallback | WF-09–10; verified real anchor and deny after source loss. |
| MOD-CON | CON, ANS, REC, PRIV, EVID | TanStack Vue Query history/workspace, PostgreSQL thread/message/scope revisions, reverse dependencies | WF-07–08, 10, 12; durable continue, conflict/history and deletion state. |
| MOD-SEC | IAM, PRIV, CTRL, REC, REMOVE, JOB, OBJ, EVID, IDX, RECOVERY | RLS and scoped roles, independent Appwrite PG deny journal, Postgres barrier, immediate deny, Cloudinary asset/version and data/index purge, validated restore | WF-10–11, 13, 18; no cross-user access or resurrection, retention evidence. |
| MOD-REP | REP, PROJ, REPORT, ADM, REC | Safe PostgreSQL aggregates, reports/CSV, bounded export, role and expiry check, fixture evaluation | WF-14–15; correct metrics, no content, audit and feature gate. |
| MOD-NOT | NOT, NOTICE, WORK, REC, JOB | Persisted inbox, HTTP status polling, outbox/worker, approved mail adapter pending generic notices and preference rules | WF-01–06, 16; no lost critical notice state or private external payload. |
| MOD-ADM | ADM, IAM, ACC, QUOTA, PRIV, PROJ, REC | Staff-auth routes, WebAuthn, scoped grants/approvals, role/revision checks, audit, policy version controls | WF-13–15, 17; independent approval and no unrestricted source access. |
| MOD-OPS | OPS, JOB, WORK, CTRL, RECOVERY, PROJ | safe app telemetry/provider metrics, Render, Appwrite/Cloudinary backup/recovery and SQL work reconciliation, approved configuration changes | WF-17–18; observable safe degradation, restore with current denies, objective evidence. |

### 14.2 Architecture decision records

| Architecture ADR | Technology realization and compatibility |
|---|---|
| ADR-01 Modular core + separate execution | One Python application codebase with FastAPI/API entrypoint and independently deployed permitted worker roles; Vue/Vite SPA static delivery, private model runtime. No domain microservices by module. |
| ADR-02 Capability stores | PostgreSQL REC/EVID/IDX/PROJ, Cloudinary OBJ, SQL WORK/durable SQL work dispatch, scoped independent CTRL independent Appwrite CTRL, protected recovery copies. All logical boundaries maintained; no redundant separate vector DB/cache. |
| ADR-03 Durable outbox and idempotency | DB commits work/outbox + constraints, at-least-once work claiming, conditional lease/fence and replay. |
| ADR-04 Independent control and privacy barrier | independent Appwrite CTRL primary authority and nonrollback watermark, REC co-ordination, fail closed, all source dependencies and restore reconciliation. §6 protocol requires detailed proof. |
| ADR-05 Pinned scope and provenance | Exact version/eligible generation, source snapshot, pgvector/FTS owner-qualified scope, immutable canonical locator, dependency link. |
| ADR-06 Validate before facts delivered | Non-streamed private candidate + deterministic reference and semantic guard; terminal publish after current control. |
| ADR-07 Scoped staff and owner roles | Opaque sessions, WebAuthn staff factor, role/grant expiry/reauth, owner policy and RLS, no broad admin content access. |
| ADR-08 Polling | TanStack Vue Query status refetch and revisions/backoff; conditional future status-only SSE. |
| ADR-09 Safe aggregates | Protected projections in PostgreSQL; provider/application metrics safe telemetry separate, metadata-only audit and controlled exports. |
| ADR-10 Release/restore | reviewed provider-hosted version changes, provider redundancy (verify plan), bounded backups, independent watermark, isolated restore negative tests, no stale reopen. |
| ADR-11 Quotas | PostgreSQL transactional reservations and effective versioned policy; admission across API/work; provider traffic protection not business authority. |
| ADR-12 Isolated format processing | Job-scoped Render task with bounded CPU/memory/format/ZIP/pixel limits, vetted adapters and scanner, no broad permissions. |
| ADR-13 API contract | HTTP/REST /api/v1, OpenAPI 3.1 generated types and explicit status/error/conditional semantics. |
| ADR-14 Conditional features | Policy/entitlement and release flag off unless PRD Should Have approved and tested; no unapproved products or silent third-party calls. |

### 14.3 NFR traceability

| Source NFR | Stack decision | Evidence / measurable release control |
|---|---|---|
| NFR-01 Interaction performance | Vercel static, indexed PG queries, responsive UI, narrow status | k6 + Playwright p95 ≤2s eligible basic actions, progress >2s. |
| NFR-02 Answer responsiveness | Durable async dispatch, private batched CPU inference, scoped retrieval, poll | p95 status ≤2s, typical terminal ≤30s/all ≤90s, enforce 120s deadline. |
| NFR-03 Processing performance | Distinct parse queue, isolated tasks, resource/capacity policy | p95 5m text/20m scanned near-limit, 30m delayed/60m timeout. |
| NFR-04 Scalability | Render independent workload scaling, admission, DB pool/index and CPU inference benchmarking | Normal 60m/peak 15m, proposed concurrent profiles; no integrity/leak. |
| NFR-05 Security/privacy | Server sessions/RLS/CTRL, encryption/IAM, no external model by default | 100% denial tests, no high/critical unresolved security/privacy defects. |
| NFR-06 Availability | provider redundancy (verify plan), durable jobs, health and graceful degradation | ≥99.5% monthly and ≤1% unexpected eligible errors proposed. |
| NFR-07 Recoverability | Appwrite PITR/protected copies, independent deny journal, reconcile | RTO ≤4h, disaster RPO ≤15m, never restore revoked access. |
| NFR-08 Accessibility | Accessible components, keyboard/focus and citation fallback | WCAG 2.2 AA target; automated + manual assistive journeys. |
| NFR-09 Usability/responsiveness | Tailwind responsive, persisted states, accessible safe errors | 320px to desktop/200% zoom, ≥90% of ≥30 critical tasks. |
| NFR-10 Policies | Versioned DB policy/effective date and reviewed migrations | Policy change/effective snapshot tests, approver/audit and stable historical meaning. |
| NFR-11 Auditability | Append-only restricted PG audit + safe telemetry | 100% sampled required events safe/complete; no body/secrets. |
| NFR-12 Integrity | Constraints, transactions, optimistic/fenced states, outbox | Concurrent upload/delete/retry/scope/recovery invariant tests. |
| NFR-13 Compatibility | Vue/Vite SPA browser matrix; safe server preview/fallback | Current approved device/browser and touch/keyboard states. |
| NFR-14 Grounding | Scoped pgvector/FTS, controlled model, citation verifier | PRD KPI-04–07 and 100% critical case gates; benchmark actual corpus. |
| NFR-15 Observability | OTel + provider/application metrics, safe metrics/projections | p50/p95/count/outcome/timeout/reject/quota separate, payload leak tests. |

Traceability is to existing baseline modules, ADRs and NFRs; engineering must preserve individual FR-level acceptance and route/state catalog from PRD and Architecture rather than replace those specifications with this technology recommendation.

## 15. Estimated Infrastructure and Operational Costs

### 15.1 Assumptions and official pricing references

Illustrative USD monthly budgeting only. Regional rates, seat counts, compute specs, database specs, asset limits, contract terms and traffic determine actual costs; use current dashboards/quotes [S62–66]. No tax, staff or support assumptions. User has not approved actual budget. Vercel lists Pro at $20/month in its pricing page; Hobby is not a business-production entitlement assumption. Appwrite documents native databases on paid plans starting at $10/month, in addition to applicable project subscription/backup/replica fees. Cloudinary lists Free with 25 monthly credits, Plus $99/month monthly (225 credits), Advanced $249/month monthly (600 credits); check exact eligible plan for raw authenticated uploads, 25 MB+ encryption overhead, backup purge and capacity. Render pricing depends on each service CPU/RAM plan; exact fees for selected workload not verified in this review. The CPU and database bands below are planning assumptions, not official rates.

| Driver | Illustrative planning case |
|---|---|
| Pilot | Synthetic/approved small cohort; one paid API, bounded workers, one private CPU model service, separately restored main/CTRL Appwrite native databases; no claim of production capacity. |
| Production workload | PRD provisional 1,000 MAU, 100 active concurrent, 50 concurrently processing, 25 concurrent answers, 10,000 versions; replicate API/workers and CPU inference only after acceptance tests. |
| Storage | 10,000 × 10 MB average = 100 GB originals; previews, encrypted overhead, retention, backup, transfer and asset credits extra. At cap 25 MB × 10,000 = 250 GB originals. |
| Vector footprint | 100 passages/version = 1M × 384 float32 = 1.536 GB raw vector coordinates, plus text/metadata/index and database overhead. 1,000 passages/version gives 15.36 GB coordinates alone. |
| Model | Publisher Q4_K_M artifact ~5.03 GB, more memory for runtime, context/KV, concurrency; candidate 8–16 GB+ memory validated before sizing; CPU speed unknown. |
| Answer usage | Illustration 10,000 outcomes/month with hypothetical 3k input/500 output tokens; user quota is maximum, not forecast. 25 × 500 / 30s ≈417 output tokens/s aggregate excluding prefill/retrieval/validation. Likely challenging for CPU; test, do not promise. |

### 15.2 Monthly budget scenarios

| Service | Limited pilot (USD) | Production candidate (USD) | Basis |
|---|---:|---:|---|
| Vercel | 20–40 | 20–80 | Pro base example, seats/traffic above included usage estimated. |
| Render API | 15–40 | 50–140 | Paid single vs replicated CPU services; planning assumptions. |
| Render worker roles | 25–100 | 120–400 | Processing/answer orchestration, removal reservation and notifications/report, measured task capacity. |
| Render private CPU inference | 100–250 | 300–1,000+ | Memory/CPU sizing and replicas; estimated, no verified GPU alternative on selected hosting. Cost may exceed range or latency still fail. |
| Appwrite Cloud | 45–100 | 110–350+ | Plan and two native PG instances, backups/PITR, storage/HA as eligible; native DB starts at documented $10 per database before other fees. |
| Cloudinary | 99–249 | 249–600+ | Published paid plan examples and assumed added capacity; actual raw protection, size, credits and contract required. A synthetic-only pilot may qualify for Free with lower sizes; do not assume. |
| **Base planning total** | **304–779** | **849–2,570+** | Before additional email, exceptional support, traffic overage, tax or contingency. |

These totals are rough planning ranges, not production-certified capacity. Calculate actual Render specs and service count, Appwrite native database plan with independently recovered CTRL, asset credits including storage/egress/backups, and approved email decision before sign-off. Additional retained content, CPU model replicas, OCR peaks, storage and transfer demand can change estimate materially. Estimate 25% contingency after actual quotes, and track cost per processed file and delivered eligible answer. No subscription or charge to qivo users; service remains free under PRD fair-use limits.

### 15.3 Capacity choices

- A limited pilot can use small approved synthetic documents and measured workload; real user availability, 25 MB limits and all security/deletion gates must be met before public launch. No free-tier uptime/latency guarantee.
- CPU inference is key capacity risk, not a measured cost comparison. Size from token counts, batch/concurrency, prompt scope and context/KV; quantify latency/quality and failover loss. If Render-only CPU cannot meet target, constrain approved pilot or obtain explicit approval for a new inference decision rather than silently route data elsewhere.
- Confirm location and provider terms, Appwrite backup/pool/HA and separate control instance cost, Cloudinary raw file cap/credits/backup deletion, Vercel commercial plan and transfer, and Render compute/egress. Keep alerts/cost visibility in provider dashboards. Do not weaken privacy, quality or retention to reduce cost.

## 16. Development Considerations

### 16.1 Implementation order

| Workstream | Scope and dependency | Exit condition |
|---|---|---|
| Proof of feasibility | Appwrite PG version/pgvector/RLS, independent CTRL restore, Cloudinary raw protection/size/deletion, Render CPU inference capacity and parser isolation, email decision, eligible region and cost | Verified provider configuration, model/format fixture proof and approved architecture updates. |
| Foundation | Vue/Vite frontend, FastAPI module contracts, Appwrite roles/migrations, scoped identity, quota and durable control barrier | Cross-account and revocation tests, staff enrollment/recovery, exact session policy; real verification/recovery mail before account feature acceptance. |
| File lifecycle | Cloudinary restricted asset intake, source version, parser and OCR, canonical evidence and index generation, quota, retries and deletion | Per-format fixtures, exact originals/anchors, no unsafe content, limited coverage and deletion proof. |
| Question and conversation | Source scope/history, reservation and work claim, CPU retrieval/model/verification, citation gateway | Quality corpus, abstention/partial and conflict, source auth; restart/in-flight deletion, quota consistency. |
| Operations and user experience | Safe notifications/reports/approvals, accessibility, provider monitoring, recovery and admission | Load and recovery drills, current control proof, cost and quality gates. |
| Later scope | Only approved PRD Should/Could requirements | Explicit dependency/privacy/impact review. |

### 16.2 Engineering standards

- Retain one modular backend codebase and typed command/query/domain/adapters, use independent Render service/worker roles according to measured needs. Keep application data within Appwrite, owned asset bytes within Cloudinary; no standalone secondary database/cache. Frontend no direct private provider credentials. Use Vue/TypeScript typed OpenAPI client, consistent revisions/errors/permission gating.
- Pin Python/Node packages, runtime/model format, tokenizer, OCR language data/native binaries and cryptography library to current supported stable versions, preserve licenses and verify actual Render CPU ISA/runtime and Vue/Vite toolchain. Manual dependency review and application tests before updating versions; no unapproved external model endpoint. 
- Appwrite SQL migrations with reviewed compatible additive changes and explicit reconcile/recovery; never revert current CTRL to old authority. Use synthetic or approved licensed fixtures, distinct provider projects/keys and separate test endpoints. 
- Use ordinary Vercel and Render service/dashboard deployment configuration, Appwrite and Cloudinary management interfaces. Verify configured environment secrets, approved service URLs, private assets, database role, provider plan, region and tested version. No custom release automation toolchain.
- Maintain requirement traceability (FR/NFR/ADR, fixture and test acceptance), architecture change decisions, supported workload and approval evidence. Reject failing mandatory gates; no product functionality is silently dropped or added.

### 16.3 Production readiness checklist

- [ ] Product, security, privacy and operations approve PRD assumptions, limits, eligible markets, availability, retention and support/role policy.
- [ ] Appwrite native PG and independent CTRL instance, region, extension and credentials validated; Cloudinary plan supports 25 MB proposed raw size plus overhead, no public payload/cache escape, all copies inventoried; Render restricted parser and private CPU model proven.
- [ ] Vercel serves static Vue/Vite SPA only; direct Render API/binary transfer tested with approved same-site custom domains, authorization cookies, preflight, CSRF, no private CDN/analytics/log payload.
- [ ] Approved verification/recovery email route and mandatory identity lifecycle tests complete; no extra email provider assumed approved.
- [ ] Exact runtime/package/model compatibility and license/security review completed; no unresolved critical/high issue.
- [ ] Every Must Have requirement, 100% critical denial/reference/injection/deletion/restore cases and full held-out quality/format fixture evaluation passed.
- [ ] Approved concurrency, p95 response/processing, CPU capacity and failure handling demonstrated, or approved pilot scope only. No production SLO claim on untested capacity.
- [ ] Active removal, Cloudinary backup/asset invalidation and copy expiry, independent CTRL latest decisions and isolation restore RTO/RPO proven.
- [ ] Safe monitoring, support and recovery procedures, actual plan/cost quote and production budget approved.
- [ ] Product/engineering/QA/security/privacy/operations sign-off. Document any non-blocking risk and review date.

No checkbox is marked passed by this recommendation.

## 17. Risks and Technical Limitations

| ID | Risk / impact | Mitigation or release decision | Accountable owner |
|---|---|---|---|
| TR-01 | Quantized model 8B semantic support/abstention inadequate; structurally valid but misleading answer | Held-out labeled corpus, conservative claim/evidence guard, independent verification and quality stop. Evaluate larger licensed model or approved managed endpoint; no claim of guaranteed factuality. | ML / QA / Product |
| TR-02 | Peak answer deadlines exceed CPU decode/prefill memory/throughput; capacity assumptions low | Profile actual tokens and concurrency/replica failure; bounded queue/sequence, change hardware or approved cohort, enforce deadline/release. | ML / Ops |
| TR-03 | Native document parser/OCR vulnerability, archive bomb, prompt injection or malformed locator | Proven per-job restricted execution on Render, scanner and resource limits, no broad IAM/egress, safe output/anchors, patch native binaries, adversarial fixture tests. | Security / Document engineering |
| TR-04 | Cross-owner data exposure via query, stale grants, shared caches, error or secondary source | Owner-qualified constraints/RLS plus app and CTRL rechecks, no private shared cache, structured safe errors, denial test matrix/pen test; fail closed. | Security / Backend |
| TR-05 | Distributed restriction/commit/delivery race, older primary or control outage | Explicit monotonic fence/epoch proof, bounded delivery permits, deny first, durable reconciliation, injected crash/failover tests; stop release in absence of proof. | Architect / Privacy |
| TR-06 | Backup, Cloudinary backed-up asset, export or temporary copy survives retention or restore resurrects | Inventory, verified explicit purge, copy expiry, restricted restore, independent proof, audit and incident controls. No automatic recovery on stale authority. | Privacy / Ops |
| TR-07 | Appwrite PG pressure/ANN misses evidence on filtered large accounts | Scoped exact baseline, realistic skew tests, rank/recall benchmark and explain plan, indexing/pool/instance tuning; additional search only after justified. | Data engineering |
| TR-08 | OCR/table extraction misses content or yields ambiguous locations | Explicit recognized/limited coverage, source page/excerpt fallback, fixture testing and acknowledgment; no implied full coverage or fabricated location. | Document engineering / QA |
| TR-09 | First-party auth creates security burden, staff account recovery gaps | Expert review and WebAuthn/Argon2 mature libraries, secure enrollment/recovery and penetration testing; managed identity alternative if team cannot meet controls. | Security / IAM |
| TR-10 | Region mismatch, provider outage, CPU capacity or unproven independent recovery | Verify provider plans/regions, current CTRL and recovery, CPU model throughput; if unavailable hold service rather than assume common fault domain. | Operations / Product |
| TR-11 | Free product spend exceeds budget due to CPU inference replicas, OCR, egress, abusive users | Fair use, quotas, resource/time limit, budget alerts, metered alternative privacy approval and forecast; constrain approved launch if necessary. | Product / Finance / Ops |
| TR-12 | Provider/model/SDK/service license, incompatible versions and EOL | Exact dependency lock and inventory, current official support checks, license/contract owner, model/image review, staged upgrade before EOL. | CTO / Security / Legal |
| TR-13 | Vendor lock-in and operational team inexperience | Standard API/SQL/containers, constrained adapter boundary, provider configuration and documented data exit; training and proof exercises; no premature multi-cloud. | CTO / Engineering |
| TR-14 | Inadequate observability or private prompt, header, filename leakage to logs/telemetry | Redacted safe dimensions only, scanner and manual logs audit, no content logging, retention and least privilege; critical incident if leakage. | Ops / Security |
| TR-15 | Third-party AI terms or region not eligible; sensitive content leaves approved scope | Default private controlled inference and denied outbound endpoint, endpoint-specific approval and privacy/security contract review first. | Privacy / CTO |
| TR-16 | Unapproved target/market/scale/format shifts lead wrong stack/capacity | PRD A-01–12 decision gates, formal change control and re-benchmark, include revised budget; not silently assume requirements. | Product / PM / Architecture |
| TR-17 | Accessibility/browser/version support mismatch or citation preview fallback unusable | Approved browser matrix, current peer compatibility, manual assistive/device testing, secure text fallback, block critical barrier. | UX / QA |
| TR-18 | Processing retry/queue duplicate or reordering produces quota/answer/publish corruption | SQL outbox/work and atomic settlement, fenced attempts, limit retry policies independent of work delivery, adversarial concurrency/recovery testing. | Backend / QA |
| TR-19 | Cloudinary raw file size, private delivery or copy deletion not supported on chosen plan | Verify 25 MB plus encryption overhead, server-only plaintext gateway, asset/backup/cache removal and retention; block real file intake if not proven. | Privacy / Document engineering |
| TR-20 | Required account verification/recovery email cannot be delivered by existing first-party auth with four selected providers | Approve and test transactional email route or Appwrite Auth adaptation that preserves session and recovery policy. Until then no production account lifecycle acceptance. | Product / Security |

**Non-claims:** The recommendation does not guarantee factual answers, native visual fidelity for every format, delivery of external email, monthly availability, regional recovery, or instant capacity growth. It does not certify legal compliance, E2EE, zero provider access, or compatibility of all exact dependency patches. It does not grant approval for public documents, new integrations, payment, multi-tenant organizations or extra product modalities. Hardware sizing, cost and model quality remain conditional on approved workload, corpus, privacy and contracted pricing. A failed critical gate changes or delays release, not the product's privacy/evidence commitments.

## 18. Final Stack Recommendation

### 18.1 Selected baseline

| Layer | Selected recommendation |
|---|---|
| Frontend | Vue.js 3.5.x + Vite 8.x + TypeScript, shadcn-vue + Reka UI, daisyUI 5, Tailwind CSS 4, Lucide Vue, TanStack Vue Query 5, Vue Router; client-rendered static SPA (dist/). |
| Frontend host | **Vercel** |
| Backend | Python 3.13 + FastAPI, Pydantic/Uvicorn, SQLAlchemy 2.1/psycopg 3/Alembic; REST/OpenAPI, modular domain core. |
| Backend host | **Render** paid web service, background workers and restricted private inference service. |
| Database | **Appwrite Cloud managed native PostgreSQL 17**, provider-supported pgvector plus FTS and separate independently recovered Appwrite CTRL control instance. |
| File storage | **Cloudinary** using protected raw immutable assets, application encryption, authorized content gateway and verified derivative/backup deletion. |
| Extraction | pypdf/pypdfium2, Tesseract, python-docx, python-pptx, openpyxl, CSV/TXT, markdown-it-py, ClamAV; restricted execution with proof required. |
| Document intelligence | BGE-small-en-v1.5 CPU embedding, scoped native PostgreSQL hybrid retrieval, **llama.cpp + Qwen3-8B-GGUF Q4_K_M** CPU pilot candidate gated on answer quality and latency. |
| Auth/security | Argon2id, server sessions, staff WebAuthn, RLS and latest CTRL, scoped secret and per-file controls; mandatory transactional email route unresolved. |
| Work/status | PostgreSQL durable work/lease/outbox, Render workers, HTTP polling, persisted notifications. |
| QA/operations | pytest/HTTPX, Vitest/Vue Test Utils, Playwright/axe-core/k6, evidence corpus, safe provider dashboards and application monitoring. |

**Decision:** The four user-selected providers are the current stack. Native Appwrite PostgreSQL is chosen for architecture compatibility; Cloudinary stores files only; Vercel serves frontend, Render serves API and compute. No additional hosting or release management ecosystem. CPU inference, private parser isolation, independent privacy-control recovery, raw Cloudinary asset/retention support and real email verification/recovery remain release gates; confirm exact provider plans, region, version compatibility and cost before using real customer data.

### 18.2 Official documentation and version review

The following links identify relevant official vendor/maintainer documentation. Review date 18 December 2026; exact installed library version/patch, support, license, and provider plan validated at implementation lock. Published model and release references do not prove capacity, quality, compliance or security.


| Reference | Official source | Decision supported |
|---|---|---|
| S01 | [Node.js previous releases and lifecycle](https://nodejs.org/en/about/previous-releases), [Node.js license](https://github.com/nodejs/node/blob/main/LICENSE) | 24 LTS and lifecycle; distribution notices. |
| S02 | [Vite 8 stable release](https://vite.dev/blog/announcing-vite8.html), [Vite guide](https://vite.dev/guide/), [Vite source and license](https://github.com/vitejs/vite), [official Vue plugin](https://github.com/vitejs/vite-plugin-vue) | Vite 8 stable, Node requirements, Vue plugin and MIT project. |
| S03 | [TypeScript 6.0 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-6-0.html), [TypeScript project](https://github.com/microsoft/TypeScript) | Stable line, compiler changes, Apache-2.0. |
| S04 | [Vue stable releases](https://github.com/vuejs/core/releases), [Vue documentation](https://vuejs.org/), [Vue repository](https://github.com/vuejs/core) | Vue 3.5.47 release reference and MIT; lock compatible Vue/Vite/plugin peers. |
| S05 | [Vite static deployment](https://vite.dev/guide/static-deploy.html), [Vue TypeScript guide](https://vuejs.org/guide/typescript/overview.html) | Static dist output, build and independent Vue type checking. |
| S06 | [Tailwind CSS installation](https://tailwindcss.com/docs/installation), [Tailwind repository](https://github.com/tailwindlabs/tailwindcss) | Tailwind version family and license. |
| S07 | [shadcn-vue Vite installation](https://www.shadcn-vue.com/docs/installation/vite), [manual installation](https://www.shadcn-vue.com/docs/installation/manual), [shadcn-vue releases](https://github.com/unovue/shadcn-vue/releases), [repository](https://github.com/unovue/shadcn-vue), [Reka UI](https://reka-ui.com/) | Vue-native source component registry, Vite/Tailwind integration, current Lucide import guidance, 2.8.2 release reference, accessibility and license review. |
| S08 | [TanStack Vue Query installation](https://tanstack.com/query/latest/docs/framework/vue/installation), [Query repository](https://github.com/TanStack/query) | Vue integration and v5 requirements. |
| S09 | [Vue Router installation](https://router.vuejs.org/installation.html), [Vue Router releases](https://github.com/vuejs/router/releases), [navigation guards](https://router.vuejs.org/guide/advanced/navigation-guards.html) | Router 5.7.5 stable reference, routing/guards; exact peer and security tests at lock. |
| S10 | [Python version lifecycle](https://devguide.python.org/versions/), [Python license](https://docs.python.org/3/license.html) | CPython 3.13 security phase/end of life. |
| S11 | [FastAPI release notes](https://fastapi.tiangolo.com/release-notes/), [FastAPI project](https://github.com/fastapi/fastapi) | Release 0.168.3, dependency/documentation baseline. |
| S12 | [Pydantic](https://docs.pydantic.dev/latest/), [Uvicorn](https://www.uvicorn.org/), [Pydantic repository](https://github.com/pydantic/pydantic), [Uvicorn repository](https://github.com/encode/uvicorn) | Validation and server, dependencies/licenses. |
| S13 | [SQLAlchemy 2.1 current release](https://docs.sqlalchemy.org/en/21/index.html), [SQLAlchemy PostgreSQL dialect](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html), [SQLAlchemy runtime requirements](https://docs.sqlalchemy.org/en/21/intro.html), [psycopg installation](https://www.psycopg.org/psycopg3/docs/basic/install.html), [psycopg downloads](https://www.psycopg.org/download/), [psycopg package license metadata](https://pypi.org/project/psycopg/) | Drivers, 2.0 compatibility/support review, Python/PostgreSQL ranges and license. |
| S14 | [Alembic documentation](https://alembic.sqlalchemy.org/en/latest/), [Alembic repository](https://github.com/sqlalchemy/alembic) | Migration tool, exact package support and license. |
| S15 | [PostgreSQL versioning policy](https://www.postgresql.org/support/versioning/), [PostgreSQL 17 row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html), [text search](https://www.postgresql.org/docs/17/textsearch.html), [license](https://www.postgresql.org/about/licence/) | PG17 support, RLS, FTS and license. |
| S16 | [pgvector project, releases and license](https://github.com/pgvector/pgvector) | Vector distance/indexes, iterative scan, supported versions. |
| S17 | [Appwrite managed native PostgreSQL](https://appwrite.io/docs/products/databases/postgresql), [Database overview](https://appwrite.io/docs/products/databases), [native PostgreSQL release](https://appwrite.io/blog/post/appwrite-now-speaks-postgresql), [database product options](https://appwrite.io/products/databases) | PG versions, direct SQL/pgvector and product distinctions. |
| S18 | [Appwrite native PG backups and PITR](https://appwrite.io/docs/products/databases/postgresql/backups), [native PG quick start](https://appwrite.io/docs/products/databases/postgresql/quick-start) | Backup retention, restore behavior and native roles; independent control separation to verify. |
| S19 | [argon2-cffi official docs](https://argon2-cffi.readthedocs.io/), [argon2-cffi package](https://pypi.org/project/argon2-cffi/) | Argon2id library metadata/license and parameters. |
| S20 | [Render compute plans](https://render.com/docs/compute-plans) | CPU/RAM plans; no verified GPU plan for selection. |
| S21 | [BAAI bge-small-en-v1.5 publisher card](https://huggingface.co/BAAI/bge-small-en-v1.5) | MIT model, English, dimensions/context and guidance. |
| S22 | [SentenceTransformers](https://sbert.net/), [project/license](https://github.com/UKPLab/sentence-transformers), [PyTorch installation](https://pytorch.org/get-started/locally/) | Local embeddings; validate exact torch/platform versions. |
| S23 | [Qwen3-8B-GGUF publisher model](https://huggingface.co/Qwen/Qwen3-8B-GGUF), [model artifact list](https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/main) | Apache-2.0 model and Q4_K_M artifact; quality test. |
| S24 | [llama.cpp project](https://github.com/ggml-org/llama.cpp), [server documentation](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) | CPU inference, grammar/structured candidate and private runtime. |
| S25 | [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases), [license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE) | Pin compatible stable runtime build; MIT license. |
| S26 | [pypdf docs](https://pypdf.readthedocs.io/en/stable/), [pypdf project](https://github.com/py-pdf/pypdf), [pypdfium2 docs](https://pypdfium2.readthedocs.io/), [pypdfium2 license repository](https://github.com/pypdfium2-team/pypdfium2), [python-docx docs](https://python-docx.readthedocs.io/en/latest/), [python-pptx docs](https://python-pptx.readthedocs.io/en/latest/), [openpyxl docs](https://openpyxl.readthedocs.io/en/stable/), [markdown-it-py docs](https://markdown-it-py.readthedocs.io/en/latest/), [Python csv](https://docs.python.org/3/library/csv.html) | Format adapters, roles, exact library and binary notice checks. |
| S27 | [Tesseract OCR project](https://github.com/tesseract-ocr/tesseract), [Tesseract docs](https://tesseract-ocr.github.io/tessdoc/) | OCR v5 family, language model and license. |
| S28 | [OWASP Password Storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [ASVS](https://owasp.org/www-project-application-security-verification-standard/) | Argon2id minimum example and secure design verification. |
| S29 | [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html), [CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), [File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) | Session, CSRF and upload controls. |
| S30 | [Yubico python-fido2](https://github.com/Yubico/python-fido2), [WebAuthn specification](https://www.w3.org/TR/webauthn-3/) | Staff factor implementation reference, package license/compatibility review. |
| S31 | [Cloudinary access control](https://cloudinary.com/documentation/control_access_to_media), [upload parameters](https://cloudinary.com/documentation/upload_parameters), [asset resource/delivery type](https://cloudinary.com/documentation/ts_how_to_view_resource_type_and_delivery_type) | Authenticated raw, private server delivery and format limit review. |
| S32 | [Cloudinary delete assets](https://cloudinary.com/documentation/delete_assets), [Admin API, backup versions](https://cloudinary.com/documentation/admin_api), [backups/version management](https://cloudinary.com/documentation/backups_and_version_management) | Delete original/derived/assets/backed-up versions, verify cache and retention. |
| S34 | [Appwrite Messaging email](https://appwrite.io/docs/products/messaging/send-email-messages), [Appwrite Auth default SMTP and templates](https://appwrite.io/docs/products/auth/message-templates) | Connected provider needed for custom messaging; default SMTP for identity flows only. |
| S35 | [Cloudinary Python integration](https://cloudinary.com/documentation/python_integration), [cryptography library](https://cryptography.io/en/latest/) | Server SDK and authenticated encryption library; lock and test. |
| S36 | [pytest](https://docs.pytest.org/en/stable/), [project](https://github.com/pytest-dev/pytest) | Python QA. |
| S37 | [HTTPX](https://www.python-httpx.org/) | API client and tests. |
| S38 | [Vitest](https://vitest.dev/guide/) | Frontend test framework and compatibility. |
| S39 | [Vue Test Utils](https://test-utils.vuejs.org/), [Vitest guide](https://vitest.dev/guide/) | Standalone Vue component and router behavior tests using Vitest. |
| S40 | [Playwright](https://playwright.dev/docs/intro) | Browser E2E tests and device matrix. |
| S41 | [axe-core](https://github.com/dequelabs/axe-core), [WCAG 2.2](https://www.w3.org/TR/WCAG22/) | Accessibility testing and target standard. |
| S42 | [Grafana k6](https://grafana.com/docs/k6/latest/), [k6 repository/license](https://github.com/grafana/k6) | Load harness; review license for distribution. |
| S47 | [Render background workers](https://render.com/docs/background-workers), [Render web services](https://render.com/docs/web-services) | Role-specific CPU execution. |
| S48 | [Render private services](https://render.com/docs/private-services), [Render Sandboxes](https://render.com/docs/sandboxes) | Private inference, sandbox public beta limitations; no assumed per-job isolation. |
| S49 | [Render health checks](https://render.com/docs/health-checks), [Appwrite native PG docs](https://appwrite.io/docs/products/databases/postgresql) | Service and database health/recovery verification. |
| S50 | [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite), [Vite static deployment](https://vite.dev/guide/static-deploy.html) | Static dist deployment; SPA deep-link navigation rewrite. |
| S51 | [Vercel routing rewrites](https://vercel.com/docs/routing/rewrites), [Render environment variables](https://render.com/docs/configure-environment-variables) | Frontend-only routing fallback and server secret configuration. |
| S52 | [OpenTelemetry documentation](https://opentelemetry.io/docs/), [Collector](https://opentelemetry.io/docs/collector/), [project](https://github.com/open-telemetry/opentelemetry-collector) | Telemetry SDK, processor, collector and license. |
| S53 | [Render metrics](https://render.com/docs/service-metrics), [Appwrite managed PG monitoring](https://appwrite.io/docs/products/databases/postgresql) | Safe provider monitoring. |
| S57 | [openapi-typescript](https://openapi-ts.dev/), [OpenAPI specification](https://spec.openapis.org/oas/v3.1.1.html) | Generated frontend types and contract. |
| S58 | [uv documentation](https://docs.astral.sh/uv/), [Ruff](https://docs.astral.sh/ruff/), [mypy](https://mypy.readthedocs.io/en/stable/), [ESLint](https://eslint.org/docs/latest/) | Environment/lock, lint and typing. |
| S59 | [ClamAV documentation](https://docs.clamav.net/), [ClamAV project/license](https://github.com/Cisco-Talos/clamav) | Scanner and signature updates, GPL/binary review. |
| S62 | [Vercel pricing](https://vercel.com/pricing) | Pro example $20/mo; seats/usage applicable. |
| S63 | [Render pricing](https://render.com/pricing), [Render compute plans](https://render.com/docs/compute-plans) | CPU service quote required; cost bands assumptions. |
| S64 | [Appwrite pricing](https://appwrite.io/pricing), [database product pricing/description](https://appwrite.io/docs/products/databases) | Native database paid/starting price; actual two instance/backup/HA cost. |
| S65 | [Cloudinary pricing](https://cloudinary.com/pricing) | Plan/credits and monthly pricing; exact raw size and backup support to verify. |
| S66 | [Cloudinary upload parameters](https://cloudinary.com/documentation/upload_parameters), [Appwrite native PG backups](https://appwrite.io/docs/products/databases/postgresql/backups) | Storage/retention capacity and cost variables. |
| S67 | [daisyUI configuration](https://daisyui.com/docs/config/), [Tailwind 4 upgrade guide](https://daisyui.com/docs/upgrade/), [daisyUI releases](https://github.com/saadeghi/daisyui/releases), [core MIT license](https://github.com/saadeghi/daisyui/blob/master/packages/daisyui/LICENSE) | daisyUI 5 with Tailwind 4; component allowlist, prefix, theme controls and 5.7.50 release reference. |
| S68 | [Lucide for Vue](https://lucide.dev/guide/vue), [Lucide v1 migration](https://lucide.dev/guide/version-1), [Lucide license](https://lucide.dev/license) | Official Vue icon package and v1 package rename, import compatibility, distribution notices. |

### 18.3 Acceptance of exact versions

Record supported exact package/model versions, digests, declared dependencies, licenses, provider settings and compatibility test evidence. Review generated shadcn-vue source/registry license notices, Reka UI dependencies, daisyUI MIT core and Lucide icon notices; test the exact UI registry and icon imports, Tailwind/daisyUI scoping and theme/component behavior. Review bundled OCR/pdfium native libraries, psycopg LGPL obligations, ClamAV GPL terms, model/quantized artifact license, cryptography and Cloudinary SDK terms. Verify runtime, Appwrite PG extension, raw asset restrictions and Render CPU performance; no production claim from documentation alone. PRD governs product, architecture governs boundaries, this document records requested technology choices. Approve architecture/provider changes before launch; source PRD and Architecture remain unchanged.

---

End of qivo Technology Stack Recommendation v1.4.

[S01]: https://nodejs.org/en/about/previous-releases
[S02]: https://vite.dev/blog/announcing-vite8.html
[S03]: https://www.typescriptlang.org/docs/handbook/release-notes/typescript-6-0.html
[S04]: https://github.com/vuejs/core/releases
[S05]: https://vite.dev/guide/static-deploy.html
[S06]: https://tailwindcss.com/docs/installation
[S07]: https://www.shadcn-vue.com/docs/installation/vite
[S08]: https://tanstack.com/query/latest/docs/framework/vue/installation
[S09]: https://router.vuejs.org/installation.html
[S10]: https://devguide.python.org/versions/
[S11]: https://fastapi.tiangolo.com/release-notes/
[S12]: https://docs.pydantic.dev/latest/
[S13]: https://docs.sqlalchemy.org/en/21/index.html
[S14]: https://alembic.sqlalchemy.org/en/latest/
[S15]: https://www.postgresql.org/support/versioning/
[S16]: https://github.com/pgvector/pgvector
[S17]: https://appwrite.io/docs/products/databases/postgresql
[S18]: https://appwrite.io/docs/products/databases/postgresql/backups
[S19]: https://argon2-cffi.readthedocs.io/
[S20]: https://render.com/docs/compute-plans
[S21]: https://huggingface.co/BAAI/bge-small-en-v1.5
[S22]: https://sbert.net/
[S23]: https://huggingface.co/Qwen/Qwen3-8B-GGUF
[S24]: https://github.com/ggml-org/llama.cpp
[S25]: https://github.com/ggml-org/llama.cpp/releases
[S26]: https://pypdf.readthedocs.io/en/stable/
[S27]: https://github.com/tesseract-ocr/tesseract
[S28]: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
[S29]: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
[S30]: https://github.com/Yubico/python-fido2
[S31]: https://cloudinary.com/documentation/control_access_to_media
[S32]: https://cloudinary.com/documentation/delete_assets
[S34]: https://appwrite.io/docs/products/messaging/send-email-messages
[S35]: https://cloudinary.com/documentation/python_integration
[S36]: https://docs.pytest.org/en/stable/
[S37]: https://www.python-httpx.org/
[S38]: https://vitest.dev/guide/
[S39]: https://test-utils.vuejs.org/
[S40]: https://playwright.dev/docs/intro
[S41]: https://github.com/dequelabs/axe-core
[S42]: https://grafana.com/docs/k6/latest/
[S47]: https://render.com/docs/background-workers
[S48]: https://render.com/docs/private-services
[S49]: https://render.com/docs/health-checks
[S50]: https://vercel.com/docs/frameworks/frontend/vite
[S51]: https://vercel.com/docs/routing/rewrites
[S52]: https://opentelemetry.io/docs/
[S53]: https://render.com/docs/service-metrics
[S57]: https://openapi-ts.dev/
[S58]: https://docs.astral.sh/uv/
[S59]: https://docs.clamav.net/
[S62]: https://vercel.com/pricing
[S63]: https://render.com/pricing
[S64]: https://appwrite.io/pricing
[S65]: https://cloudinary.com/pricing
[S66]: https://cloudinary.com/documentation/upload_parameters
[S67]: https://daisyui.com/docs/config/
[S68]: https://lucide.dev/guide/vue
