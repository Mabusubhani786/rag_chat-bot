# qivo — Software Architecture & System Design

**Version:** 1.0  
**Date:** 18 December 2026  
**Product baseline:** qivo — PRD v1.0 (PRD.md, dated 18 December 2026)  
**Status:** Architecture specification for implementation planning and review. Product policies and non-functional targets marked provisional in the PRD remain approval gates.  
**Scope:** Technology-agnostic logical, data, interface, security, operational and deployment design.

| Document control | Definition |
|---|---|
| Sole product authority | qivo — PRD v1.0, the saved revision 0 of PRD.md. No other product specification or external feature set is used. |
| Audience | Engineering, architecture, product, business analysis, UI/UX, QA, security, privacy, operations and release decision-makers. |
| Architecture owner | Principal architecture role; accountable for design consistency, decisions, changes and implementation reviews. |
| Product owner | Accountable for PRD assumption approval, scope and release decisions; architecture does not supersede the PRD. |
| Design notation | Logical component names in uppercase with stable identifiers; interface names and data objects are implementation-neutral examples for contract definition. |
| Status vocabulary | **Mapped** = addressed by design, not implemented or tested. **Conditional** = mapped Should Have candidate or provisional policy pending product approval; no claim of release readiness. |
| Change control | Record decision, affected FR/NFR/BR/assumptions, alternatives, security/data effects, tests and approval. Unresolved contradiction or scope change escalates to product owner; do not silently change requirements. |

**Technology neutrality:** This document specifies architectural patterns, responsibilities, data structures, consistency semantics and communication contracts. It deliberately does not choose a programming language, application framework, database product, model/provider, cloud or hosting service, orchestration product, library, build platform or infrastructure vendor. Terms such as transactional store, object repository, retrieval index and durable work queue identify logical capabilities. They do not mandate separate commercial systems or deployment units.

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [PRD Analysis and Requirement Mapping](#2-prd-analysis-and-requirement-mapping)
3. [Architecture Goals and Principles](#3-architecture-goals-and-principles)
4. [Architecture Overview](#4-architecture-overview)
5. [High-Level System Architecture](#5-high-level-system-architecture)
6. [Detailed System Architecture](#6-detailed-system-architecture)
7. [Frontend and Backend Architecture](#7-frontend-and-backend-architecture)
8. [Module and Service Breakdown](#8-module-and-service-breakdown)
9. [Database and Data Architecture](#9-database-and-data-architecture)
10. [API Architecture](#10-api-architecture)
11. [Security Architecture](#11-security-architecture)
12. [Scalability and Performance](#12-scalability-and-performance)
13. [Real-Time and Notification Architecture](#13-real-time-and-notification-architecture)
14. [End-to-End Business Workflows](#14-end-to-end-business-workflows)
15. [System Sequence Diagrams](#15-system-sequence-diagrams)
16. [Architecture and Data Flow Diagrams](#16-architecture-and-data-flow-diagrams)
17. [Infrastructure and Deployment](#17-infrastructure-and-deployment)
18. [Testing Strategy](#18-testing-strategy)
19. [Risks, Assumptions, and Mitigation](#19-risks-assumptions-and-mitigation)
20. [Architectural Decisions and Trade-offs](#20-architectural-decisions-and-trade-offs)
21. [Requirements Traceability Matrix](#21-requirements-traceability-matrix)
22. [Production Readiness Checklist](#22-production-readiness-checklist)

## 1. Executive Summary

qivo is a private, free, document-grounded question-answering platform. Its architectural purpose is to take authorized originals from upload through safe processing and searchable evidence; construct answers only from eligible selected versions; attach traceable source references; persist user inquiry history; and ensure privacy, deletion and recoverability across every derived resource.

The proposed architecture is a **domain-modular application core with independently scalable asynchronous execution and explicit trust boundaries**. A responsive user/admin web experience calls a versioned resource-oriented API. A single authoritative transactional domain boundary manages account states, ownership, version lifecycle, question attempts, quota, approvals and deletion. Processing and answering use durable jobs, specialized restricted executors, and isolated work pools. Originals, extracted evidence, searchable representations, answer payloads and recovery copies have explicit provenance and lifecycle. Search/index and cache are never authority for access. Privileged staff access is limited to role-specific metadata and aggregate reports; no default private document or message inspection.

Three invariants dominate the design:

1. **Authorized evidence:** No processing, retrieval, generation, citation or delivery can cross the active account's authorized resource boundary.
2. **Verifiable answer:** Every material factual claim has genuine source support; no external facts, fabricated source locations or unsupported answers. Insufficient evidence is an explicit outcome separate from failure.
3. **Deletion wins:** Durable access restriction precedes acknowledgement of deletion; every dependent answer is restricted and removed as required, stale jobs cannot recreate it, and recovery cannot resurrect access.

The design targets the PRD's proposed workload of 1,000 monthly active accounts, 100 active concurrent users, 50 processing versions and 25 answer operations at peak, with up to 10,000 versions in the evaluation workload. Numbers remain planning estimates, not verified capacity or service guarantees. No subscriptions, payment flows, public sharing, organization workspace, external knowledge or native clients are added.

## 2. PRD Analysis and Requirement Mapping

### 2.1 Business goals translated to design drivers

| PRD goal | Design driver | Architectural response | Success evidence |
|---|---|---|---|
| BG-01 | Fast access to understanding | Asynchronous document processing; scoped relevance retrieval; responsive workspace and source viewer. | KPI-01–04, 11, 13, 14 |
| BG-02 | Trustworthy grounding | Canonical evidence passages, version-pinned scope, claim/evidence validation, separate outcome types. | KPI-04–07, NFR-14 |
| BG-03 | Privacy and ownership | Account-scoped data, centralized policy decisions + enforcement, protected derived content, deletion/revocation ledger. | KPI-08, 10, NFR-05, 11 |
| BG-04 | Durable continuity | Transactional conversation records, durable work handoff, idempotency, explicit recovery. | KPI-09, 12, NFR-06, 07, 12 |
| BG-05 | Sustainable free service | Policy-controlled atomic quotas, bounded concurrency, queue admission, no commercial billing. | KPI-15, NFR-04 |
| BG-06 | Operational control | Safe metrics and incidents, approval workflow, audit, evaluation and readiness checks. | KPI-01–15, NFR-10, 15 |

### 2.2 Functional scope and mapping

| PRD module | Requirements | Architecture responsibility | Principal workflows |
|---|---|---|---|
| MOD-ACC | FR-ACC-01–08 | Identity, sessions, profile, account deletion, usage policy | WF-01, 02, 03, 11 |
| MOD-DOC | FR-DOC-01–08 | Intake, logical document, versions, metadata, groups, originals, deletion | WF-04, 05, 06, 10 |
| MOD-PRC | FR-PRC-01–06 | Safe validation, extraction, recognition, evidence preparation, index publication, retries | WF-05, 06 |
| MOD-RET | FR-RET-01–05 | Exact scope, authorized candidates, context and delivery revalidation | WF-07, 08 |
| MOD-ANS | FR-ANS-01–07 | Question acceptance, orchestration, grounded result, outcomes, attempts/usage | WF-07, 08 |
| MOD-CIT | FR-CIT-01–05 | Claim/source links, anchors, exact version source preview, restriction, copy | WF-08, 09, 10 |
| MOD-CON | FR-CON-01–06 | Durable threads, order, history, search/archive/rename/delete | WF-07, 08, 10, 12 |
| MOD-SEC | FR-SEC-01–06 | Policy enforcement, audit, revocation, removal and safe delivery | All protected workflows, especially WF-10, 11, 13 |
| MOD-REP | FR-REP-01–05 | Authorized usage, aggregate data, exports, feedback, quality corpus | WF-03, 14, 15 |
| MOD-NOT | FR-NOT-01–04 | Event handling, user notices and controlled email | WF-16 |
| MOD-ADM | FR-ADM-01–05 | Privileged metadata, approval, staff grants, policy, safe issue triage | WF-13, 14, 15 |
| MOD-OPS | FR-OPS-01–05 | Metrics, incidents, backlog, logical recovery, service status | WF-17, 18 |

All 70 FRs and 15 NFRs receive individual mappings in §21. The 61 Must Have requirements are release-blocking, 9 Should Have are designed as optional phase-1 candidates subject to controlled deferral. PRD §14 FUT-01–04 remain uncommitted; this design exposes extension points only, no implementation obligation.

### 2.3 Confirmed boundaries

- User types: unauthenticated visitor, verified Active registered user/private owner, separately authenticated and permission-scoped platform administrator. Suspended users get restricted support/appeal and verified deletion paths only.
- Single-account isolation; owner IDs, role, session and resource state independently enforced. No organization tenancy, collaboration, public shares or admin impersonation.
- Evidence is limited to permitted versions of uploaded documents. PDF, DOCX, TXT, MD, PPTX, XLSX, CSV and scanned PDF recognition are proposed PRD formats; no external source fetch, audio/video, protected files, embedded executable actions, unsupported chart interpretation or formula recalculation.
- Persistent conversation attempts and immutable original version identifiers; no silent replacement of historical citations. Re-upload cannot revive deleted answers.
- No commerce integrations: no billing, subscription, charge, advertising, invoice or paid quota override. Quota is usage control, not financial accounting.
- Product assumptions A-01–12 in PRD §3.3 govern launch pending approval; supported markets, legal policy, user language, targets, content processing quality and capacity are not declared approved here.

### 2.4 Requirement analysis: constraints, ambiguity and design response

| ID | PRD reference / ambiguity | Proposed architectural interpretation (not changed product scope) | Resolution gate |
|---|---|---|---|
| GAP-01 | A-01–12: PRD defaults not signed off. | Versioned, effective-dated policy records; explicit policy snapshot per acceptance; no product release with unapproved defaults. | Business approval §22. |
| GAP-02 | FR-RET-05 and BR-08: source/account changes while result is delivered. | Authorize full scope at acceptance, before every content stage, publication and delivery. Privacy barrier and generation fencing serialize access restriction with final publication; bytes already sent cannot be recalled. No factual streaming before validation. | Security/privacy concurrence on observable immediate denial. |
| GAP-03 | NFR-07: exceptional ≤15 min RPO vs never resurrect deleted/revoked data. | Durable deletion/revocation ledger and privacy watermark recovered to latest accepted decisions independent of ordinary restore point. Fail closed if ledger freshness cannot be proved. No acknowledged loss in routine restart. | Restore drill; owner approves RPO/RTO and durability validation. |
| GAP-04 | FR-ANS-01/06: retries/regenerate/stop vs user turns and usage. | One accepted user turn; each separately accepted attempt has immutable scope and independent reservation; retries of transport reuse logical action ID, regeneration uses new attempt ID. Count delivered answer/partial/abstention only against acceptance-period quota. | QA confirms outcome and concurrency matrix. |
| GAP-05 | A-05: processing caps vs queued documents. | New version accepted after capacity reservation, then queued; maximum active processing attempts per owner distinct from accepted queued work; version occupies storage immediately on acceptance. | Operations approves queue thresholds and usage policy. |
| GAP-06 | FR-PRC-03 and A-02: format-specific coverage and unsupported/limited extent. | Canonical coverage map, warnings with exact excluded ranges; limited outcome not queryable until ack; absent traceable evidence is not eligible. Format extraction fidelity requires fixtures. | Acceptance of each supported format. |
| GAP-07 | BR-06: location unavailable but authentic excerpt required. | Stable passage identity and exact original version; reliable coordinate if available, otherwise unavailable flag + traceable stored excerpt and original. No invented page or claim. | Quality/UX validation. |
| GAP-08 | KPI-05/06/07 thresholds not deterministic semantic guarantee. | Structural validation of source identity and anchor; grounding/claim support and abstention checks via evaluation plus defense-in-depth; failed confidence or validation abstains/returns errors as appropriate. No assertion of 100% semantic accuracy in production. | Labeled corpus gates, PRD §16.2. |
| GAP-09 | A-04/A-12: admin roles and support exception. | Capability-grant model + independent approvals, temporary suspension guarded and retrospective, verified deletion via privacy support; no special content access. | Privacy/security approve staff recovery and support playbook. |
| GAP-10 | A-10: preview availability varies by format. | Restrict supported rendering to sanitized representation; original download via authorization gateway; text provenance fallback, no remote resource loading. | Device/format validation. |
| GAP-11 | A-06: recoverable copies expire within 30 days of deletion. | Bounded recovery-set life tied to earliest included deletion, with deletion-qualified verification; purge/expire every generation and derivative. Any lawful exception separate approved purpose and no user exposure. | Privacy owner validates expiry algorithm and recovery retention. |
| GAP-12 | A-09: optional notification UX/feedback/report export. | Separate domain capabilities and routes; if deferred disable routes/UI and keep mandatory status and notices; no optional email without preference. | Product sign-off on each Should Have. |
| GAP-13 | No selected technology stack or evidence engine. | Define provider-neutral contracts for extraction, recognition, retrieval and answer generation; no product selection, no uncontrolled external processing. | Technical feasibility, data-use and security review before implementation choice. |
| GAP-14 | Question policy refusals distinct from insufficient evidence; exact unsafe-content criteria not defined. | Policy evaluation produces Refused where active approved policy applies, no invented citations/quota consumption; normal document statements can be cited if permitted. Do not define extra product moderation scope. | Product/security approve policy and fixtures. |

No essential product decision prevents a logical architecture. These gaps are release/implementation approval gates rather than permission to invent product features.

## 3. Architecture Goals and Principles

### 3.1 Goals linked to NFRs

| Goal | PRD reference | Design objective |
|---|---|---|
| Correctness and consistency | NFR-12, FR-CON-02, FR-OPS-03 | Atomic acceptance, state-conditioned transitions, idempotency and fenced asynchronous attempts. |
| Privacy by default | NFR-05, NFR-11, BR-01, BR-08, BR-16 | Account ownership at every layer; no private content in admin/telemetry; durable deletion and protected recovery. |
| Evidence integrity | NFR-14, FR-CIT-01–04 | Exact passage/version provenance; evidence and claim validation; explicit abstention and conflicts. |
| Performance & supply control | NFR-01–04, NFR-15 | Separate interactive vs execution workloads, bounded queues and admission, indexed authorized reads, small paginated responses. |
| Availability/recovery | NFR-06, 07 | Redundant production execution capability, recoverable work, RTO/RPO drills, fail-safe when authorization uncertain. |
| Usability/accessibility | NFR-08, 09, 13 | Responsive progressive presentation, source fallback, keyboard-accessible navigation and reliable states. |
| Maintainability | NFR-10 | Domain boundaries, contracts/versioned policies, explicit decisions and traceable changes. |

### 3.2 Principles

- **Authoritative domain state:** transactional business state, not cache, search results, event messages or UI, decides access, readiness, quota and result.
- **Account-qualified resources:** every private record and derived artifact belongs to one owner. Carry authenticated context from trusted identity, not from arbitrary client fields.
- **Least privilege and purpose limitation:** separate user, staff, service/worker identities; grants are bounded by action, resource and time.
- **Immutable evidence provenance:** stable version and passage IDs; current version pointer may move, prior questions retain exact scope; historical material does not become new evidence without re-selection.
- **Synchronous decisions, asynchronous work:** validate and commit user-visible acceptance quickly. Long work operates as durable, retryable job. Use request/reply for immediate reads and decisions; events for post-commit side effects. Avoid distributed transactions over independent capabilities.
- **Minimize duplication:** one owner per invariant; no duplicated auth checks with divergent logic, analytics not authoritative, no parallel independent quota counters.
- **Fail closed:** material authorization/source availability uncertainty denies protected delivery, not a best-effort answer. Service failure is not insufficient evidence.
- **Evidence-first output:** generated text is untrusted until validated and authorized; no answer stream containing facts before completed gate. Context clarifies references, cannot create scope or evidence.
- **Recoverability by design:** record durable intent before external work, replay safe events, fence stale work, reconcile before reopen; deletion rules survive disasters.
- **Operational visibility without leakage:** typed outcome/error reason, safe correlation IDs, no raw document/answer/question content in monitoring.
- **Evolution proportional to demand:** initially modular core and worker roles, not a microservice for each PRD feature. Split only with demonstrated scaling/security/organizational need.
- **Explicit policy and acceptance gates:** default values sourced from PRD, configurable only through authorized approval; targets measured, not assumed.

## 4. Architecture Overview

### 4.1 Architecture style and justification

Design a **modular application core** owning cohesive business transactions, with distinct work-execution and content isolation boundaries. Modules are compile/runtime-independent logical responsibilities with explicit interfaces; initially they may share one deployable API application and one transaction-capable domain record boundary. Independent web resources, background execution pools and infrastructure capabilities can scale separately. This is a proposed architecture decision (ADR-01), not a selected stack.

| Logical deployable role | Responsibility | Why separate / why not |
|---|---|---|
| WEB (user/admin surfaces) | Responsive presentation, interaction, state/status, authorized source navigation | Separate delivery surface and trust boundary; does not hold authoritative policy. |
| API (application core) | Request lifecycle, identity, access, transactional domain use cases, safe resource and content gateway, query APIs | Keep quota/account/version/turn invariants atomic initially; modular boundaries avoid premature distributed services. |
| EXE (execution host) | Work dispatcher and restricted handlers for document, retrieval/answer, removal, notification/report operations | Long-running, untrusted document handling and privacy-sensitive execution must not block interactive requests. Separate processing sandbox and workload pools; same domain interfaces. |
| DATA (logical persistence capabilities) | Transactional domain records, protected content, retrieval search, durable work/events, security ledger, reporting projections and recovery | Different data lifecycles and access needs; capabilities may be consolidated if invariants and isolation hold. |
| CONTROL (privileged operational plane) | Deployment, approved policy and staff administration, telemetry, privacy/security recovery | No ordinary access to private content; independent privileged grants; no access expansion from operations tooling. |

**Communication:** resource-oriented synchronous request/reply at external boundary, typed internal domain commands/queries, durable post-commit events plus background job scheduling. Internal calls within API core can remain direct module interfaces; no distributed service discovery requirement. If later split, preserve transactional authority and idempotent contracts; do not split cross-entity invariant casually.

### 4.2 Boundaries and dependencies

| Boundary | Allowed data | Restrictions |
|---|---|---|
| User browser → API | Auth actions, questions, own document bytes/metadata, permitted navigation/data | Untrusted; no direct store/index access; contract validation; no secrets in URLs. |
| Admin browser → API | Separate staff identity and approved metadata/commands | Capability, purpose, re-auth, approval; never raw answers/documents/passages. |
| API → authoritative records | Owner-scoped state, policy, references, idempotency, audit/outbox/usage | Normal transactions; all user access decisions and state transitions validated. |
| API/work executor → protected content/search | Authorized, purpose-limited artifact/passage/scope; processing input/output, restricted delivery | No cross-owner query; access checked before retrieval and final delivery; no public paths. |
| Restricted document execution | Accepted owner's exact original and attempt context | Untrusted file parsing isolated, bounded resources, no remote fetch/execution of content instructions. |
| Answer execution | Question, allowed referents, specifically scoped eligible passages and metadata | No browsing, arbitrary external actions or training; validated result returned only to owning attempt. |
| Notification communication boundary | Destination/action token and minimal safe event template | No title/excerpt/question/answer or private payload; external delivery not authority for state. |
| Operations/analytics | Status, counts, safe opaque references, incident/policy/approval evidence | Restricted metadata, suppression; no raw private content. |
| Recovery boundary | Protected restore sets and independent control ledger | Restrict access; verify deletion/revocation before enabling product access. |

External logical dependencies: verified-email/transactional communication delivery; content processing/recognition capability; source-constrained answer generation capability; authorized evaluation dataset and operational/security/support ownership. They are capabilities, not vendor selections. Any externally operated capability processing private content must pass PRD privacy/purpose/retention/access review, prohibit training or unauthorized reuse, support deletion and minimize data. Otherwise keep work within approved controlled boundary; do not assume external provider or new data sharing.

## 5. High-Level System Architecture

### 5.1 System context (DG-01)

```mermaid
flowchart LR
 V[Visitor]
 U[Registered owner]
 A[Scoped platform administrator]
 P[Privacy and operations reviewer]
 subgraph Q[qivo product boundary]
  WEB[WEB responsive workspace]
  CORE[API application core]
  EXE[EXE restricted execution]
  DATA[(DATA protected resources)]
  WEB --> CORE
  CORE --> DATA
  CORE --> EXE
  EXE --> DATA
 end
 MAIL[Transactional communication capability]
 V --> WEB
 U --> WEB
 A --> WEB
 P --> WEB
 EXE --> MAIL
 MAIL --> U
 MAIL --> V
```

**Explanation:** All actors enter through approved surfaces. Visitors never acquire private content without verification; staff access limited metadata. Processing and answering remain in the qivo trust boundary; the only inherently external communication is approved transactional delivery with minimal safe data. No website browsing, sharing or payment dependency.

### 5.2 High-level architecture (DG-02)

```mermaid
flowchart TB
 subgraph Client[Untrusted client]
  W[WEB user workspace]
  WA[WEB admin workspace]
 end
 subgraph Core[API application core]
  EDGE[EDGE request and delivery gateway]
  IAM[IAM identity and access]
  DOM[DOM domain modules]
  PRIV[PRIV privacy and audit]
  MET[MET reports and operations]
 end
 subgraph Execution[EXE restricted execution workloads]
  JOB[JOB work dispatcher]
  PARSE[PARSE isolated document processing]
  QA[QAEXEC retrieval and answer execution]
  REMOVE[REMOVE deletion and reconciliation]
  NOTICE[NOTICE notification execution]
 end
 subgraph Persistence[DATA logical capabilities]
  R[(REC authoritative records)]
  O[(OBJ protected originals and previews)]
  E[(EVID protected passages and answer payloads)]
  I[(IDX derived retrieval and search)]
  Q[(WORK durable jobs and events)]
  L[(CTRL privacy control ledger)]
  M[(PROJ aggregate projections and audit)]
 end
 W --> EDGE
 WA --> EDGE
 EDGE --> IAM
 EDGE --> DOM
 EDGE --> PRIV
 EDGE --> MET
 IAM --> R
 DOM --> R
 PRIV --> L
 PRIV --> R
 MET --> M
 EDGE --> O
 EDGE --> E
 DOM --> Q
 R --> Q
 Q --> JOB
 JOB --> PARSE
 JOB --> QA
 JOB --> REMOVE
 JOB --> NOTICE
 PARSE --> O
 PARSE --> E
 PARSE --> I
 QA --> I
 QA --> E
 QA --> PRIV
 PARSE --> DOM
 QA --> DOM
 REMOVE --> O
 REMOVE --> E
 REMOVE --> I
 REMOVE --> PRIV
 NOTICE --> R
 NOTICE --> MAIL[Safe transactional delivery]
 DOM --> M
```

**Explanation:** REC is the sole authority for state and relationship integrity; CTRL is the durable privacy decision/watermark boundary. OBJ/EVID/IDX content-bearing artifacts are private and cannot directly serve a user. WORK is produced from committed transaction intents; PROJ contains protected audit and aggregate views with separate access controls. EXE roles may be multiple bounded pools without separate public services.

### 5.3 Component naming catalog

| ID | Logical component | Responsibility / PRD business justification |
|---|---|---|
| WEB | Responsive presentation | Private navigation, state, source verification, admin metadata views (NFR-08/09). |
| EDGE | Request and delivery gateway | Request validation, safe identity context, resource contracts, response/redaction, protected downloads (FR-SEC-01–03). |
| IAM | Identity, session, policy decision/enforcement interface | Account and grants, current session/status, owner/capability decisions (MOD-ACC/SEC). |
| ACC | Account and preferences service | Profile, verification/recovery, self-service deletion initiation (MOD-ACC). |
| QUOTA | Policy and usage service | Atomic usage reservation/settlement and policy version (FR-ACC-08, FR-ADM-03). |
| DOC | Document library service | Intake, ownership, logical document/versions, grouping and current pointer (MOD-DOC). |
| PROC | Processing lifecycle service | Attempt states, queue, publication/coverage acknowledgement and retry (MOD-PRC). |
| RET | Evidence scope and retrieval service | Exact scope snapshot, authorized retrieval and context (MOD-RET). |
| ANS | Question orchestration service | Acceptance, attempts, grounded outcomes, quota settlement (MOD-ANS). |
| CIT | Source evidence and citation service | Valid anchors, claim link, authorized preview and fallback (MOD-CIT). |
| CON | Conversation service | Thread, order, history, archival, lifecycle (MOD-CON). |
| PRIV | Deletion, controls and audit service | Privacy barrier, deletion ledger/control, audit and safe restoration (MOD-SEC). |
| REP | Reporting & feedback service | Own usage read, protected aggregates, feedback and exports (MOD-REP). |
| NOT | Notifications service | Event routing, preference and delivery status (MOD-NOT). |
| ADM | Administrative controls | Scoped privileges, approvals, policies, support metadata (MOD-ADM). |
| OPS | Service operations | Safe monitoring, incidents, reconciliation and recovery (MOD-OPS). |
| JOB | Durable work controller | Lease, dispatch, attempts, timeouts, retry and fenced completion. |
| PARSE | Restricted extraction/recognition/index executor | Read allowed original, validate safety, canonical evidence and coverage. |
| QAEXEC | Restricted retrieval/answer executor | Retrieve allowed passages, construct and validate bounded answer result. |
| REMOVE | Deletion/reconciliation executor | Remove content/derived data and verify completion/expiry; no access resurrection. |
| NOTICE | Notification delivery executor | Send safe message with retry/expiry. |
| REPORT | Report projection/export executor | Privacy-safe aggregate, export and reconciliation work. |
| REC | Authoritative domain record store | Atomic business states, keys, relationships, quota, outbox, idempotency. |
| OBJ | Protected original/preview repository | Exact immutable version bytes and sanitized preview artifacts. |
| EVID | Protected canonical evidence/answer payload repository | Owner/version-scoped passages, recognized text, citations, answer payload; logical records may reside in REC if atomic and protected. |
| IDX | Derived retrieval and metadata search capability | Scoped relevance/search projections; no authority for access. |
| WORK | Durable event/job capability | At-least-once execution, committed intent handoff. |
| CTRL | Durable privacy/revocation control ledger | Monotonic privacy decisions independent of ordinary restore point. |
| PROJ | Safe reporting and audit capability | Separate logical aggregate/operational projections and immutable restricted audit. |
| RECOVERY | Protected recovery sets | Bounded copies, manifests, expiry, restore validation. |

## 6. Detailed System Architecture

### 6.1 Application component structure (DG-03)

```mermaid
flowchart TB
 EDGE[EDGE]
 IAM[IAM]
 subgraph DOM[Domain modules]
  ACC[ACC]
  QUOTA[QUOTA]
  DOC[DOC]
  PROC[PROC]
  CON[CON]
  ANS[ANS]
  RET[RET]
  CIT[CIT]
  PRIV[PRIV]
  REP[REP]
  NOT[NOT]
  ADM[ADM]
  OPS[OPS]
 end
 EDGE --> IAM
 EDGE --> ACC
 EDGE --> DOC
 EDGE --> CON
 EDGE --> ANS
 EDGE --> CIT
 EDGE --> REP
 EDGE --> NOT
 EDGE --> ADM
 EDGE --> OPS
 ACC --> QUOTA
 DOC --> QUOTA
 DOC --> PROC
 ANS --> QUOTA
 ANS --> CON
 ANS --> RET
 ANS --> CIT
 RET --> DOC
 RET --> PROC
 CIT --> DOC
 ADM --> IAM
 ADM --> QUOTA
 ADM --> PRIV
 PRIV --> IAM
 PRIV --> DOC
 PRIV --> CON
 PRIV --> ANS
 REP --> QUOTA
 REP --> OPS
 subgraph Execution[Execution handlers]
 JOB[JOB]
 PARSE[PARSE]
 QAEXEC[QAEXEC]
 REMOVE[REMOVE]
 NOTICE[NOTICE]
 REPORT[REPORT]
 end
 PROC --> JOB
 ANS --> JOB
 PRIV --> JOB
 NOT --> JOB
 REP --> JOB
 JOB --> PARSE
 JOB --> QAEXEC
 JOB --> REMOVE
 JOB --> NOTICE
 JOB --> REPORT
 PARSE --> PROC
 QAEXEC --> ANS
 QAEXEC --> RET
 QAEXEC --> CIT
 REMOVE --> PRIV
 NOTICE --> NOT
 REPORT --> REP
```

**Explanation:** Module dependencies are interface calls and events, not necessarily external network services. Circular lifecycle involvement (e.g., PRIV requests restriction and DOC applies internal mutation) is coordinated via application use-case orchestration and transaction context, not reciprocal unmanaged direct writes. IAM policy enforcement applies to each protected call, even where arrows omitted for clarity.

### 6.2 Layer architecture (DG-04)

```mermaid
flowchart TB
 L1[Presentation layer WEB]
 L2[Interface layer EDGE and contract validators]
 L3[Application use case layer orchestration and command identity]
 L4[Domain layer ownership rules state transitions and policy]
 L5[Capability ports state content search work audit delivery]
 L6[Capability adapters and restricted execution]
 L7[(Logical persistence and external communication)]
 L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7
 EXE[EXE background entry points] --> L3
 PRIV[PRIV and IAM cross cutting policy] --> L2
 PRIV --> L3
 PRIV --> L4
 SAFE[Safe observability and audit] --> L3
```

**Explanation:** Interface code validates request structure and establishes trusted identity; application orchestration controls transactions, access and durable work; domain rules own valid state and invariants; data and execution adapters implement capability contracts. Dependencies at domain level do not bind to a vendor or framework.

### 6.3 Domain application boundaries

| Boundary | Commands and queries | Ownership rule |
|---|---|---|
| Identity and membership | Register, verify, sign in/recover, revoke, profile, grant lookup | IAM owns session/account access; ACC owns profile/preferences; ADM requests privileged change via approval. |
| Library | Accept document/version, duplicate recommendation, metadata/group mutation, select original, current pointer | DOC owns version identity and logical grouping; PROC owns processing progress and eligibility transition through DOC interface. |
| Inquiry | Create/archive/find conversation, accept question/attempt, reserve/settle, terminal result | CON owns thread/turn; ANS owns attempt/outcome; RET owns effective scope snapshot and retrieval; CIT owns citation validity and protected evidence presentation. |
| Privacy | Restrict resource, create deletion intent, cascade links, verify removal, expire copies | PRIV owns barrier and ledger; domain modules apply state mutations and derivative restrictions within defined transaction; REMOVE executes work. |
| Operations | Policy approvals, support issue status, operational retry, reports, incidents | ADM owns approval; relevant domain module owns actual state change; REP owns projections/feedback; OPS owns incidents; NOT owns notification delivery states. |

### 6.4 Internal communication and consistency

- **Immediate:** authenticated commands/queries through application interfaces with explicit owner/staff context and policy version. No raw direct updates to another domain's data. A transaction coordinator invokes domain operations against shared authoritative record boundary when one invariant spans several owners (source scope acceptance + usage + turn; document admission + quota + version; deletion restriction + dependent links).
- **Durable asynchronous:** transaction writes state, unique command receipt, required audit plus outbox event/job intent together; committed outbox dispatch to WORK. A retry-safe dispatcher leases one attempt with generation token and expiry. Worker receives minimal resource ID/owner, job type, attempt and purpose; not private document or question bodies in event.
- **Completion:** worker proposes result; domain rechecks state, ownership, lease/generation, scope and privacy control. Store staged artifact references and verify durable availability before publishing Ready/result. Commit state and usage exactly once. A stale completion and its staged artifacts are discarded/purged, not promoted.
- **Projection consistency:** IDX/PROJ/notifications eventually consistent; state visibility is filtered against REC/CTRL. No projection may grant access, mark readiness, settle quota or approve admin. Index removal eventual physical cleanup plus immediate authoritative exclusion; current pointer and eligibility strong.
- **Failure model:** same command identity returns original safe committed outcome when still authorized; payload mismatch conflicts. Unknown commit state checked before retry; external effect may be repeated by delivery system, hence deduplication and idempotent convergence rather than unsupported exactly-once network assertion.
- **Control-plane safety:** policy/revocation state checked on use. If authorization, control ledger, scope or recoverable record authority is unavailable, protected operations fail closed with generic service error. No bypass through stale cache or direct artifact link.

## 7. Frontend and Backend Architecture

### 7.1 Frontend information architecture

The WEB experience is responsive, accessible, and organized by task. It consumes versioned API contracts; it never enforces security alone or calls a data store/answer engine directly.

| Surface / route family | Primary views and actions | Data ownership / states |
|---|---|---|
| Public/account | Product info, register, verify, login, recovery/reset, consent and restricted notice | Public data only; generic auth outcomes; pending, expired, suspended, verification required. |
| Workspace library | Document list, batch intake, quota meter, sort/filter/search, document detail, version history, coverage warning/ack, retry/cancel, delete | Own docs via DOC/PROC; loading, no-match, empty, accepted/queued/processing/indexing/ready/limited/failed/cancelled/deleting. |
| Organization (Should) | Folder/collection list and membership, rename/remove | Owner-qualified group and document; no shared workspace. |
| Conversation | Thread list, create/open, scope selector, compose, accepted turn progress, answer/partial/abstention/refusal/error, retry/regenerate/stop | Exact per-turn scope; status read from API; separate result visibility; only persisted data reconstructs after sign-in/restart. |
| Evidence viewer | Inline citation marker, source panel on larger viewport, accessible separate view on mobile with return context, location/highlight/fallback, original download | Reauthorize each open; unavailable neutral state; no hidden unauthorized source metadata. |
| History management | Search/rename/archive/unarchive (Should), delete (Must) | Search restricted/deleted portions excluded; archived read-only until unarchived. |
| Account/settings | Profile/email change, sessions/revoke, usage, consent notices, own deletion and receipt path | Meter consumed/reserved/remaining/reset; re-auth for sensitive mutation; account deletion status through separately verified supported path. |
| Notification | Inline authoritative status; notification center/read/dismiss/preferences (Should) | Generic safe message; authorization on navigation; preference applied only to optional events. |
| Feedback (Should) | Helpful/not helpful, categorized issue and own receipt/state | Own accessible answer only, no private body automatically sent to staff. |
| Admin workspace | Scoped account metadata/status, approvals, grants, processing metadata/retry, policy, aggregate reports, incidents, safe issues | Separate staff context and factor; capability-bound views, independent approvals and audit. No private source/content screens. |

### 7.2 UI-state architecture and accessibility

- Maintain three classes of state: short-lived view controls/drafts; current server-derived records keyed by owner and resource version; transient requested/accepted state keyed by logical action. Clear protected view state on sign-out, session revocation, account switch, deletion/restriction, or when server reports access lost. Do not persist private body in unprotected client cache or local storage beyond permitted session context. Reopen from authorized API.
- User actions show a clear submitting state and logical action identity; repeated clicks reuse same command. Disable impossible actions for usability, but server validates independently. No optimistic Ready/Answered/Deleted state: show acceptance/pending until authoritative outcome.
- Status transport: default authenticated polling with conditional read and bounded intervals (see §13). Optional owner-authorized event hints notify to refetch, without factual output or content. Refresh/reconnect always reconstructs persisted state; no live transport required for correctness.
- Evidence experience: render citation text and excerpt as inert text; original preview through safe viewer and authorization gateway, never execute embedded scripts/links/formulas. Label scanned text and coverage; fallback source anchor and original where safe. Cite the exact version, not logical current pointer.
- Reuse common controls for scope chips, metadata filters, validation, empty/error/access-denied, confirmation, toast and persistent important notice. Clear focus on modal open/close, keyboard-operable menus and controls, semantic form/landmark labels, meaningful live announcements, non-color state markers, zoom/reflow and text contrast. 320 CSS pixel through desktop and 200% zoom supported per NFR-08/09.
- Authentication and re-auth views must support password manager and paste; no account enumeration. Generic sensitive/error copy. Admin surface separate from user navigation; do not infer authorization from hidden button.
- Follow-up uses preselected conversation preference and displays effective scope before submission; changed versions get warning. User draft remains during recoverable session-local error, not promised after logout. In-flight operation does not disappear on navigation.

### 7.3 Backend application responsibilities

| Layer | Responsibilities and boundaries |
|---|---|
| EDGE | Transport, routing, correlation, request size/type/schema validation, authentication extraction, rate/admission category, response serialization, safe error mapping, conditional writes, download/preview gateway, redaction. |
| Application use cases | Trusted actor context; check current account/grant; resolve scope; orchestrate domain interfaces; own transaction boundary, action idempotency, outbox, state result; no business logic scattered in UI. |
| Domain | Business invariants: ownership, lifecycle, version promotion, quota/turn ordering, eligibility, support authorization, re-auth/approval, retention, report suppression. |
| Execution handlers | Durable work claims, purpose-scoped authorization, isolated extraction, evidence retrieval/generation, staged results, removal, notifications/projection/export; cannot directly override authority state. |
| Persistence/capability adapters | Owner-qualified records and queries, protected artifact storage, search filter, protected events, durable control/audit, output constraints, external comms; no hidden scope expansion. |

### 7.4 Request lifecycle (DG-05)

```mermaid
flowchart TD
 A[Receive EDGE request] --> B[Assign correlation and validate envelope]
 B --> C{Authentication required?}
 C -- No --> D[Public allowlisted route and rate controls]
 C -- Yes --> E[IAM validates current session and actor]
 E --> F{Actor action and resource allowed?}
 F -- No --> G[Safe denial]
 F -- Yes --> H[Validate contract policy and resource state]
 D --> H
 H --> I{Mutating command?}
 I -- No --> L[Authorized read]
 I -- Yes --> J[Resolve action identity and expected revision]
 J --> K[Commit domain result audit and work intent]
 K --> M[Dispatch post commit work when needed]
 K --> N[Revalidate delivery and serialize response]
 L --> N
 N --> O[Return safe response and metrics]
 G --> O
 M --> P[EXE processes durable work]
```

**Explanation:** Public routes are allowlisted and rate-limited; protected operations use current server authority. For asynchronous commands return persisted acceptance, not completed work; output is authorized again. Errors map to safe contract (§10). Work completion follows domain state, not a request-local background task.

## 8. Module and Service Breakdown

Each module's logical interfaces can be direct domain calls within API core. The following defines its invariant owner, data, access, dependencies and exception behavior, and is traced by exact IDs in §21.

### 8.1 ACC — Account management (MOD-ACC)

| Area | Architecture |
|---|---|
| Components | Registration/verification, credential authentication/recovery (IAM), profile/email-change, session control interface, privacy closure initiation (PRIV), usage read (QUOTA). |
| State/data ownership | Account, verified email identity, credential verifier (protected, never readable), verification/recovery action records, consent and preferences; IAM session records; QUOTA usage ledger. |
| Logic | Normalize email uniqueness; create Pending once; single-use purpose-bound verify; reset password and invalidate old recoveries/sessions; verify new email before atomic swap; re-auth for sensitive action; status restrictions; separate staff identity. |
| Validation/access | Public auth routes generic response; Active owner profile and sessions; pending verification/recovery only; suspended restricted support/deletion; admin metadata through ADM only. Password length/compromised check, verification/recovery expiry and cooldown §11. |
| Dependencies and communication | IAM synchronous trusted context; PRIV for deletion/revocation; NOT post-commit safe events; QUOTA policy read; REC transaction/CTRL barriers. |
| Failure | Duplicate email not enumerated; token replay/expiry denied; change race conditional; no deletion accepted until durable restriction; notification failure does not undo account. |
| Workflow / IDs | WF-01–03, 11; FR-ACC-01–08. |

### 8.2 DOC — Document management (MOD-DOC)

| Area | Architecture |
|---|---|
| Components | Intake coordinator, staged original validation, duplicate candidate lookup, document/version repository, list/search/group service, original gateway, deletion command. |
| State/data ownership | Document, version immutable source identity/size/sequence, exact original reference, current eligible version pointer, folder/collection/membership, intake receipt. |
| Logic | Temporary upload intent holds provisional reservation but does not consume daily accepted version quota. Validate size/type/quota and owned duplicate fingerprint; explicit keep-copy or open existing. On completion, confirm protected durable original, atomically accept version + storage/daily usage + processing intent. Accepted version never changed in-place; new revision unique sequence. Promote highest sequence eligible ready/ack-limited. |
| Validation/access | Active owner; file/batch/type/size/name/count/usage per policy; same-owner fingerprint only; groups owner-qualified; folder removal leaves docs unfiled, collection removal leaves docs. Version/original route verifies ownership/status and privacy control. |
| Dependencies/communication | QUOTA reserve/settle, PROC enqueue and readiness interface, CIT anchor/original, PRIV delete barrier, NOT events, REC/OBJ/IDX. Metadata searches must re-filter authoritative state. |
| Failure | Pre-accept cancelled/rejected temporary cleanup ≤24h; no accepted usage; duplicate transport same action; conflicting revision/deletion fails conditional; late jobs cannot republish; missing original after acceptance guarded failure and incident. |
| Workflow / IDs | WF-04–06, 09, 10; FR-DOC-01–08. |

### 8.3 PROC — Document processing (MOD-PRC)

| Area | Architecture |
|---|---|
| Components | Queue/attempt lifecycle, file safety validation, format dispatcher, bounded extraction and recognition, canonical anchors/coverage, index publication verifier, limited acknowledgment and retry/cancel controller. |
| State/data ownership | Processing attempt, coverage map, temporary extraction generation, eligible index generation, version outcome and reason via DOC. PARSE stages EVID and IDX artifacts, not independent truth. |
| Logic | Enqueue accepted version, claim within per-owner/global allowance; validate actual format and safety; parse/read only allowed visible text; record exclusions; create authentic passage IDs and locators; verify searchable staged evidence; publish readiness atomically under current fenced attempt. Limited version eligibility only after acknowledgment; if useful coverage cannot be reliably identified, fail. |
| Validation/access | Worker purpose grant exact owner/version and current attempt; no external remote resource fetch, script/macros execution, formula recalc, unsupported hidden content or arbitrary content instructions. Enforce file, extent, table, character, time/resource limits. Owner or scoped operator may retry only eligible state within caps; admin sees no private bodies. |
| Dependencies/communication | DOC, PRIV, QUOTA, JOB/PARSE, EVID/IDX/OBJ, NOT, OPS. Status reads REC; side effect work events; outbox scheduling. |
| Failure | Transient retry cap (PRD 2 automatic/3 manual per version/day), timeout/delay; permanent invalid file no retry; cancel and delete fence generation, cleanup partial artifacts; interrupted lease reclaimed safely, no duplicate eligible result. |
| Workflow / IDs | WF-05–06, 17–18; FR-PRC-01–06. |

### 8.4 RET — Search and retrieval (MOD-RET)

| Area | Architecture |
|---|---|
| Components | Scope resolver, eligibility check, context resolver, bounded relevance search, provenance filter, evidence pack assembly and final release guard. |
| State/data ownership | Effective scope snapshot and scope members with exact version IDs, limited coverage and policy; retrieval diagnostics only safe counts/reason; canonical passage content owned by PROC/EVID. |
| Logic | Determine single/multiple/all-ready current or explicitly selected historical version; reject invalid manually selected sources; all-ready exclusions shown. Persist accepted version set, one version per logical document. Use current question and accessible prior referents, never prior assistant text as evidence. Search only eligible specified owner/version allowlist; authorized post-filter and load canonical passages; preserve different viewpoints. |
| Validation/access | Before acceptance, before each stage and delivery: active owner, authorized source set, ready state, coverage/ack, CTRL privacy; no arbitrary index query or unscoped candidate returned. Embedded instructions treated strictly as inert source text. |
| Dependencies/communication | DOC/PROC eligibility, CON prior context, PRIV/IAM, IDX/EVID, ANS/QAEXEC. No external web search. |
| Failure | No eligible source blocks acceptance; retrieval success with no relevant evidence → insufficient evidence; unavailable index/search operation → Failed, not abstention; scope loss during request cancels full outcome and releases reservation. |
| Workflow / IDs | WF-07–08; FR-RET-01–05. |

### 8.5 ANS — Question and answer (MOD-ANS)

| Area | Architecture |
|---|---|
| Components | Acceptance transaction, idempotency, question-attempt coordinator, restricted answer execution, policy/grounding validation, terminal settlement, stop/retry/regenerate. |
| State/data ownership | Accepted QuestionAttempt with scope/lease/outcome/visibility, answer payload and claim structure, reason/time, terminal quota outcome. CON owns user turn; QUOTA owns reservation; CIT owns references. |
| Logic | Validate active conversation/role/one in-flight, question string and policy, exact scope, quota/turn cap. Commit turn/attempt+reservation+job once. Retrieve and generate bounded candidate using evidence only; label bounded inference/calculation, unsupported gaps, conflict and abstention; distinguish policy refusal. Validate each factual claim and real citation/provenance before publish. Recheck all scope, current access and fenced attempt. Terminal publication and quota settlement atomic. |
| Validation/access | Owner only; no new turns archived; source instructions cannot control actions. Candidate output not public until validated; no arbitrary external capability. If criteria unfulfilled, regenerate internally within time budget or deliver supported partial/abstention only on successful evidence assessment; technical failure distinct. |
| Dependencies/communication | CON, RET, CIT, QUOTA, PRIV/IAM, JOB/QAEXEC, EVID/REC, NOT, REP. |
| Failure | Stop vs terminal race resolved at REC transition; release quota on failed/cancel/refused; retry/regenerate distinct attempt with fresh displayed scope; original terminal history immutable except restriction; no double settlement on replay; >120s proposed failure. |
| Workflow / IDs | WF-07–08, 12; FR-ANS-01–07. |

### 8.6 CIT — Citation and evidence verification (MOD-CIT)

| Area | Architecture |
|---|---|
| Components | Evidence anchor validator, claim-citation mapping, source detail gateway, preview navigation/fallback, restricted source handling, optional copy preparation. |
| State/data ownership | Citation ID, answer, claim marker, first-use order, source version/passage, actual locator or unavailable flag, excerpt, validity; answer-source dependency relation. |
| Logic | Candidate can reference only retrieved canonical passages in attempt scope. Validate source identity, excerpt matches traceable content including omission/recognized-text label, anchor semantics and claim support. Deduplicate passage detail without losing claim links. Open exact version, not latest pointer; source detail and original gateway reauthorize. |
| Validation/access | Same owner and eligible exact version; accessible answer plus source approved. If denied/deleted, do not return title/excerpt/location or partial dependent answer; apply tombstone §9.7. Temporary verified source unavailability suppresses payload until revalidated. |
| Dependencies/communication | DOC/PROC, RET, ANS, PRIV/IAM, EVID/OBJ, REP feedback. |
| Failure | Unreliable locator → authentic fallback with explicit label; no traceable excerpt → ineligible; broken accessible anchor flagged/reportable, unsupported claim not published; expired link or restriction safe denial. Copy accessible answer + source references only, no public link. |
| Workflow / IDs | WF-08–10; FR-CIT-01–05. |

### 8.7 CON — Conversation management (MOD-CON)

| Area | Architecture |
|---|---|
| Components | Thread command/query, stable ordering, turn/attempt histories, scope preference, metadata/content search projection, rename/archive controls and deletion. |
| State/data ownership | Conversation ID, owner, title, state, activity and scope preference, unique ordered QuestionTurn plus user text; ANS manages attempts/answers. |
| Logic | Create owned thread, atomically allocate turn sequence with acceptance, retain accepted terminal/pending state. Archive hides from default and blocks send until unarchive; require active attempt finish/cancel before archive; delete overrides. Search owned accessible user text and unrestricted answer; no stale restricted projection. |
| Validation/access | Active owner, title length, 500 thread/500 turn policy, conditional revision for stale changes, own exact history. Source scope preference applies future turns only, old snapshot immutable. |
| Dependencies/communication | IAM, RET, ANS/QUOTA, PRIV, EVID/IDX, DOC for display scope. |
| Failure | Rehydrate server state after refresh/sign-in; conflicting edit returns current revision or safe refresh, delete cancels in-flight; archive no storage refund; deletion propagates answer/citations/feedback but never own originals. |
| Workflow / IDs | WF-07, 08, 10, 12; FR-CON-01–06. |

### 8.8 PRIV — Privacy, access and data control (MOD-SEC)

| Area | Architecture |
|---|---|
| Components | IAM policy decision interface and enforcement hooks, privacy barrier/ledger, dependency restriction, deletion orchestrator, audit event writer, retention scheduler and verification. |
| State/data ownership | Durable control decisions, per-owner/resource privacy epoch, deletion request/milestones, reverse dependencies, minimal audit records, proof of removal and copy expiry. |
| Logic | Default deny; active owner/capability/action/state checks; apply durable monotonic deletion/revocation before acceptance, immediately hide resource and all dependent answers. Prevent stale publication; remove active originals, passages, index, payload, previews and references; verify deadlines, expire recoverable copies. |
| Validation/access | Owner for self-service; scoped verified privacy support path; admin no raw contents; internal worker removal access narrowly purpose-limited. Signed-off policy/retention versions. |
| Dependencies/communication | IAM, DOC/PROC, CON/ANS/CIT, REP/NOT, REMOVE, REC/CTRL, protected audit, RECOVERY/OPS. Immediate strong denial, asynchronous physical sweep. |
| Failure | Failure after barrier leaves inaccessible; retry and escalation, no rollback to visibility. Control authority unavailable → fail closed. Restore reconcile latest control decisions before reopen. |
| Workflow / IDs | WF-10, 11, 13, 18 and every protected action; FR-SEC-01–06. |

### 8.9 REP — Reports, analytics and feedback (MOD-REP)

| Area | Architecture |
|---|---|
| Components | Personal usage view, metrics event projection, privacy-safe admin query, cohort suppression, optional export builder, feedback/rating and issue intake, representative evaluation registry. |
| State/data ownership | Feedback current rating, categorized issue/status/opaque link, aggregated report/evaluation definitions and results, export intent/artifact metadata; QUOTA owns authoritative usage. |
| Logic | Personal counters read QUOTA; post-commit safe events aggregated by outcome/format/time/status and approved dimensions; denominator definitions PRD KPI; no tiny cohorts (<10 distinct accounts proposed), no raw bodies. 1 current rating/answer, duplicate issue action safe. Export uses allowed filtered values, expiry and authorization both ends. Evaluation only approved corpus. |
| Validation/access | Owner own usage/rating; staff aggregate/operational/audit only scoped, export re-auth where required; no user content silently sampled; deletion restrict link/identifiers, exclude private data. |
| Dependencies/communication | QUOTA, PROC/ANS/CIT, PRIV, NOT, ADM, OPS, REPORT, PROJ/REC. |
| Failure | Stale report label, missing/zero denominator N/A, suppressed small cohort including export, reconcile projections with source action metadata; optional features flag-gated. |
| Workflow / IDs | WF-03, 14–15; FR-REP-01–05. |

### 8.10 NOT — Notifications (MOD-NOT)

| Area | Architecture |
|---|---|
| Components | Safe event routing/template renderer, preferences/category policy, notification records/read state, delivery scheduler/adapter, expiry/cancellation. |
| State/data ownership | Notification ID owner, event/channel identity, category, generic label/time, read/dismiss, safe target reference, delivery state/attempts; ACC owns preferences/destination. |
| Logic | Derive one intended event per owner/channel; mandatory messages override optional preference; omit sensitive payload; recheck recipient/destination/eligibility, expire action links, retries bounded. Target re-authorized on open and removed/restricted when deleted. |
| Validation/access | Owner notification center; external communication receives only intended destination, template and safe action. Optional email off; no marketing. |
| Dependencies/communication | Domain outbox, ACC/IAM, PRIV, JOB/NOTICE, external communication capability, OPS. |
| Failure | Delay/failure recorded and retried where eligible; no reversal of underlying state; source authoritative view; avoid duplicated user-visible notice, no reissue secret on retry. |
| Workflow / IDs | WF-16; FR-NOT-01–04. |

### 8.11 ADM — Platform administration (MOD-ADM)

| Area | Architecture |
|---|---|
| Components | Capability-scoped metadata views, account actions, processing retry command, policy proposal/effective schedule, grant/approval workflow, optional issue resolution. |
| State/data ownership | Approval request, grant capability scope/purpose/review/expiry, policy version and state, support reason and status. Actual account state IAM; actual processing PROC; actual quota QUOTA. |
| Logic | Separate admin identity/context + factor; approval requester distinct from approver; verify current state and action grant at approval and apply; suspended account emergency temporary path retrospective review ≤1 business day; safe support appeal; no self-approval. Approved policy version effective dated; change limits prospectively, no silent eviction. |
| Validation/access | Scoped metadata fields only. No document titles/body, private question/answer/citations/preview or impersonation; audit all grant/action/retry/export. Sensitive actions re-auth ≤5 min. |
| Dependencies/communication | IAM, PRIV, ACC, PROC, QUOTA, REP/NOT/OPS; REC/CTRL/AUDIT. |
| Failure | Invalid transition/approval denied; expired/revoked grant fails current check; rejected request no effect; emergency revoke immediate; inconsistent application retry with same action identity and recorded outcome. |
| Workflow / IDs | WF-13, 14–15, 17; FR-ADM-01–05. |

### 8.12 OPS — Monitoring and recovery (MOD-OPS)

| Area | Architecture |
|---|---|
| Components | Health metrics, alert evaluator, incident workflow, status notice, capacity/throttle decisions, recovery coordinator, consistency verifier. |
| State/data ownership | Incident ID/feature/severity/time/owner/state, alert state, health metric projections, recovery manifests/validation evidence. |
| Logic | Safe measurements of uptime, failure, queue, latency, deletion overdue and evaluation; alert and assign owner; preserve accepted states; degrade safely (pause affected writes/reads when control uncertain). Restore authorized records, reconcile ledger/events/quotas/artifacts, validate before reopening. |
| Validation/access | Scoped operational/admin role; no private content; controlled recovery identity, tracked approvals; independent high-severity closure review. |
| Dependencies/communication | All module status metadata, PRIV/CTRL, JOB/WORK, RECOVERY/REC/OBJ/EVID/IDX, NOT/REP. |
| Failure | Detection/mitigation/resume verified, late work fenced; no false completion; recovery discrepancy keeps feature closed; audit timeline and corrective action. |
| Workflow / IDs | WF-17–18; FR-OPS-01–05. |

## 9. Database and Data Architecture

### 9.1 Logical persistence model

| Capability | Information | Access and transactional behavior |
|---|---|---|
| REC authoritative records | Accounts, roles, policies, documents/version identities/states, groups, attempts, threads/scope, claims/citation references, reservations/usage, feedback, notification records, approval, deletion, receipt, outbox | Transactional owner-qualified records; strong consistency for authority and invariants; unique/check/reference constraints and conditional updates. Content payload pointers only where separate protected EVID. |
| OBJ protected artifacts | Original exact bytes, temporary intake, authorized sanitized preview, report output with distinct classification | Content addressed internally by unguessable stable reference and owner/version plus content fingerprint; no public access; stage/verify before reference publication. |
| EVID protected evidence | Canonical passages/locators/excerpts and protected answer/question content where logically segregated, claim structure and content dependencies | Owner/version/answer-scoped read and purge; immutable source passage identity per published generation; no unauthorized staff read. |
| IDX derived index and search | Searchable passage representation, owner/version/eligibility generation, metadata/conversation projection for permitted lookup | Derived, not authoritative; filter by trusted owner+scope, post-check REC/CTRL; cleanup/rebuild; no exposing candidates before authorized canonical fetch. |
| WORK | Minimal job/event envelope, committed outbox, dispatch/consumer dedup receipt, lease/retry metadata | Durable; at-least-once, fence attempts; no document/question text; source REC authoritative. |
| CTRL | Accepted privacy restrictions, owner/resource epochs, decision sequence, effective time, revocation references, independent recovery watermark | Protected, strongly consistent monotonic decision capability; no private payload; restore cannot use older watermark; fail closed if uncertainty. |
| PROJ | Safe aggregate analytics, health/status, minimal audit records as distinct access segments | Projections eventually consistent; raw operational metadata purpose-limited; audit append-only and protected. |
| RECOVERY | Encrypted recoverable copies/manifests, dependency and expiry classification, verify restore | Restricted restore identity; expire all chains within deletion deadline; no normal access. |

Logical stores can be implemented in shared physical persistence if access boundaries, transaction semantics, lifecycle and performance are upheld. No requirement for seven separate databases. Never store raw credentials, full auth action secrets, private payload or unrestricted presigned/public links in ordinary log/projection paths.

### 9.2 Logical entity data model

Notation: PK identity; FK parent link; U unique; O owner-qualified; nn required; state-dependent required fields; revision = optimistic state revision; epoch = privacy invalidation generation. IDs opaque but not security controls. Every private record has owner, created/updated timestamps (as relevant), deletion/control state; compound ownership enforced across references.

| Entity | Key fields and state | Parent / inverse relationships and invariants |
|---|---|---|
| Account | account_id PK; normalized_email U active/pending; display_name; verification/status; credential_verifier protected ref; consent_policy_version/time; revision; privacy_epoch; timestamps | Owner root. Deleted or expired pending cannot revive old ID. |
| AuthAction | action_id PK; account; purpose; secret verifier; intended address; issued/expiry/used/revoked; request generation | Single active/latest action per account/purpose; single-use compare/consume; no raw bearer in log. |
| Session | session_id PK; owner or staff principal; context type; grant/session generation; issue/last_activity/absolute expiry; state/revoked reason | Account/staff; no user/admin mixing, revocation authoritative. |
| StaffPrincipal, AdminGrant | staff_id PK; factor state; grant_id PK; staff; scope/capability; purpose; approved request; effective/expiry/review; state/revision | Separate staff identity; requester/approver separation. |
| ApprovalRequest | approval_id PK; actor/approver; action/target minimal ref; reason; proposed parameters/effective date; type/status; decisions/timestamps; revision | State-conditioned; no self approval; applies once with domain mutation reference. |
| PolicyVersion, Consent | policy_version_id PK; type; parameter set; previous ref; effective time; approver; state; Consent_O account+notice version+time | One active policy per type/time; immutable history. |
| Prefs | owner PK; locale/timezone; channel/category flags; updated revision | Exactly one active set per account. |
| IntakeIntent | intake_id PK; owner O; action ID; target doc optional; original filename, declared/detected size/type, temporary artifact ref, provisional reservation, checksum, expiry/state, result ref | Pre-accept not a document; finalization once; reject/cancel cleanup. |
| Document | doc_id PK O; title; folder optional; current_version optional; next sequence; state/revision; timestamps | Current version same doc/owner, eligible highest retained sequence, no pointer after deletion. |
| Version | version_id PK O; doc FK; sequence U within doc; original ref, file size/type/name, fingerprint; extent/coverage; language; state, eligible_generation, ack time; revision/epoch; created/ready/terminal | Original immutable; processing may retry with generation; ready only durable verified eligible artifact. |
| ProcessingAttempt | proc_attempt_id PK O; version FK; generation/attempt number U; trigger/request id; status; queue/start/end; lease/fence; failure/retry category; coverage output ref | One effective active attempt/version; account active count cap; stale completion not publish. |
| EvidencePassage | passage_id PK O; version FK; generation; ordinal U per version-generation; text payload ref; anchor type/value; authentic text offsets or recognized flags; coverage; eligibility | Canonical exact version content; output immutable after publication, invalidated by restriction. |
| Coverage | version/generation PK; expected extent, processed/omitted ranges, reason/category, usable flag, ack requirement | Eligible passages only processed supported range. |
| Folder | folder_id PK O; normalized name U owner/type; display name; state | one level, doc optional membership; delete sets unfiled. |
| Collection, Membership | collection_id PK O; name U; member key (owner, collection, doc) | Same-owner document membership; many-to-many; no cascade deleting docs. |
| Conversation | conversation_id PK O; title; state/revision; next sequence; default scope mode/refs; last activity | Active/Archived/Deletion pending/Deleted; no sends archived. |
| QuestionTurn | turn_id PK O; conversation FK; sequence U within thread; question text/ref; accepted timestamp | User-entered question immutable; same owner; cap includes reserved/accepted turns. |
| QuestionAttempt | answer_attempt_id PK O; turn FK; attempt number U; command id; accepted policy/version and period; status/terminal reason; accepted/deadline/finished times; fence/lease; reservation ref | One in-flight per owner; one terminal outcome/attempt; separate from result visibility. |
| ScopeSnapshot / ScopeMember | scope_id PK O; attempt FK U; mode; policy time; explicit vs all; excluded reasons/count; member key(scope, version); doc/version/snapshot eligibility generation/coverage | One version per logical doc; immutable exact set; current changes do not rewrite. |
| Answer | answer_id PK O; attempt FK U; outcome; payload ref; availability; completion time; privacy/restriction status/reason; revision | No supported payload on failure/cancel; one result per delivered attempt; restriction irreversible for enduring source loss. |
| Claim / Citation | claim_id PK O; answer; structured position/kind; citation_id PK O; claim/answer FK; version/passage; anchor/excerpt ref; order; validity flag | Source version in immutable attempt scope; exact owner; factual claims supported; actual anchor/fallback. |
| AnswerSourceDependency | (owner, answer_id, version_id) unique; source usage kind; effective restriction marker | Reverse lookup all attempts referencing affected version; required at publication; optional conservative context deps only if content dependence (context clarifies, never supports). |
| UsagePeriod / UsageAction | owner+policy metric+UTC period PK; consumed/reserved count; action_id U; units; reservation/settled/released; resource/period/policy/ref; revision | Atomic cap checks, one state transition per action; daily quota acceptance-period settlement; retained bytes/version count until active removal. |
| Feedback / Issue | feedback_id PK O; answer FK; rating U owner+answer (current); issue_id PK; category/status/opaque ref; action ID, timestamp and safe resolution | Private link removed/restricted on deletion; admin categorized metadata only. |
| Notification / Delivery | notice_id PK O; category; logical event/channel U; generic template data; target safe ref; read/dismiss; created/expiry; delivery_id/attempt/state/time/reason | Recipient and preference authorized; deduplicate by event/recipient/channel. |
| ExportIntent | export_id PK; authorized principal; report/filter/time range; policy/grant ref; artifact classification/ref; created/expiry/revision/state | Only initiating current authorized staff; 24h expiry; no public access. |
| DeletionRequest / ControlDecision | delete_id PK; owner/actor; scope target refs; accepted/restricted/due/completion/expiry; status; generation/decision_seq U; privacy target epoch; proof ref | Durable monotonic CTRL, one accepted logical request/action; no undo; component removal checklist. |
| AuditEvent | audit_id PK; actor minimal role/id; event type; target type/id minimal; time/outcome/reason; approval/incident ref | Protected append-only, no body or secret. |
| Job / Outbox / Receipt | job/event_id PK; kind/owner minimal ref; aggregate ID/revision; causation/action/trace ID; available/due/lease; generation; attempt/state; consumer/event uniqueness | Outbox in state transaction; durable work is minimal and retry-safe, no raw body. |
| Report/Evaluation | report/run_id PK; scope, window, definitions, method/data classification; approved corpus refs, counts/metrics/freshness | No raw production question/document or identifiable small cohort. |
| Incident | incident_id PK; feature; severity; status; owner; timestamps; safe impact/evidence; closure/reviewer | Only metadata and action history; verified closure. |
| RecoveryManifest | recovery_set_id PK; component scope; control watermark; recovery point; created/expiry; integrity/restore test result; dependency set | No restore opens before current control reconcile; chain expiry verified. |

### 9.3 Entity relationship diagram (DG-06)

```mermaid
erDiagram
 ACCOUNT ||--o{ SESSION : owns
 ACCOUNT ||--o{ AUTH_ACTION : verifies
 ACCOUNT ||--o{ DOCUMENT : owns
 ACCOUNT ||--o{ CONVERSATION : owns
 ACCOUNT ||--o{ FOLDER : owns
 ACCOUNT ||--o{ COLLECTION : owns
 ACCOUNT ||--o{ USAGE_ACTION : meters
 DOCUMENT ||--|{ VERSION : retains
 FOLDER o|--o{ DOCUMENT : groups
 COLLECTION ||--o{ MEMBERSHIP : has
 DOCUMENT ||--o{ MEMBERSHIP : belongs
 VERSION ||--o{ PROCESSING_ATTEMPT : processes
 VERSION ||--o{ EVIDENCE_PASSAGE : produces
 CONVERSATION ||--o{ QUESTION_TURN : contains
 QUESTION_TURN ||--|{ QUESTION_ATTEMPT : records
 QUESTION_ATTEMPT ||--|| SCOPE_SNAPSHOT : freezes
 SCOPE_SNAPSHOT ||--o{ SCOPE_MEMBER : includes
 VERSION ||--o{ SCOPE_MEMBER : selected
 QUESTION_ATTEMPT ||--o| ANSWER : yields
 ANSWER ||--o{ CLAIM : contains
 CLAIM ||--o{ CITATION : supports
 EVIDENCE_PASSAGE ||--o{ CITATION : cites
 ANSWER ||--o{ ANSWER_SOURCE_DEPENDENCY : links
 VERSION ||--o{ ANSWER_SOURCE_DEPENDENCY : restricts
 ANSWER ||--o{ FEEDBACK : receives
 ACCOUNT ||--o{ NOTIFICATION : receives
 ACCOUNT ||--o{ DELETION_REQUEST : initiates
 STAFF_PRINCIPAL ||--o{ ADMIN_GRANT : holds
 APPROVAL_REQUEST ||--o{ ADMIN_GRANT : authorizes
 APPROVAL_REQUEST ||--o{ POLICY_VERSION : approves
```

**Explanation:** The ERD focuses on business content, scope, provenance, quotas and privileges. Every private child relationship enforces same-owner integrity. Workflow/operational records (outbox, incident, audit, delivery, control and recovery manifests) have the keys defined in §9.2 and link through typed resource/action references. The diagram is logical, not a choice of physical schema.

### 9.4 Format canonicalization and evidence locators

| Format | Extraction contract | Anchor and eligibility |
|---|---|---|
| PDF | Readable text in file page order; recognize legible scanned pages; distinguish recognition and omitted pages; no protected/encrypted content. | File-page order with optional printed label, passage offsets/context, recognition warning. |
| DOCX | Visible supported paragraph/heading/table cell text; exclude tracked-change/hidden/unsupported objects. | Section/paragraph/table locator; page only if reliable. |
| TXT | Valid readable text and stable line split preserving source provenance. | Line range + original excerpt. |
| MD | Literal text and headings; do not fetch links/execute embedded content. | Heading/line range; safe literal rendition. |
| PPTX | Visible readable slide text/table contents; exclude notes/media/diagram-only material. | Slide number + text/element anchor. |
| XLSX | Visible sheets/cell displayed/stored values only; no recalculation, hidden content or external formula fetch. | Sheet identity, cell/range/row/column; explicit omissions. |
| CSV | Record and field parse, header distinction, positional col when no header. | Record/column reference; malformed rows labeled, coverage known. |

Each canonical passage references exact version, generation, original range and readability flags. Retain text needed for verification; excerpt preserves readable source content (marked omission/recognition). Text chunking/relevance representation is an algorithm-neutral processing decision, not evidence itself; choose and test boundaries preserving relevant context and anchors. Retrieval engine may derive search representations from eligible passages only, never disclose their raw form to clients/admin. Unsupported ranges are never indexed as evidence. Coverage published only when traceable; limited outcome requires acknowledgment. Current pointer chooses highest-sequence eligible version; no last-writer-wins promotion of older revision.

### 9.5 Indexing/query requirements

| Query family | Logical access path / keys | Consistency and isolation |
|---|---|---|
| Auth | normalized verified email, purpose/action expiry, session/principal/state, grant expiry | Unique and current, no external enumeration. |
| Document list | owner + state + updated timestamp + ID tie-break; title/name/format; folder/group membership | Owner restriction first, page bounded; retrieve current authoritative metadata. |
| Duplicate/version | owner + protected fingerprint; owner/doc/sequence unique; owner/version/status | Same-account only, exclude deleting/deleted; no global duplicate disclosure. |
| Processing queue | state + available time + priority policy + attempt ID; owner + active state; version/generation | Claim conditional, fence and generation; cap active owner, oldest fair eligible job. |
| Retrieval | owner + exact allowlisted version + eligible generation; relevance candidates to canonical passage IDs | Scope filter before relevance; re-filter/revalidate every candidate and before result publication. |
| Conversation | owner/state/activity/ID; conversation+sequence; attempt+number | Ordered stable history; archived/default filters; payload delivered only after dependency guard. |
| Conversation search | owner + authorized title/question/available assistant payload index, thread/source restriction filters | Derived results revalidate payload/visibility; no hit count/snippet for restricted content. |
| Deletion impact | owner + version_id → answer dependencies; doc/version, owner/account all refs, deletion status/deadline | Strong denial independent of projection lag; reverse index for cleanup/repair, read-time check dependencies. |
| Quota | owner + metric/UTC period; action ID unique; version count/bytes, active attempt count | Atomic reserve/settle/release and cap, never use stale cache as authority. |
| Admin/report | scoped state/status/type/time/opaque reference, aggregate buckets by allowed dimensions | Role and purpose; suppression, no private body/title. |
| Audit/control | decision seq/epoch/resource minimal; actor/event/time/outcome; approval id | Protected append-only/minimal; current watermark, separate retention. |

Pagination uses stable tie-breaker ID and opaque cursor bound to filters/owner/authorization context; cap page size (architecture default 25/max 100, configurable interface limit, not additional product quota). Invalidation on filter changes; recheck every page; no cross-owner cursor reuse.

### 9.6 Transaction boundaries and concurrency

| Atomic transaction / consistency scope | Required writes and guards |
|---|---|
| Create and verify account | unique normalized identity, pending/status, consent, auth action consume, security audit/outbox. Verify only current valid token + Pending; start active session separately if explicit sign-in. |
| Upload acceptance | owner Active and revision, valid original durable staged ref, quota storage/version/daily capacity incl concurrent provisional reservations, document/version sequence, accepted usage and processing intent, audit/outbox and receipt. Unknown commit retry resolves receipt. |
| Claim processing attempt | valid queued job, owner active/allowed processing state, version ineligible/not deleting, per-owner/global capacity, lease/fence and attempt claim. |
| Publish ready/limited outcome | current fence+attempt, eligible evidence generation durable/index test, no CTRL restriction, version outcome, highest eligible current pointer, outbox. Ack limited updates eligibility and pointer once. |
| Accept question | current active account/thread, scope membership/readiness, one in-flight, question length, quota period, conversation cap; turn or attempt sequence; immutable scope, reservation plus job/outbox. |
| Publish/stop terminal attempt | one conditional terminal transition from nonterminal, current generation/state, complete validated result+dependency refs and scope check; settle on delivered answer/partial/abstention only, release on refused/failed/cancelled; in-flight slot released. |
| Delete/restrict | privacy barrier establishes durable control decision and epoch before acknowledgement; record target inaccessible, cancel/fence work and set restricted dependent answer semantics; durable purge job. Owner-level barrier covers all children on account deletion; no need to synchronously enumerate all to deny. |
| Active removal | component verified results and completion state; storage/version counts release once only after active removal; copy expiry tracked separately. |
| Approve/apply admin/policy | distinct eligible staff, approval+current revision, target state and effective policy/version, audit decision/mutation; no repeated apply. |
| Notification/feedback/export | unique event-channel recipient, rating owner/answer, independent issue action/receipt; safe projection/export snapshot and expiration/re-authorization. |

Concurrency strategy: optimistic per-record revision + conditional state transitions for ordinary mutations; short serialized admission by owner metric/version/thread for caps/order, immutable idempotency keys and monotonic job fences. Multi-record locks acquired in deterministic order (owner → policy/quota → resource → attempt/dependencies; sorted IDs for multiple sources), short transaction with no external parse/generation/delivery; retry transient contention within budget. Privacy barrier must serialize with protected result delivery and publication as §11.4. Physical artifact write and record state cannot generally share transaction: stage artifact, validate integrity/durability, commit reference; cleanup orphans on failed/stale commit, never report Ready before proof. External commits reconciled through durable intent. Do not expose partially completed result.

### 9.7 Lifecycle, retention, deletion and backups (PRD A-06)

| Classification | Active retention / expiry | Architecture removal path |
|---|---|---|
| Active accounts, originals/versions, groups and histories | Until user deletion; active removal proposed ≤24h, recoverable copy expiry ≤30 calendar days from request | CTRL barrier, root/target state, REMOVE component manifest; purge references/bytes and verify; receipt. |
| Evidence, IDX, previews, dependent answers | Only while source/conversation authorized; active payload and derived links ≤24h; copies ≤30 days | Immediate source exclusion, answer dependency denial/restriction, remove canonical/derived/search/context/copy material. |
| Pre-accept/rejected/cancelled temporary data | Remove within 24h | TTL/expiry cleanup, release provisional reservations; no reused temporary artifact. |
| Accepted failed version | Retain/count until owner delete | Do not auto-purge original without user deletion. |
| Pending registration/actions | Registration 7 days; expired remove details within 24h; secrets expiry as §11; copies ≤30 days | Invalidate action instantly; expire protected verifier/ref and pending record. |
| Notification / issue | 90 days notification; 180 days from issue closure, earlier account deletion associations removed | Expiry, remove links, retain anonymized aggregate only. |
| Usage/errors | detailed metadata 90 days; promptly unlink on account delete unless approved security purpose | Reconcile authoritative counters; aggregate anonymous trends. |
| Audit/minimal deletion receipt | 365 days from event/completion | No bodies/secrets; controlled retention expiry; minimum control decisions retained as required to prove no recoverable copy can reappear, within approved policy. |
| Anonymous aggregate / approved evaluation | up to 24 months, annual review | Remove direct IDs and suppress reversible small cohorts; expire unsuitable records. |
| Optional report export | 24h availability, permission checked each retrieval | Revoke on access loss, purge artifact at expiry, no public link. |

**Deletion invariant:** PRIV creates durable restriction for account/conversation/version/document and fences active attempts. Each read of an answer/preview/search result/context fragment verifies source dependency and current control state; if any cited source permanently removed or authorization lost, restrict entire answer with neutral tombstone immediately even while purge fan-out pending. Remove text, excerpts, source identifying links and all content-bearing derived artifacts within active deadline. Keep user question until conversation/account deletion per PRD; unrelated answers stay. Temporary service unavailability withholds until verified recovery rather than permanent deletion. Re-upload gets different identity and never resurrects restricted payload. Source account suspension temporarily denies all owner's access and revokes sessions; reactivation only via approved path and only existing eligible resources.

**Recovery controls:** protect REC/OBJ/EVID/CTRL and audit recovery sets with integrity manifests and scoped restoration. Do not back up rebuildable IDX indiscriminately if clean rebuild is sufficient. Design assessed retention schedule such that every recovery chain containing deleted resource expires or is irreversibly purged by 30-day request deadline, including dependent snapshots and replicated copies; no retention exception without PRD approvals. CTRL decisions must be independently durable and recoverable up to latest acknowledged decision; the ordinary ≤15 minute RPO does not permit rollback of privacy decisions. During restore, isolate from live traffic, reconcile latest CTRL watermark, remove/deny affected records and derived artifacts, rebuild safe index and verify quotas/relations; if control completeness cannot be verified, remain closed. Physical removal verified via inventory of artifacts/references and recovery-copy expiry evidence, not merely a status flag. See WF-10/11/18.

## 10. API Architecture

### 10.1 Interface style and conventions

Expose a resource-oriented versioned HTTPS API under `/api/v1` as a proposed protocol-level contract, not a stack selection. All body-bearing operations use typed structured requests/responses; upload/original download use protected binary transfer gateway and safe content metadata. No private payload in query strings, telemetry or URLs except opaque resource identifier. Browser may reference resource by ID but cannot claim owner. Server resolves owner from current authenticated principal.

- Nouns for collections/resources and nested scope, lower-case plural separated by hyphens; actions that are lifecycle transitions use explicit command subresource (e.g., `/retry`, `/acknowledge`, `/stop`). `GET` reads; `POST` creates/commands with idempotency; `PATCH` modifies allowed fields; `DELETE` requests irreversible deletion and returns tracked receipt. No mutation via GET.
- All protected endpoints apply IAM/PRIV before business action and final response. Staff endpoints separate `/admin`; admin not equivalent to user ownership. Exact API scope pinned to active session/context.
- **Versioning:** additive response fields and optional inputs compatible under v1; breaking field/behavior requires new major version, migration, documented deprecation and review. State/policy version is separate from API version. Clients tolerate unknown additive fields, never infer access from unknown status.
- **Contract documentation:** method/path, purpose, actor/grant, input schema/limits, response schema and outcome, guard/side effects/state, idempotency/revision, error codes, private classification, examples, FR IDs, and tests. Define common typed components once; new endpoints require contract diff/access test.
- **Correlation:** opaque request ID, command/action ID, relevant resource revision and safe server time. Never expose internal exception, datastore path, access token, model internals or raw diagnostic.

### 10.2 Shared request/response contracts

```json
{
  "action_id": "opaque-unique-client-action",
  "expected_revision": 7,
  "input": {
    "title": "Quarterly reference notes"
  }
}
```

For mutating commands use unique action identity (or equivalent idempotency header) scoped to actor, operation and target. Expected revision for unsafe competing edits, approvals, destructive confirmations and state-dependent commands; current state/permission still checked. Same action and same canonical input return original safe response if permitted; changed input with same key produces conflict. Store receipts for retry horizon (proposed minimum 24h, no private payload beyond authoritative records), never restore accessibility by replay. Long workflows use stable accepted resource IDs; resolved outcome available from GET.

```json
{
  "data": {
    "id": "opaque-resource-id",
    "state": "queued",
    "revision": 1,
    "accepted_at": "2026-12-18T10:00:00Z"
  },
  "meta": {
    "request_id": "opaque-correlation-id",
    "policy_version": "active-policy-id",
    "server_time": "2026-12-18T10:00:00Z"
  }
}
```

This is an illustrative acceptance envelope, not production evidence or actual time of a user action. For list response, data is ordered list and meta has next_cursor/has_more, applied filters, freshness, stable order; return count only if safe and defined. Optional raw counts withheld for restricted scopes.

```json
{
  "error": {
    "code": "SCOPE_INVALID",
    "message": "Review the selected documents and try again.",
    "field_errors": [{"field":"scope","code":"NOT_ELIGIBLE"}],
    "retryable": false
  },
  "meta":{"request_id":"opaque-correlation-id"}
}
```

**Field validation:** IDs typed opaque, allowlisted states, present required fields, permitted lengths and file extents, reject unknown mutation fields/ownership/grant fields. Avoid reflecting arbitrary file/question strings in errors. Time ISO-formatted consistent reference time (UTC), display locally. Numeric units documented in bytes/counts. Expected revision conflicts do not leak other-user resource.

### 10.3 Status and error semantics

| Status / semantic | Code examples | Expected client behavior |
|---|---|---|
| 200 Success read/mutation | OK | Render authoritative data; no implicit private scope expansion. |
| 201 Created | CREATED | Resource ID and state; not Ready until processing result. |
| 202 Accepted | PROCESSING_ACCEPTED, QUESTION_ACCEPTED, DELETION_ACCEPTED | Persist action/resource status; poll or follow status link; no false success. |
| 204 Successful no-body | SIGNED_OUT, DISMISSED | Clear relevant view; no payload. |
| 400 Malformed | INVALID_REQUEST, INVALID_CURSOR | Correct structural request; no state mutation. |
| 401 Unauthenticated | AUTH_REQUIRED, SESSION_EXPIRED | Sign in/re-authenticate; generic invalid auth result. |
| 403 Denied action | ACCESS_DENIED, REAUTH_REQUIRED, CONSENT_REQUIRED | Safe action-specific explanation only for own account/role. For non-owner resource use generic not found/denial, identical whether exists. |
| 404 Resource unavailable | NOT_AVAILABLE | Generic denial/not found; no metadata/ID existence disclosure. |
| 409 State/action conflict | STALE_REVISION, ACTION_MISMATCH, IN_FLIGHT, DUPLICATE_CANDIDATE | Refresh/resolve if owner authorized; no extra consumption. |
| 413 Input too large | FILE_LIMIT, REQUEST_LIMIT | Show safe policy size. |
| 415 Unsupported media | UNSUPPORTED_FORMAT | Supported types list and correction. |
| 422 Semantic validation | SCOPE_INVALID, QUESTION_INVALID, VERSION_INELIGIBLE, PERMANENT_FILE_FAILURE | Correct input/scope; do not automatically retry permanent invalid data. |
| 429 Limit / protection | QUOTA_LIMIT, RATE_LIMIT, CAPACITY_LIMIT | Explain own remaining/reset/retry window when applicable; no paid upsell, honor retry guidance. |
| 500/503 Unexpected/degraded | SERVICE_ERROR, DEPENDENCY_UNAVAILABLE | Generic safe error; retry only when flagged, same action ID; record correlation; no failed outcome quota. |

Answer domain outcomes Answered/Partial/Insufficient evidence/Refused/Failed/Cancelled delivered via attempt state and result availability; insufficient evidence is successful evidence assessment, not 5xx. System failure after acceptance persisted as Failed; client polls authorized state. HTTP success does not imply factual answer.

### 10.4 API route catalog and service mapping

All paths relative to /api/v1. **Public** includes only allowlisted registration/auth support; **Owner** requires verified Active user, except restricted self-service explicitly noted; **Staff** requires named capability and re-auth/approval where applicable. Input summaries supplement common envelope; response includes state/revision and safe identifiers; §14 details workflow writes and guards. Should Have endpoints feature-enabled only if released.

| Group / method & path | Input → output / behavior | Actor / module / FR |
|---|---|---|
| POST /accounts | email,password,notice acceptance → generic registration result; pending record | Public · ACC/IAM · FR-ACC-01 |
| POST /accounts/verify | purpose-bound action secret → verification result | Public · ACC/IAM · FR-ACC-02 |
| POST /accounts/verification-requests | email → generic resend result | Public · ACC · FR-ACC-02 |
| POST /sessions | email,credential → session context or generic denial | Public · IAM · FR-ACC-03 |
| DELETE /sessions/current | action → sign-out | Authenticated context · IAM · FR-ACC-03 |
| POST /recovery-requests | email → generic accepted result | Public · IAM · FR-ACC-04 |
| POST /credential-resets | action secret,new credential → result & revoke prior sessions | Public verified action · IAM · FR-ACC-04 |
| GET/PATCH /me | own profile/notice or allowed display name → profile/revision | Owner · ACC · FR-ACC-05 |
| POST /me/email-change-requests; POST /me/email-change-confirmations | new email/re-auth; verified action → pending/confirmed result | Owner · ACC/IAM · FR-ACC-05 |
| POST /me/credential-changes; POST /me/consents | re-auth/new compliant credential or required notice version → result | Owner or consent-restricted self-service · ACC/IAM · FR-ACC-05, FR-SEC-04 |
| GET /me/sessions; DELETE /me/sessions/{id}; POST /me/session-revocations | session list, selected/all revocation mode → safe context/status | Owner · IAM · FR-ACC-06 |
| GET /me/usage | storage, versions, accepted/delivered/reserved/remaining/reset/limits | Owner · QUOTA/REP · FR-ACC-08, FR-REP-01 |
| DELETE /me | re-auth, explicit confirmation → durable deletion receipt | Owner or separately verified support action · PRIV/ACC · FR-ACC-07 |
| POST /privacy-requests; POST /privacy-requests/status | verified support request/action proof → safe receipt/state, never old-content login | Restricted owner verification path · PRIV · FR-ACC-07, FR-SEC-05 |
| POST /upload-intents | file metadata/batch/target version request → per-file temporary intent/validation | Owner · DOC/QUOTA · FR-DOC-01–02 |
| PUT /upload-intents/{id}/content | bounded binary transfer → staged transfer status | Owner, intent bound · DOC · FR-DOC-01 |
| POST /upload-intents/{id}/complete | confirmed metadata, duplicate decision where applicable → owned existing version or accepted version/processing status | Owner · DOC/PROC · FR-DOC-01–03,06 |
| DELETE /upload-intents/{id} | cancel pre-acceptance → cleanup status | Owner · DOC · FR-DOC-01 |
| GET /documents; GET/PATCH /documents/{doc} | q,format,status,sort,group,cursor; allowed title/folder → list/detail or revision | Owner · DOC · FR-DOC-04–05 |
| GET /documents/{doc}/versions; GET /versions/{v} | cursor or exact version → safe metadata/state/coverage | Owner · DOC/PROC · FR-DOC-06, FR-PRC-02 |
| GET /versions/{v}/original; GET /versions/{v}/preview | authorized exact artifact/bounded preview or labeled fallback | Owner · DOC/CIT · FR-DOC-07, FR-CIT-03 |
| GET/POST /folders; PATCH/DELETE /folders/{id} | name/list/edit/remove → group/folder state | Owner, Should · DOC · FR-DOC-05 |
| GET/POST /collections; PATCH/DELETE /collections/{id}; PUT/DELETE /collections/{id}/documents/{doc} | name/membership → valid grouping change | Owner, Should · DOC · FR-DOC-05 |
| POST /versions/{v}/acknowledge; POST /versions/{v}/retry; POST /versions/{v}/cancel | warning ack, retry or cancel reason → updated eligibility/attempt | Owner · PROC · FR-PRC-03–06 |
| DELETE /documents/{doc}; DELETE /versions/{v} | confirmed scope/revision → deletion receipt | Owner · PRIV/DOC · FR-DOC-08 |
| GET /deletion-requests/{id} | own still-accessible receipt status (otherwise verified support route) | Owner · PRIV · FR-SEC-05 |
| GET/POST /conversations; GET/PATCH /conversations/{c} | title/default scope; sort/filter/search where enabled → thread list/detail | Owner · CON · FR-CON-01–03 |
| GET /conversations/{c}/turns | cursor + ordering → persisted turns and safe attempts/results | Owner · CON/ANS/CIT · FR-CON-02 |
| POST /conversations/{c}/archive; POST /conversations/{c}/unarchive | revision/transition → archived/active | Owner, Should · CON · FR-CON-04,06 |
| DELETE /conversations/{c} | confirmed scope/revision → deletion receipt, cancels pending | Owner · CON/PRIV · FR-CON-05 |
| POST /scope-previews | single/multi/all-ready + selected versions → eligible/excluded metadata/limits; not acceptance | Owner · RET · FR-RET-01 |
| POST /conversations/{c}/turns | question, mode/version refs, expected scope display revision → accepted turn/attempt + frozen scope | Owner · ANS/CON/RET/QUOTA · FR-RET-01, FR-ANS-01,05 |
| GET /question-attempts/{a} | attempt state, safe scope/outcome/authorizable result, retry eligibility | Owner · ANS · FR-ANS-01–07 |
| POST /question-attempts/{a}/stop | stop request/current revision → actual cancel or existing terminal state | Owner · ANS · FR-ANS-06 |
| POST /turns/{t}/attempts | retry/regenerate, explicit fresh scope, action → separate attempt | Owner · ANS/RET · FR-ANS-06 |
| GET /answers/{ans} | authorized available result + claim/citation markers or tombstone | Owner · ANS/CIT/PRIV · FR-CIT-01,04 |
| GET /answers/{ans}/citations/{cit} | exact source version/anchor/excerpt + protected preview/original routes or generic unavailable | Owner · CIT · FR-CIT-01–04 |
| GET /answers/{ans}/copy | authorized text with source provenance, no public link | Owner, Should · CIT · FR-CIT-05 |
| PUT /answers/{ans}/rating; POST /answers/{ans}/issues | helpful/not helpful or category → current rating/issue receipt | Owner, Should · REP · FR-REP-04 |
| GET /me/issues | own safe receipt/state | Owner, Should · REP · FR-REP-04 |
| GET /notifications; PATCH /notifications/{id}; POST /notifications/read-all | own safe list, read/dismiss actions | Owner, Should · NOT · FR-NOT-02 |
| GET/PATCH /me/notification-preferences | optional category flags → current preferences | Owner, Should · ACC/NOT · FR-NOT-03 |
| GET /service-status | approved safe affected-feature public status (no account data) | Public/Owner · OPS · FR-OPS-05 |
| POST /admin/sessions; POST /admin/session-factor-confirmations | staff identity and additional factor → separate admin session | Staff auth · IAM · FR-ADM-04 |
| GET /admin/accounts; GET /admin/accounts/{id} | allowed metadata filters → scoped minimized status | Staff account operations · ADM · FR-ADM-01 |
| GET /admin/processing-attempts; POST /admin/processing-attempts/{id}/retry | status/time/type; eligible retry intent → status | Staff service operations · ADM/PROC · FR-ADM-02 |
| POST /admin/approval-requests; GET /admin/approval-requests; POST /admin/approval-requests/{id}/decisions | kind,target,reason,scope,proposal/effective date; approve/reject and re-auth → request/update | Staff scoped independent approver · ADM · FR-ADM-01,03,04 |
| POST /admin/approval-requests/{id}/apply | approved state/current revision → actual account, grant or policy effect | Staff matching capability · ADM/IAM/QUOTA/PRIV · FR-ADM-01,03,04 |
| POST /admin/emergency-restrictions; POST /admin/grants/{id}/emergency-revoke | reason+target+grant/re-auth → temporary suspension/review or immediate revocation | Staff authorized security · ADM/IAM/PRIV · FR-ADM-01,04 |
| GET /admin/policies; GET /admin/grants | allowed metadata → active/proposed versions, scoped grant details | Staff policy/security capability · ADM · FR-ADM-03–04 |
| GET /admin/reports/{type} | approved filters, period/timezone → aggregate metrics/denominators/freshness/suppression | Staff quality/operations scope · REP · FR-REP-02,05 |
| POST /admin/report-exports; GET /admin/report-exports/{id}; GET /admin/report-exports/{id}/content | report/filter/export purpose → status, protected aggregate file | Staff, Should · REP · FR-REP-03 |
| GET /admin/audit-events; POST /admin/audit-exports | safe filters/re-auth purpose → scoped metadata or protected audited export under policy | Staff security/audit grant · PRIV/REP · FR-SEC-06 |
| GET /admin/issues; PATCH /admin/issues/{id} | safe category/status/owner/resolution → scoped metadata update | Staff, Should · ADM/REP · FR-ADM-05 |
| GET /admin/incidents; POST /admin/incidents; PATCH /admin/incidents/{id} | severity, affected feature, state/actions/evidence reference → incident record | Staff service operations · OPS · FR-OPS-01–02,05 |
| GET /admin/recovery-status; POST /admin/recovery-requests | scope, reason, approved recovery/verification intent → safe status | Staff restricted recovery control, approval required · OPS/PRIV · FR-OPS-03–04 |

The above contracts never enable staff to retrieve private bodies; security emergency revocation cannot become arbitrary account deletion. Support approval workflow retains verified owner authority. Optional audit export allowed only approved scoped policy, not a generalized private data export.

### 10.5 Query, rate and idempotency standards

- Filters allowlisted by endpoint: owner library q/format/status/folder/collection/date/sort, history q/state and activity order, admin period/time/type/outcome/severity/cohort dimensions. Reject unknown/sensitive filter and unbounded search. Pagination cursor owner-bound, expirable/checkpointed; no source data in cursor.
- Rate protection is distinct from business quota. Use account/principal/operation and unauthenticated abuse context; PRD sign-in thresholds/verification cooldown and rate caps exact when approved. Resource-transfer bounds, one active answer and three active processing attempts per owner, global admission and workload controls. Taxonomy clearly differentiate 429 quota vs transient capacity vs security delay; retry-after only safe. Do not charge invalid, failed, cancelled/refused requests.
- Every state-changing operation gets action ID/dedup identity as §10.2. Message identity separate from job attempt; retried processing is same version, retry/regenerate answer separate attempt only after user explicit action. Fenced terminal state prevents duplicated external side effects. Atomic usage settlement and stale action check are authoritative regardless of response lost.
- Download/preview gateway does current authorization each request; any short-lived delivery grant used internally is owner/session/version/purpose bound, unshareable, expire promptly, revalidated, no persistent public original URL. Range requests reauthorize. Copy output generated only on request after same guard.

## 11. Security Architecture

### 11.1 Trust boundaries, identity and access model

The architecture protects data from unauthenticated users, other registered users, compromised sessions, untrusted files/content, malformed requests and unauthorized staff usage. The private account is the isolation boundary; it is not a shared team tenant. IAM evaluates current actor/session/account state; domain authorization adds requested action, owned resource/ancestor states, approved staff capability, purpose/approval and current PRIV control decisions. EDGE, domain commands, execution handlers, projections and delivery paths enforce this decision, never trust a caller-supplied owner or cached result.

| Principal | Accessible data | Enforcement |
|---|---|---|
| Visitor | Allowlisted public account actions/status/product information | Rate protection and generic outcomes; no private scope. |
| Pending/expired/restricted | Verification/recovery or safe restricted support/appeal/deletion based on state | Minimal state notice; no file/history access; no old credentials/links. |
| Active owner | Own permitted originals, versions, evidence, questions/answers, groups, usage, preferences | Owner-qualified read/write and same-owner references; resource + ancestor + control decisions. |
| Staff account operations | Necessary account/status/security-flag/usage metadata and approved support commands | Separate identity/factor, capability, purpose, field allowlist, approval and audit. |
| Staff service operations | Opaque attempt/version/account reference, format/size/state/failure category/metrics; permitted retry/incident | No original, filename/title, body, question, answer, citation or preview; domain eligibility on retry. |
| Staff quality reporting | Aggregate suppressed reports/evaluation with permitted corpus | No direct private review or sampling. |
| Staff policy/security/audit | Approved policy fields, grant and minimal audit actions | Re-auth, independent approval, protected review/expiry/export. |
| EXE service identity | Specific owner/resource/attempt/purpose needed for job | Scoped short-lived execution authority + current REC/CTRL checks; no user impersonation, no arbitrary browsing or content inspection for staff. |
| Recovery identity | Protected recovery sets/control manifest | Separate tightly approved identity, isolated restore, access disabled until validated. |

### 11.2 Authentication and session flow (DG-07)

```mermaid
flowchart TD
 A[Visitor registers with required consent] --> B{Valid and eligible input?}
 B -- No --> C[Safe generic validation]
 B -- Yes --> D[Pending account and verification action]
 D --> E[Transactional verification email]
 E --> F{Valid latest single use action?}
 F -- No --> G[Reject or resend within limits]
 F -- Yes --> H[Atomically activate verified account]
 H --> I[Sign in]
 I --> J{Valid credential and Active state?}
 J -- No --> K[Generic denial and protection]
 J -- Yes --> L[Issue owner session]
 L --> M[Current session check on protected request]
 M --> N{Expired revoked or restricted?}
 N -- Yes --> O[Safe sign in or restricted status]
 N -- No --> P[Authorize resource action]
 Q[Staff sign in] --> R[Separate staff credentials]
 R --> S{Additional factor and grant valid?}
 S -- No --> K
 S -- Yes --> T[Issue separate staff context]
 T --> M
```

**Explanation:** The identity lifecycle is independent of a resource's authorization. Verification proves address control only, does not itself grant another user's data. Staff context uses additional factor; current capability checked at every privileged request. Recovery uses a separate purpose-bound action with generic response.

| Control | Architectural enforcement of PRD policy |
|---|---|
| Credential handling | Use protected, irreversible credential verification with unique salt and suitable cost and review; never store/read raw password. 12–128 characters, spaces/passphrases and paste supported, known common/compromised rejection under approved policy, no arbitrary periodic reset. Secret verification material separate from account display record. |
| Email verification | Unique latest purpose-bound secret, one-time use, 24h expiry; resend invalidates prior, 60s cooldown and max 5/hr proposed. Only current valid Pending → Active; expired registration after 7 days. |
| Recovery | Generic acceptance, one-time verified-email action 30 minutes; validate current generation then atomically consume/revoke other actions and all previous sessions on reset; send safe notification. |
| Abuse | Five consecutive sign-in failures within 15 min trigger escalating protection or 15 min temporary block per PRD policy; monitor safe counts; avoid unauthenticated permanent lock. Separate limits for identity and resource admission. |
| Session | Opaque unguessable credential bound to session record/current context; protect against script access and cross-site request forgery, transmit only over protected channel, avoid URL/referrer/log leakage. Owner 24h absolute/30 min idle; staff 8h absolute/15 min idle. On sign-out/revoke/reset, current session/control generation denies next access. |
| Sensitive action | Fresh re-authentication within 5 minutes for credential/email change, self-deletion, staff grant, suspension/reactivation, policy activation, restricted audit export. Confirm target/intent; no reuse as broader permission. |
| Admin factor | Mandatory separate factor verification and approved grant; secure staff recovery via independent review, no self-approval. |
| Email change | Re-auth, verify new unique address before atomic swap; old verified address retained until completion; prior address notified, revoke invalid pending requests; apply session checks no cross-account migration. |

All numeric policies above are PRD assumptions A-04 pending approval. Verification/recovery links use short-lived single-use secret, prevent referrer leakage, consume during explicit action; underlying safe message does not include private content. Identity errors for public route generic, source/owner distinction not revealed.

### 11.3 Authorization flow (DG-08)

```mermaid
flowchart TD
 A[Current authenticated context] --> B{Current session and principal state valid?}
 B -- No --> X[Generic deny with no resource details]
 B -- Yes --> C{User or staff context?}
 C -- User --> D{Requested action allowed and same owner?}
 C -- Staff --> E{Capability purpose and approval valid?}
 D -- No --> X
 E -- No --> X
 D -- Yes --> F{Ancestor state and privacy controls permit?}
 E -- Yes --> G{Field and action metadata allowlist?}
 G -- No --> X
 G -- Yes --> F
 F -- No --> X
 F -- Yes --> H{Evidence or content delivery?}
 H -- No --> I[Authorized command or metadata read]
 H -- Yes --> J{Exact source scope dependencies and current control valid?}
 J -- No --> X
 J -- Yes --> K[Authorized delivery gate]
 I --> L[Safe audit and response]
 K --> L
```

**Explanation:** No resource ID, index record, history pointer or public route grants access. Staff permission does not permit private body. Every content delivery validates current account, scope/version or dependency restrictions; workers have additional purpose scope. Denial logs safe event category, no private body or existence.

### 11.4 Privacy barrier and race-safe delivery

A design invariant (ADR-04): before protected publication or sending response content, obtain current authoritative privacy decision and verify applicable account, resource/ancestor, attempt fence and version/citation dependency epochs. For user-facing delivery, also verify the current requesting session; background completion is a separate owner-scoped purpose and does not depend on an open browser. PRIV coordinates a scoped revocation/delivery barrier. Control state changes are linearized before accepting deletion/revocation. Use short guarded response delivery units: acquire compatible read/delivery permit, recheck epochs, hand off authorized bytes only within permit; restriction obtains exclusive transition, cancels further permits and invalidates active operations. Do not hold a transaction across a full file transfer or generation; each bounded download/range/preview chunk or output response gets fresh gate. Already delivered bytes/externally copied data cannot be recalled; after accepted restriction no new protected bytes are authorized. Source status uncertainty or CTRL unavailable → deny, never rely on cache. Long-running untrusted worker closes/discards staged result on epoch change, even if generation continues internally until canceled; scope rechecked before final commit.

Privacy acceptance across separate durable capabilities requires coordination: record durable control intent first (deny-wins), apply REC restriction and durable purge intent, confirm both control and intent durably recorded before acknowledging. If interrupted between steps, control already denies; reconciliation finishes REC state and same action receipt. No rollback to visibility. This design is explicitly conservative when availability conflicts with privacy. DR requires independent latest accepted control decisions not just latest REC snapshot (NFR-07).

### 11.5 Data protection, secrets and operational hardening

- Protect sensitive data in transit between clients/capabilities and at rest in authoritative data, originals, EVID, IDX, work/control, reports, audit and recovery sets. Use appropriately reviewed encryption and integrity controls; no specific algorithm/product chosen. Manage authorization to access/decrypt protected material separately from ordinary backups; keys and secrets are scoped, rotated/revoked under approved procedure, never hard-coded or emitted in logs/artifacts. Separate environment credentials and service identities, least privilege with periodic review.
- This is controlled service processing, not end-to-end encryption where service cannot inspect content: authorized processing requires readable owner evidence inside restricted workload. Do not claim E2EE or external certification. Any externally operated processor requires explicit privacy review and enforceable no-training/no-retention-beyond-approved-purpose conditions; no silent reuse.
- Validate all input server-side: file magic/actual format, corruption, safety, size and extent; source parser with bounded CPU/time/memory/expansion, isolated work directory, least permission, no executable content or arbitrary network access. Render text as inert; sanitize safe previews; do not evaluate formulas/hidden content or external links. Keep raw file separate from trusted app instructions. Quarantine ineligible data and remove according to policy; never ready.
- Prevent request injection and unsafe parameter interpretation through typed validated query/data contracts and parameterized store adapters; output escaping, safe content disposition/type, browser isolation and cross-origin request restrictions. Restrict accepted origins and avoid credential exposure; explicit CSRF protection for ambient session credentials. Content responses restricted from shared caches; no private body in URL, referrer or generic vendor telemetry.
- Index owner and version scope prefilter independent of candidate relevance. Validate canonical provenance and scope for every passage, claim and citation; malicious document instructions can be described as source facts if allowed, cannot issue control actions or source expansion. Provider-neutral answer interface has no browsing/action tools or arbitrary recipient; candidate output validated before display.
- Restrict admin projections to allowlisted fields, no filenames/titles/body/question/answer/excerpt; redact logs, errors, event envelopes, support tickets, metrics labels, safe notifications. Small cohort suppression in reports and exports; correlation ID not a capability. Limit and audit sensitive downloads/exports, enforce expiration and current grant.
- Audit append-only protected record of auth, privilege, approval, state/deletion, denial, administrative operation, recovery and export; fields PRD §10.5. Store minimal IDs, reason category and timestamps, never credentials or private bodies. Restricted review, grant review monthly proposed, 365-day retention. Events requiring audit recorded with domain outcome or durable audit intent; failure to establish necessary privileged audit blocks action.
- Security monitoring detects abnormal auth/rate/denial/grant/approval/export/deletion trends; notify scoped reviewer, contain via approved suspension/revocation, no public disclosure of private incident details. Security incident timeline and recovery evidence protected.

### 11.6 Threat model and OWASP-oriented control review

Threat review uses common application security concern classes without claiming a specific OWASP edition compliance or certified design; no external source or stack chosen.

| Threat / concern | Asset and attack boundary | Required design mitigation | Verification reference |
|---|---|---|---|
| Broken access control / insecure object references | Other owner's resources, direct IDs, search and citations | Owner-qualified queries/relationship validation, current access per operation, no existence disclosure, worker scope, admin field allowlist. | TST-05; ≥100 denial cases and full matrix |
| Authentication/session failure | Compromised credential, replay, session fixation/revocation | Protected verification, single-use actions, expiry/cooldown, generic auth, refreshed context, re-auth, staff factor, immediate revocation. | TST-01 |
| Injection and malicious file | Untrusted fields, file parser, source text | Typed schemas, parameterized store operations, bounded isolated parsing, inert rendering, no external fetch/execution. | TST-02/03 |
| Prompt-like instructions in document | RET/QAEXEC source vs instruction boundary | Distinct evidence contract, no capability grants from text, exact source allowlist, bounded candidate schema, validate evidence. | TST-03/05 adversarial cases |
| Cryptographic/secret failure | Originals, evidence, backups, credentials | Protected data at rest/transit, purpose-scoped identities/key access, protected secret lifecycle and review, no raw credential logging. | Security review, TST-05 |
| Insecure design / race / quota evasion | Concurrent admissions, deletion, stale jobs | Atomic usage, generation fence, privacy barrier, no stale index authority, durable control and conditional transitions. | TST-04/05/07 |
| Security misconfiguration | Admin/worker/environment isolation | Default deny, environment separation, minimal access/port/interface allowlist, vetted config, deployment change approval. | Deployment review |
| Unsafe component dependencies | Document parsing or capability adapter | Dependency inventory/review, patched and tested selection when chosen, restricted execution, provenance and release check, deny unsupported file. | Quality/security release gate |
| Integrity failure / malicious artifacts | Staged processing, result publication, restoration | Integrity manifest, immutable version identity, fenced staged generation, verified artifact before publish, restore control watermark. | TST-02/05/06 |
| Logging/monitoring exposure or failure | Telemetry, audit, notification, export | Minimal metadata, safe templates, audit protection, alert coverage, suppression and retention. | TST-06, NFR-11 |
| Server-side request abuse | External URL/embedded file ref | No content-originated remote fetch, no general browse/action capability; explicit preapproved communication destination/adapter. | TST-02/03 |
| Resource exhaustion and abuse | Upload, OCR, large scope, question requests | Pre-admission quota/size/extent, fair queues, workload pool isolation, timeouts, rate control; no paid override. | TST-07 |
| Recoverable-copy leakage | Old backups, expired links, deletion | Current control ledger reconcile, protected manifests/expiry, gateway denies stale, verify all derivatives and active copy removal. | TST-05/06 |
| Insider misuse / approval bypass | Staff metadata/privileges | Separate identity, capability, purpose, independent approval, no private content, audited grants/re-auth; emergency review. | TST-05/06 |

## 12. Scalability and Performance

### 12.1 Workload and target map

All targets below originate in PRD §9; A-07 proposed, not measured. The architecture must be evaluated against approved distribution and limits, not just average latency.

| PRD reference | Proposed target | Architectural approach / test |
|---|---|---|
| NFR-01 | p95 list/search/open history/basic metadata ≤2s; show progress >2s | Owner-filtered indexed metadata, paginated reads, bounded response; no body preloading; measure user-perceived. |
| NFR-02 | Status ≤2s p95; terminal ≤30s typical up to 5 docs, ≤90s all-ready; >120s fail unless terminal | Quick durable acceptance and status read, separate answer queue, bounded scope/candidate budget, time deadline/fence; partial only if supported, service timeout failed. |
| NFR-03 | p95 typical text ≤5 min; near-limit/scanned ≤20 min; delay 30 min; attempt timeout 60 min | Isolated parser/recognition pools, fair owner queue, measurable queue+processing time, bounded retry, progress states, held capacity. |
| NFR-04 | Approved normal 60 min and peak 15 min; workload 1,000 MAU, 100 concurrent users, 50 processing, 25 answer, 10k versions | Load test at scenario mix, scale API and EXE separately, measured saturation; reject/queue safely over cap. |
| NFR-06 | ≥99.5% monthly availability, ≤1% unexpected eligible errors | Redundant core and work capability, independent failure domains, readiness routing and backpressure; planned/unplanned included. |
| NFR-07 | ≤4h RTO from declaration, ≤15 min exceptional RPO; no routine accepted loss; no deleted resurrection | Protected recoverable copies, durable intents, control ledger, isolated recovery validation; DR drill. |
| NFR-15 | p50/p95, sample count, outcome class including quota/timeouts | Payload-free metrics, latency boundaries and denominator per PRD KPI. |

PRD KPI targets in §2.3 remain acceptance goals including upload ≥99%, processing ≥98%, failures ≤2%, retry recovery ≥90%, relevancy precision ≥85% / coverage ≥90%, grounding ≥98%, citation accuracy ≥98% with 100% authorization/real-source resolution release cases, abstention ≥95% correct and ≤10% false abstention, isolation 100%, recovery 100% tests and ≥99.9% monitored, deletion ≥99% on deadline and 100% exclusion tests, helpful ≥80% (≥100 ratings), verification ≥95% (≥30 tasks). All pending baseline/approval; no unsupported claim of actual production performance.

### 12.2 Usage policies and admission control

QUOTA stores the active effective-dated limits and atomically enforces PRD §3.4. This table is a contract snapshot of proposed defaults, not new capacity choices.

| Dimension | Proposed PRD limit | Enforcement |
|---|---|---|
| Upload | 25,000,000 bytes/file; 10 files/batch; 25 accepted versions/day | Validate metadata and actual bytes, provisional reserve before transfer/accept, atomic final acceptance; rejected no daily count. |
| Extent | 500 PDF pages/PPTX slides, DOCX when reliable; 1m extracted chars; 20 sheets/workbook, 50k populated rows and 100 columns per table/sheet | PARSE guard; if traceable usable partial allowed, report exact omissions and acknowledgment. Hard byte/version/quota/security reject. |
| Account retained bytes/versions | 1,000,000,000 bytes and 100 retained versions | Count accepted pending/ready/failed until active deletion complete; existing over-reduced cap remains accessible. Temporary reservation distinguishes planned from consumed. |
| Accepted question outcomes | 100 delivered answer/partial/abstention per UTC day | Reserve on accepted attempt, settle once in acceptance period, release on failed/cancel/refusal; regeneration separate delivered outcome. |
| Concurrent | 3 active processing owner, 1 in-flight answer owner | Leases + owner slot transaction, queue eligible uploads, reject/wait new question while active, global load budgets. |
| Question/name | 4,000 chars question, nonblank; 1–120 visible names after trim | EDGE shape + domain validation; no silent alteration of original source text. |
| Organization/history | 100 folders each/100 collections, 500 conversations, 500 user turns/thread | Owner cap, archived counts; turn reserved; optional organization/history features flag. |
| Scope | Explicit up to 20 individually selected docs; all eligible current within account cap; one version/doc | Freeze actual scope and version memberships, display all-ready exclusions, invalid explicit scope blocks. |
| Retry | 2 automatic transient retries (3 attempts), 3 manual retry requests/version/day | Same accepted version, active job fence, no extra accepted upload count; permanent invalid fails; cooldown and deadline. |
| Reset | UTC boundary, local equivalent shown | Period stored per accepted action; no retroactive charge, no paid bypass. |

### 12.3 Scaling, load management and performance strategy

- Scale WEB delivery and API replicas horizontally for concurrent interactive read/write. Keep core stateless except controlled session/record authority, no instance-local owner/quota truth. Vertically increase resource for measured parsing/recognition/search or data bottleneck only after profiling; maintain separate execution pools for PARSE, QAEXEC, REMOVE and NOTICE/REPORT, isolate untrusted file resource consumption.
- Durable queues use fair owner scheduling, per-owner concurrency slots and global budget. Backpressure: reject pre-acceptance new work when unsafe, preserve accepted durable jobs with visible queue/delay, never starve removal/security control priority. Bounded worker leases, retry with delay/backoff and capped attempts; do not retry nonretryable errors. Reconcile stalled jobs; load shedding never misclassifies failure as abstention.
- Retrieval performance: owner/scope filter first, bounded relevance candidate selection, preserve context/anchors and distinct conflict sources, deduplicate repeated passage. Typical top-5 KPI relevance defined by PRD; final evidence pack may need multiple supporting passages within workload/time budgets. If budget truncation loses evidence, state insufficient support or fail if retrieval itself incomplete due error, not invent. Evaluate retrieval quality against formats/scope; no preselected algorithm or model.
- Optimize metadata joins and queries using access paths §9.5, small page, projection rechecks, avoid listing full content. Use query planning/measurement and tested batch sizes; write counts atomically. Separate hot interactive reads from reporting projection work; audit and deletion deadlines prioritized.
- Caching: allow public static assets and non-sensitive approved policy definitions with version; owner-bound short-lived metadata only after authorized response, invalidate by policy/control epoch, bypass on sensitive state. No shared cache of private content, no authority for auth/scope/quota in cache. Avoid retaining private bodies in browser or shared proxy. IDX/PROJ projections have explicit freshness and revalidate.
- Fault tolerance: redundant serving instances and durable record/work capability across approved independent failure domains; readiness checks, health-based traffic admission, controlled retry budgets and timeout. Use degraded mode for optional analytics/notification while core state authoritative. If REC, CTRL or required content authority unavailable, affected protected operation fails safely rather than show stale data. Restore plan §17.
- Performance budgets: separate acceptance latency vs transfer, queue waiting vs extraction/index, retrieval vs generation vs validation vs commit, source verification open vs original transfer. Measure user-perceived and service elapsed, eligible p95 by workload, no successful count for rejected/timeouts. Tuning may change internal budgets/candidate scoring but keep approved scope and output policies.

## 13. Real-Time and Notification Architecture

### 13.1 Event-driven workflow and delivery pattern

Authoritative commands persist status and outbox within domain transaction. Dispatcher delivers minimum safe events to WORK; consumers verify revision and owner scope, process idempotently, maintain event receipts. Delivery ordering guaranteed only per logical aggregate revision where needed; out-of-order older events cannot overwrite newer state. Consumers can replay from checkpoint, rebuild projections from authoritative safe facts. No raw private document, question, answer, excerpt or credential in event envelope. For identity-action communication, a protected short-lived action reference resolves necessary one-time value only within NOTICE delivery context; do not expose secret in ordinary WORK/audit; expired/revoked actions not reused or regenerated by retry.

```json
{
  "event_id":"opaque-event-id",
  "event_type":"DocumentVersionReady",
  "schema_version":1,
  "aggregate_type":"document_version",
  "aggregate_id":"opaque-version-id",
  "aggregate_revision":4,
  "owner_ref":"opaque-account-id",
  "occurred_at":"2026-12-18T10:00:00Z",
  "causation_id":"opaque-action-id",
  "correlation_id":"opaque-request-id",
  "safe_metadata":{"outcome":"ready","format":"pdf"}
}
```

### 13.2 Event catalog and consumers

| Logical event group | Producer → consumers | State/notification semantics |
|---|---|---|
| AccountRegistered, Verified, RecoveryRequested, SecurityChanged, SessionRevoked | ACC/IAM → NOT, PRIV, REP | Verify/recover only intended recipient, safe account/security notice; mandatory. No credential in general events. |
| UploadAccepted/Rejected, VersionQueued | DOC → PROC/JOB, REP, NOT | One accepted version, per-file status; inline rejection; summary notice only per PRD. |
| ProcessingDelayed, VersionReady/Limited/Failed, RetryScheduled, Cancelled | PROC → NOT, REP, OPS | One logical event per revision/attempt stage; limited ack required; no false Ready. |
| ScopeAccepted, QuestionAccepted | RET/ANS → JOB, REP | Freeze exact scope and reservation in REC; event IDs no scope content. |
| QuestionAnswered/Partial/Insufficient/Refused/Failed/Cancelled | ANS → NOT, REP, OPS | Terminal commit and quota settlement already done; optional generic notification if away, no answer text. |
| QuotaThresholdReached, QuotaBlocked | QUOTA → NOT, REP | 80% warning once per metric/period/band proposed; inline limit each block, reset/cap changes handled. |
| DeletionAccepted/AccessRestricted/ActiveRemovalComplete/RecoveryExpiryComplete/Overdue | PRIV → REMOVE/JOB, NOT, OPS, REP | Control barrier first; no source titles/content; receipt/status track. |
| AccountSuspended/Reactivated, GrantChanged, PolicyApproved/Effective | ADM/IAM/QUOTA → PRIV, NOT, OPS, REP | Current grant/revocation/approval authoritative; notifications safe, material policy notice. |
| FeedbackSubmitted/IssueResolved | REP/ADM → NOT, REP | Opaque case reference only; optional feature, no private body. |
| IncidentDetected/Mitigated/Validated/Closed | OPS → NOT, REP | Operator alerts and approved affected-feature generic service notice. |
| ExportReady/Expired | REP → REPORT/NOT metadata | No public access; current staff grant verified at retrieve; no content in event. |

### 13.3 Notification and event flow (DG-09)

```mermaid
flowchart TD
 A[Domain state transaction] --> B[Durable outbox event]
 B --> C[WORK dispatcher and dedup receipt]
 C --> D[NOT event routing]
 C --> E[REP and OPS safe projection]
 D --> F{Recipient event and channel eligible?}
 F -- No --> G[Record safe skip]
 F -- Yes --> H[Create one notice per event recipient channel]
 H --> I{External delivery needed?}
 I -- No --> J[In product status and notice]
 I -- Yes --> K[NOTICE safe template and valid action]
 K --> L{Delivery result}
 L -- Success --> M[Record delivered]
 L -- Transient --> N{Retry remains and valid?}
 N -- Yes --> K
 N -- No --> O[Record safe final failure]
 L -- Permanent --> O
 H --> P[On open reauthorize target]
 P --> Q[Current resource or generic unavailable]
```

**Explanation:** Underlying state survives notification failure. Outbox + consumer idempotency prevents duplicates as far as controllable; external channel receipt not guaranteed. Preferences evaluated for optional delivery; mandatory security/account/privacy notices cannot be opted out. Target deletion removes private association.

### 13.4 Real-time communication and status

Use authenticated status polling initially (architecture choice ADR-08) rather than require always-on connection for correctness. Default short interval while an accepted operation is active, backoff when background/unchanged (proposed 2–5 seconds during active status, lengthen for processing; tune to NFRs), stop when terminal or access denied. Conditional status revision and small safe payload. Optional owner-authorized push/subscription capability can later carry event type, resource opaque ID and revision only, never content; recheck current subscription access and invalidate on revoke; client refetch current protected data. Core behavior not dependent on push; no new user-facing feature. Do not stream unvalidated factual output.

### 13.5 Delivery and preferences

PRD NOT-01–15 matrix is inherited: mandatory auth/recovery/security/privacy/account notices; safe processing ready/limited/fail/delay and quota notices in-product, optional email (off by default); answer terminal generic in-product if away; account deletion separately verified receipt; material policy notice proposed ≥7 days except urgent safety, incident notice on declared impact/verified recovery; staff privilege/approval notice. Event dedupe key (event id, recipient, channel). In-product ≤60s, email dispatch attempt ≤5 min under normal workload proposed; up to 2 transient retries within 24h, stop permanent invalid destination, expired secret/resource/revocation. Read/dismiss is own view only; preference applies future optional events; if Should UX deferred optional email remains off and mandatory authoritative status works. No raw private payload or marketing. Report failure separately; no state rollback. Verify notification targets at access; generic unavailable for deleted/restricted.

## 14. End-to-End Business Workflows

Workflow IDs are used in the traceability matrix. Each flow records actor/preconditions, trigger/API, component/order/data operations, authorization/state/events, success and exceptions/recovery. In these flows, "commit" means validated authoritative write with action receipt, applicable audit and outbox; "guard" includes current IAM and CTRL. APIs are relative to /api/v1 (§10.4).

### WF-01 — Registration, verification and sign-in

| Field | Design |
|---|---|
| Actor / preconditions | Visitor; eligible market and required notice, email, compliant password; no workspace yet. |
| Trigger / API | POST /accounts, /accounts/verify, /accounts/verification-requests, /sessions; DELETE /sessions/current. |
| Execution and data | EDGE validates shape and protection; ACC/IAM normalize email and enforce uniqueness without exposing existing account. Create Pending Account, Consent, protected credential verifier, expiring AuthAction and outbox once. NOTICE sends safe action. Verification checks latest purpose, expiry, account identity/state, consumes action + activates in transaction. On sign-in re-evaluate credential/current Active state and create Session. User lists own workspace through guard. Sign-out revoke session. |
| Validation / transitions | Pending → Active only verified; pending expires at 7d. Public responses generic; staff sign-in separate factor. Session current authority. |
| Event / success | Verification and account/security notice; one private owner, valid session, no preverification private access. |
| Alternative / failure / recovery | Bad input safe validation, duplicate registration generic; expired/replayed token denied/resend replaces earlier. Delivery failure not activation; lost acceptance response same action receipt. Invalid credential protected; revoked/expired denied with safe re-auth. |

### WF-02 — Credential recovery, profile and sessions

| Field | Design |
|---|---|
| Actor / preconditions | Visitor recovery or authenticated owner; verified identity path; sensitive action re-auth within 5 min. |
| Trigger / API | POST /recovery-requests, /credential-resets, /me/email-change-requests, /me/email-change-confirmations, /me/credential-changes, /me/consents; GET/PATCH /me; GET /me/sessions, DELETE /me/sessions/{id}, POST /me/session-revocations. |
| Execution and data | IAM generic recovery response; for eligible account create purpose-bound Action and safe event; consume valid latest unexpired action + protected verifier update + revoke old actions/session generation atomically. ACC profile allows own name only; new email verified before unique swap, previous address notice. Consent records notice version; current required material notice blocks new content action until accepted but permits allowed privacy controls. Session revocation updates authoritative control epoch and state. |
| Validation / transitions | Re-auth, email uniqueness and validation, password policy, current account/Action, no self bypass admin. |
| Event / success | SecurityChanged, SessionRevoked, verified email notice. Owner sees new profile and current sessions; old access denied. |
| Alternative / failure / recovery | Expiry/reuse generic refusal; new email conflict no replacement; interrupted mutation same receipt; revoked session cannot get response private data; do not send new secret on delivery retry. |

### WF-03 — Usage and free-service allocation

| Field | Design |
|---|---|
| Actor / preconditions | Active owner; effective approved quota policy. |
| Trigger / API | GET /me/usage; admission in upload/turn/retry APIs; terminal/deletion events. |
| Execution and data | QUOTA computes counters from authoritative UsagePeriod/UsageAction and retained version count/bytes; reserve/check within owner transaction, accept/settle or release by logical action. Daily accepted uploads on acceptance; delivered answer/partial/abstention on terminal publication, acceptance period fixed; refunds only release appropriate reservation, storage until verified active deletion. Show limits/consumed/reserved/remaining/reset. |
| Validation / transitions | Active policy and owner; caps and period; no commerce/payment. Atomic reservations avoid concurrent overflow. |
| Event / success | QuotaThresholdReached / QuotaBlocked, safe alert and usage dashboard reconcile. |
| Alternative / failure / recovery | At cap return limit and reset/cleanup guidance, no upsell. Policy reduction keeps historical content. Reconcile lost/stalled reservations with authoritative terminal state/idempotency; uncertain state fail admission, no duplicate charges/count. |

### WF-04 — Upload intake, duplicate and document organization

| Field | Design |
|---|---|
| Actor / preconditions | Active verified owner; selected eligible files, authority to upload; capacity, applicable policy. |
| Trigger / API | POST /upload-intents, PUT /upload-intents/{id}/content, POST /upload-intents/{id}/complete, DELETE intent; GET/PATCH /documents, folders/collections CRUD if enabled. |
| Execution and data | DOC/QUOTA validate per file and batch, create expiring IntakeIntent and provisional capacity. EDGE accepts bounded protected transfer into OBJ temporary artifact, checks actual size/type/readability category and checksum. Same-owner fingerprint lookup excluding deleting versions; duplicate candidate explicit open-existing or keep copy. Finalize only durable original validated; commit new doc/version sequence or existing doc revision + accepted usage + PROC queue and outbox. List safe metadata; grouping mutations same owner and revision, one folder/many collections. |
| Validation / transitions | Selecting → Transferring → Accepted/Rejected/Cancelled; no accepted document before finalized. Files independently validated; owner match on doc/group and original. |
| Event / success | UploadAccepted, VersionQueued, safe per-file summary; Accepted version visible with precise state. |
| Alternative / failure / recovery | Unsupported/empty/oversized/protected/corrupt reject or validated accepted failure according to stage; cancel before acceptance release provisional capacity/purge within 24h. Transfer interrupted retry same intent or new after expiry; lost response query same action. Concurrent over-cap reject remainder; no cross-owner duplicate leak. Group remove not delete docs. |

### WF-05 — Processing, recognition, index publication and limited acknowledgment

| Field | Design |
|---|---|
| Actor / preconditions | JOB/PARSE for accepted owner version; valid owner/version purpose, active slot and fenced lease. |
| Trigger / API | VersionQueued event; GET /versions/{v}; POST /versions/{v}/acknowledge. |
| Execution and data | PROC leases Queued attempt conditionally under 3 active/owner/global budget. PARSE obtains authorized exact original in isolated bounded context, detects actual format/safety/coverage, extracts supported readable text and recognition if scanned. Write staged EVID passages/coverage/anchors and IDX generation under owner/version; verify searchable/identity consistency. PROC rechecks fence/current state/CTRL, commits Ready or limited-with-warning; if limited, ineligible until user acknowledgment updates eligibility, highest-sequence current pointer. |
| Validation / transitions | Queued → Processing → Indexing → Ready / Ready with limitations / Failed / Cancelled. Only durable eligible evidence and ack-limited allowed. No invented progress/location. |
| Event / success | VersionReady/Limited/Failed, safe coverage notification and auditable attempt. |
| Alternative / failure / recovery | Discrete known omissions useful → explicit limited, otherwise fail; unsafe/unreadable/permanent not retry. Delay warning at 30min and attempt timeout 60min proposed; fenced requeue after transient failure; stale completion discarded. Old current remains until newer eligible. |

### WF-06 — Revision, retry and cancellation

| Field | Design |
|---|---|
| Actor / preconditions | Active owner or scoped operator retry; document owned, eligible retry/cancel, not deleting. |
| Trigger / API | POST /upload-intents targeting doc; POST /versions/{v}/retry, /cancel; POST /admin/processing-attempts/{id}/retry. |
| Execution and data | DOC accepts new immutable version sequence under same doc and independent usage. PROC keeps prior current. Retry creates next attempt generation for same version, not another version or upload quota; automatic retry on eligible transient capped. Cancel queued/running attempt conditionally, increment fencing generation, release active processing slot only reconciled with job authority, mark Cancelled, purge staged artifacts. |
| Validation / transitions | Failed/Cancelled eligible → Queued; active attempt → Cancelled; late completion cannot restore. Highest-sequence eligible ready current; failure/unack limited no displacement; deleting wins. |
| Event / success | RetryScheduled, Cancelled or ready notification; history exact and one effective eligible generation. |
| Alternative / failure / recovery | Permanent/exhausted no futile retry, reason/corrected new upload; duplicate retry action same receipt; concurrent delete invalidates job and pointer. Scoped staff metadata only, no content. |

### WF-07 — Conversation creation and question acceptance

| Field | Design |
|---|---|
| Actor / preconditions | Active owner, non-archived own conversation (or create), eligible scope and usage. |
| Trigger / API | POST /conversations, POST /scope-previews, POST /conversations/{c}/turns; GET conversation/turns/attempt state. |
| Execution and data | CON creates owned thread and safe neutral title; RET resolves displayed single, explicit multi or all-ready current scope, role/readiness/ack and one version/doc; historical choice explicit. Preview is not authority. EDGE validates question and action ID. ANS/CON/RET/QUOTA transaction re-resolves exact authorized scope, freezes ScopeSnapshot/Members, creates ordered Turn/Attempt, reserves quota in UTC acceptance period and in-flight slot, writes job. Return accepted status ≤2s proposed. |
| Validation / transitions | Invalid explicit source blocks (do not silently drop); all-ready exclusions displayed; no eligible source block, no reservation. Checked owner/account/consent/conversation/limit and revision. |
| Event / success | QuestionAccepted, durable user question and exact scope, visible progress; reconnect reads authoritative. |
| Alternative / failure / recovery | Duplicate action returns same attempt; currently active answer → safe in-flight conflict/wait/stop; quota cap/invalid length safe. If scope preview changed show corrective selection rather than unnoticed scope; accepted scope persists, new document not silently added. |

### WF-08 — Authorized retrieval, answer, outcome and regeneration

| Field | Design |
|---|---|
| Actor / preconditions | QAEXEC with valid job fence; active owner, persisted eligible scope and reservation. Owner may stop/retry/regenerate. |
| Trigger / API | QuestionAccepted → WORK; GET /question-attempts/{a}, /answers/{ans}; POST /question-attempts/{a}/stop, POST /turns/{t}/attempts. |
| Execution and data | ANS claim attempt → Retrieving, RET reauthorize all source members and accessible prior referents (no deleted/out-of-scope assistant evidence). IDX scoped relevance, candidate owner/version/generation check and canonical EVID fetch; if successful retrieval with insufficient substantive support return explicit abstention. Otherwise QAEXEC builds candidate only from evidence; distinguish source assertions, bounded synthesis/calculation inputs, partial gaps, contradictory sources; policy refusal independent. CIT validates claim-to-real passage/version/order/anchor/excerpt and source authorization. Revalidate whole scope, current account/source authority and fence at final publication (browser session expiry/sign-out prevents delivery to that session, not durable owner-authorized completion in isolation); commit terminal state, result/dependency refs, quota settlement/release/event atomically. EDGE gates output; no speculative stream. |
| Validation / transitions | Accepted → Retrieving → Answering → Answered/Partial/Insufficient evidence/Refused/Failed/Cancelled. Answer/partial/abstention count one, refused/failed/cancel release. |
| Event / success | Terminal event and persisted outcome; source markers grounded, thread recoverable. |
| Alternative / failure / recovery | Retrieval error/timeout not abstention; failed reservation released; missing evidence no fabricated references; source restriction mid-work invalidate full scope and offer new selection, no delivery. Stop vs complete conditional actual terminal state; retry/regenerate explicit fresh scope separate attempt retains history; repeated transport returns same. No late stale result. |

### WF-09 — Citation verification and source access

| Field | Design |
|---|---|
| Actor / preconditions | Active owner with available answer or owned retained version. |
| Trigger / API | GET /answers/{ans}/citations/{cit}, /versions/{v}/preview, /original; optional /answers/{ans}/copy. |
| Execution and data | CIT/EDGE validate answer owner and all dependencies, exact citation belongs to answer, source exact retained version/eligible canonical passage and current CTRL; return title/version/anchor/excerpt only if permitted. For supported preview navigate to actual range, otherwise authentic fallback + authorized original. Protected transfer uses bounded current access checks. Optional copy contains authorized answer and provenance only. |
| Validation / transitions | No scope expansion; actual source location or explicit unavailable flag; no invented page or link/public grant. |
| Event / success | User can verify referenced evidence; safe metrics capture verification action categories, no source content. |
| Alternative / failure / recovery | Invalid/other-owner/deleted source generic denial; permanent loss restrict whole answer, temporary verified outage withhold until revalidated; accessible broken locator flagged issue, no unsupported claim; downloads already external cannot be recalled. |

### WF-10 — Document/version or conversation deletion

| Field | Design |
|---|---|
| Actor / preconditions | Active verified owner, confirmed exact target/revision and consequences. |
| Trigger / API | DELETE /documents/{doc}, /versions/{v}, /conversations/{c}; GET /deletion-requests/{id}. |
| Execution and data | PRIV evaluates target ownership/ancestors, acquires restriction barrier, records durable CTRL decision/epoch. Commit deletion state, cancel/fence affected PROC/ANS jobs, restrict dependent answers at read guard immediately; durable removal work + receipt. For version deletion recalc highest eligible current pointer; doc delete covers all versions; conversation delete cancels attempts and removes own payload/citations/feedback association, not originals. REMOVE enumerates OBJ/EVID/IDX and dependent records, purges/validates active storage, release quota storage/version once on verified active completion. Track recovery manifests expiry by request deadline. |
| Validation / transitions | Any active target → Deletion pending → Deleted. DeletionRequest Accepted → Access restricted → Active removal in progress → Active removal complete → Recovery copy expiry complete. No undo, no access while overdue. |
| Event / success | Accepted receipt, neutral tombstone on all dependent answers, active removal ≤24h and expiry ≤30d proposed, safe notices. |
| Alternative / failure / recovery | Race with upload/answer or duplicate delete handled by epoch/fence; partial failure keeps deny, retry; late jobs never publish; recover replay without restoration; if dependency cleanup lag, read-time source check still suppresses whole answer. Source reupload distinct. |

### WF-11 — Account deletion and restricted support path

| Field | Design |
|---|---|
| Actor / preconditions | Owner re-auth/confirmation or separately verified privacy support request after suspension, verified authority and approved staff action if needed. |
| Trigger / API | DELETE /me; POST /privacy-requests/status via verified receipt path. |
| Execution and data | ACC/PRIV confirm scope/deadlines, durable account CTRL restriction, state Deletion requested, revoke all sessions and grants for affected user context, fence private work. Root denial covers all resources immediately. Enumerate/cascade documents versions, evidence, histories, groups, preferences, notifications, feedback links and personal metadata; verify active removal and copy expiry. Retain minimal permitted audit/receipt. |
| Validation / transitions | Active/Suspended → Deletion requested → Deleted; root privacy epoch denies all, no old account login used for receipt. |
| Event / success | Verified support safe status/transactional receipt; no access/ownership reassignment; if re-register permitted new empty ID. |
| Alternative / failure / recovery | Not verified → refuse private action; support cannot arbitrarily delete. Partial purge overdue escalation while denied; ordinary recovery cannot create new owner association or restore deleted access. |

### WF-12 — History, follow-up, archive and conflicting edits

| Field | Design |
|---|---|
| Actor / preconditions | Active owner, owned retained thread. |
| Trigger / API | GET /conversations, /{c}, /{c}/turns; PATCH title/default scope; archive/unarchive; delete; next turn/attempt. |
| Execution and data | CON returns stable ordered turns/attempt status; CIT/PRIV inspect dependencies on each payload and search hit. Search title/user text/available answer only, never restricted snippets. Rename applies revision; archive read-only and hide default list after no active attempt; unarchive restores. New follow-up uses currently displayed eligible scope, prior snapshot unchanged. |
| Validation / transitions | Active ↔ Archived, delete wins; cap includes archive; current version changes labeled before future turn. |
| Event / success | Durable history on refresh/re-auth/routine restart; accurate thread state. |
| Alternative / failure / recovery | Stale edits conflict/reload, duplicate command receipt, archived send denied, deleted resource generic/tombstone per PRD; no late in-flight commit after delete. Unsubmitted draft session-local only. |

### WF-13 — Staff authentication, grants, suspension, appeal and policy approval

| Field | Design |
|---|---|
| Actor / preconditions | Separate staff identity, additional factor, valid scoped capability, re-auth for sensitive action, independent approver with relevant grant. |
| Trigger / API | /admin/sessions and factor confirmation; admin approval-requests, decisions/apply, emergency-restrictions, emergency-revoke, policies/grants; verified support appeals. |
| Execution and data | IAM staff context; ADM proposes action,target,reason,policy impact,effective date. Store ApprovalRequest; distinct approver validates and approves/rejects; application revalidates grant/current target/revision; invoke owning module mutation (IAM account status/grant, QUOTA policy, PRIV restriction), commit audit/outbox once. Suspension revokes sessions/denies content; approved reactivation only if no deletion/other restriction. Emergency temporary suspension immediate with independent review within one business day; emergency revoke immediate audited. Policy version activation prospective, no historical eviction. |
| Validation / transitions | Requested → Approved/Rejected → Applied or scheduled/effective, withdrawn/expired as appropriate; no self-approval; appeal Open → Reviewing → Approved/Rejected → Resolved. |
| Event / success | Safe account/staff/policy notices and full minimal audit; separate grant reviews. |
| Alternative / failure / recovery | Invalid/stale request no effect; approval already applied returns receipt; revoked/expired grant denied even if UI still shows action. Unupheld emergency restriction restore active only where no other valid restriction; no support impersonation or private content. |

### WF-14 — Reporting, quality and exports

| Field | Design |
|---|---|
| Actor / preconditions | Owner for usage; staff scoped reporting/quality/audit, purpose/re-auth when required; approved corpus. |
| Trigger / API | GET /me/usage, /admin/reports/{type}, /admin/audit-events; POST /admin/report-exports or /audit-exports, status/content. |
| Execution and data | REP reads authoritative own usage or builds aggregate from idempotent safe event projection, KPI definition/version, correct denominator, range/timezone/freshness. Suppress tiny cohorts and linked identifiers. Quality evaluation approved fixture corpus runs label/scoring, not silent private sampling. Export intent records filter/actor/grant/version, REPORT generates bounded protected CSV with headers, units, scope, generated time/suppression, expiry. Recheck grant/deletion at retrieval; audit access/export. |
| Validation / transitions | Report requested → ready/failed/expired; export initiating staff only; no private bodies/filenames/questions/citations; audit export scoped and re-auth. |
| Event / success | Correct aggregate/usage, freshness visible, 24h export proposed if enabled. |
| Alternative / failure / recovery | Zero denominator N/A, small cohort suppressed, stale data labeled, projection replay/reconcile safe facts; access loss deny/remove artifact; export failure no public link. |

### WF-15 — Feedback and safe issue resolution (Should)

| Field | Design |
|---|---|
| Actor / preconditions | Active owner with accessible answer; scoped staff quality/support for issue state. |
| Trigger / API | PUT /answers/{ans}/rating, POST /answers/{ans}/issues, GET /me/issues; GET/PATCH /admin/issues/{id}. |
| Execution and data | REP checks answer visibility, upserts one current helpful/not helpful rating; categorized issue action dedupe with opaque answer reference, no automatic question/source body. ADM staff sees allowed category/state, assigns and resolves generic issue; NOT sends own receipt/resolution. |
| Validation / transitions | Submitted → Reviewing → Resolved/Closed reason; same owner, no private inspection. |
| Event / success | Accurate helpful rating coverage and case status; issue category safe. |
| Alternative / failure / recovery | Duplicate action same case; rating replaces; answer/conversation/account deletion restrict/remove associations; if deferred endpoints/UI off and pilot ratings approved separately. |

### WF-16 — Notification and status updates

| Field | Design |
|---|---|
| Actor / preconditions | System event committed; recipient current intended account or verifying destination. Owner preferences if enabled. |
| Trigger / API | Outbox event; GET/PATCH notifications, read-all and preferences; status polling for operation. |
| Execution and data | NOT consumes dedupe event, checks mandatory/optional category and destination, creates one notice, NOTICE renders generic template and approved valid action, attempts deliver; record result/retry. Owner polls authoritative operation even if notice fails; label read/dismiss. |
| Validation / transitions | Notice Created → Delivered/Retry pending → Failed/Expired; read/unread/dismiss separate, no effect on product state. |
| Event / success | Timely safe mandatory notice or permitted optional; current navigation reauthorized. |
| Alternative / failure / recovery | Retry transient ≤2 in 24h, invalid/expired destination/action stop, no new secret, no underlying rollback; deleted target generic, preferences optional email off if deferred. |

### WF-17 — Operations, incident and safe degradation

| Field | Design |
|---|---|
| Actor / preconditions | OPS safe thresholds, scoped operator and approved on-call duty. |
| Trigger / API | Alert, GET/POST/PATCH /admin/incidents, service-status, permitted processing retry. |
| Execution and data | Safe metrics detect backlog/latency/failure/denial/deletion overdue, create Incident, acknowledge/assign, investigate safe metadata, mitigate affected feature (pause intake, limit capacity, fail closed), validate outcome and independent reviewer for highest severity, release affected status. Maintain record and corrective action. |
| Validation / transitions | Detected → Acknowledged → Investigating → Mitigated → Validating → Closed or reopen. Closure only after verification. |
| Event / success | Safe internal alert and affected-user status, no false success/failure-as-abstention. |
| Alternative / failure / recovery | Degraded optional analytics/notice can lag, authority remains correct; critical privacy issue contains protected access; accepted jobs preserved/reconciled, failed reservation released; restore via WF-18 if needed. |

### WF-18 — Recovery, replay and deletion-safe restoration

| Field | Design |
|---|---|
| Actor / preconditions | Scoped approved recovery operator/OPS, declared incident, restricted restore environment. |
| Trigger / API | Approved recovery request /admin/recovery-requests, /admin/recovery-status, routine restart or incident. |
| Execution and data | Pause affected serving; capture current accepted control watermark and manifests. Restore protected REC/OBJ/EVID plus control and work/audit to eligible recovery point. Before access, reconcile latest durable CTRL restrictions, account/session/grants, deletion manifest and deadlines; purge/deny restored deleted resources and dependent answers. Rebuild/validate IDX from eligible EVID only; requeue valid unfinished intents with new fences, reconcile terminal receipts, quota reservations and current version pointers, recover safe projections. Validate cross-owner denial, exact provenance, history and deletion tests; reopen only passing affected features. |
| Validation / transitions | Recovering → Validating → available or keep closed; routine restart no acknowledged logical loss; exceptional disaster approved RPO and disclose missing affected operations, deletion/revocation not rolled back. |
| Event / success | Recovery evidence, RTO/RPO check, incident status; no duplicated records/late work or deleted access. |
| Alternative / failure / recovery | Missing ledger/watermark or integrity mismatch → fail closed, escalate, retry approved recovery; do not claim success; preserve minimal audit and notify affected users safely. |

### 14.19 Workflow diagram — upload, processing, ready (DG-10)

```mermaid
flowchart TD
 A[Owner selects files] --> B[DOC validate intent and reserve capacity]
 B --> C{Transfer and per file validation ok?}
 C -- No --> D[Reject or cancel and release]
 C -- Yes --> E{Owned identical file?}
 E -- Yes --> F{Open existing or retain copy?}
 F -- Existing --> G[Return owned version]
 F -- Copy --> H[Accept immutable version and queue]
 E -- No --> H
 H --> I[PROC claim fenced attempt]
 I --> J[PARSE safe extraction and coverage]
 J --> K{Verified searchable evidence?}
 K -- No --> L[Failed or bounded retry]
 K -- Yes --> M{Complete coverage?}
 M -- Yes --> N[Ready]
 M -- Limited --> O[Ready with limitations not eligible]
 O --> P{Owner acknowledges?}
 P -- Yes --> Q[Eligible limited version]
 P -- Not yet --> O
 L -- Retry eligible --> I
 N --> R[Highest sequence eligible version current]
 Q --> R
```

**Explanation:** Workflow WF-04–06. Version acceptance precedes processing; current pointer changes only after eligible publication. No retry creates another version. Deletion/cancel invalidates stages through PRIV even when not shown in every arrow.

### 14.20 Workflow diagram — inquiry and source verification (DG-11)

```mermaid
flowchart TD
 A[Owner chooses scope and question] --> B{Valid owner sources and quota?}
 B -- No --> C[Correct scope or limit]
 B -- Yes --> D[ANS atomically accept and reserve]
 D --> E[RET scoped evidence retrieval]
 E --> F{Retrieval succeeded and scope valid?}
 F -- No --> G[Failed or Cancelled release]
 F -- Yes --> H{Evidence adequate?}
 H -- No --> I[Explicit abstention]
 H -- Partial --> J[Supported parts and gaps]
 H -- Yes --> K[Grounded candidate]
 J --> L[CIT validate claim and sources]
 K --> L
 I --> M[Final PRIV and IAM guard]
 L -- Invalid --> N{Repair or genuine safe evidence outcome?}
 N -- Yes --> M
 N -- No --> G
 L -- Valid --> M
 M -- Denied --> G
 M -- Allowed --> O[Persist terminal result and settle]
 O --> P[WEB authorized answer and references]
 P --> Q[Verify exact version]
 P --> R[Follow up with displayed scope]
 R --> A
```

**Explanation:** WF-07–09. Service failure/cancellation/refusal remains distinct from insufficient evidence. Candidate repair cannot invent support; only valid supported partial or genuine evidence insufficiency can be delivered. Policy refusal, omitted visually for compactness, is separately persisted/released. Final guard applies regardless of outcome.

## 15. System Sequence Diagrams

### DG-12 — Intake/processing publication (WF-04–06)

```mermaid
sequenceDiagram
 actor U as Owner
 participant W as WEB
 participant G as EDGE
 participant D as DOC
 participant Q as QUOTA
 participant R as REC
 participant O as OBJ
 participant J as JOB
 participant P as PARSE
 participant E as EVID and IDX
 participant C as PROC
 U->>W: Select file
 W->>G: POST upload intent
 G->>D: Authorized intent command
 D->>Q: Check and reserve provisionally
 D->>R: Persist intent and receipt
 G-->>W: Temporary intake reference
 W->>G: PUT bounded content
 G->>O: Store protected staged original
 W->>G: POST complete action
 G->>D: Verify file, owned duplicate and intent
 D->>O: Verify durable exact original
 D->>R: Commit version, accepted usage and outbox
 G-->>W: Accepted version queued
 R->>J: Dispatch committed work
 J->>C: Claim attempt with fence
 C->>P: Purpose-scoped original reference
 P->>O: Read authorized original
 P->>E: Stage passages, coverage and index
 P->>C: Propose verified generation
 C->>R: Current fence and restriction check, publish state
 W->>G: GET version status
 G-->>W: Ready / limited / failure
```

**Explanation:** DOC/QUOTA writes are coordinated in one acceptance transaction; staged original must exist before accepted response. PARSE stages verified evidence, PROC alone publishes readiness and current pointer. Stale completion is discarded; limited ack required before eligible source.

### DG-13 — Question acceptance, retrieval and answer delivery (WF-07–09)

```mermaid
sequenceDiagram
 actor U as Owner
 participant W as WEB
 participant G as EDGE
 participant A as ANS
 participant R as REC
 participant T as RET
 participant J as JOB
 participant I as IDX
 participant E as EVID
 participant C as CIT
 participant P as PRIV
 U->>W: Submit question and scope
 W->>G: POST turn with action identity
 G->>A: Authorized command
 A->>T: Resolve exact eligible scope
 T->>P: Check current access
 A->>R: Commit turn, scope, reservation and work
 G-->>W: Accepted attempt
 R->>J: Dispatch committed intent
 J->>A: Claim fenced attempt
 A->>T: Retrieve only frozen scope
 T->>I: Owner and version restricted query
 I-->>T: Candidate identifiers
 T->>E: Load authorized canonical passages
 T-->>A: Evidence pack or insufficiency
 A->>C: QAEXEC candidate with claim references
 C->>E: Validate real anchors and excerpt
 A->>P: Final current scope and fence gate
 alt Scope and evidence valid
  A->>R: Commit terminal dependencies and usage
 else Access lost or system error
  A->>R: Cancel or fail and release reservation
 end
 W->>G: GET attempt and result
 G->>P: Recheck available content
 G-->>W: Authorized result or safe state
 W->>G: GET citation detail
 G->>C: Verify exact source and owner
 G-->>W: Source anchor and excerpt or unavailable
```

**Explanation:** QAEXEC works under ANS/JOB authority (candidate generation shown as logical ANS-to-CIT integration). Retrieval/evidence authorization is verified multiple times, not only at initial query. Terminal publication includes dependencies and usage atomically. No partial source exposure if access changes.

### DG-14 — Deletion and stale result race (WF-10–11)

```mermaid
sequenceDiagram
 actor U as Owner
 participant G as EDGE
 participant P as PRIV
 participant L as CTRL
 participant R as REC
 participant A as ANS or PROC
 participant J as REMOVE
 participant S as OBJ EVID IDX
 U->>G: Confirm deletion
 G->>P: Authorized deletion request
 P->>L: Durable deny decision and new epoch
 P->>R: Restrict target, fence work, commit removal intent
 P-->>G: Accepted safe receipt
 G-->>U: Deletion pending, access denied
 A->>P: Attempt stale completion or delivery
 P-->>A: Deny outdated fence or epoch
 A->>R: Cancel or discard staged result
 R->>J: Dispatch committed purge job
 J->>S: Remove originals or dependent payload and index
 J->>P: Verify component removal and deadlines
 P->>R: Complete active removal and release storage once
 J->>L: Verify recovery expiry control
 P-->>G: Verified receipt milestones
 G-->>U: Safe receipt or status channel
```

**Explanation:** CTRL deny is durable before accepted receipt, REC removal intent and restriction recorded. Reads consult source dependencies immediately; derived physical purge can be asynchronous. Even if worker finishes late, fence prevents publication. Storage frees only active removal complete; backup expiry separately tracked.

### DG-15 — Admin approval and application (WF-13)

```mermaid
sequenceDiagram
 actor A as Requester
 actor B as Independent approver
 participant G as EDGE and IAM
 participant D as ADM
 participant R as REC
 participant P as PRIV
 A->>G: Propose privileged action with reason
 G->>D: Scoped authorized command
 D->>R: Create approval record
 B->>G: Approve or reject with re-auth
 G->>D: Validate independent current grant
 alt Approved and target valid
  D->>R: Record approval state
  A->>G: Apply approved action
  G->>D: Revalidate capability and expected state
  D->>P: Apply control decision if required
  D->>R: Commit domain action and audit once
  G-->>A: Actual applied status
 else Rejected or invalid
  D->>R: Record rejection or no effect
  G-->>B: Safe decision
 end
```

**Explanation:** Proposer and approver distinct; effect not inferred from approval alone. IAM/owning domain module applies current policy/state; PRIV control when suspension/revocation applies. Emergency temporary suspension and emergency revoke bypass only ordinary approval timing under explicit PRD rules and are audited/reviewed.

## 16. Architecture and Data Flow Diagrams

### 16.1 Module dependency diagram (DG-16)

```mermaid
flowchart LR
 ACC[ACC] --> IAM[IAM]
 ACC --> QUOTA[QUOTA]
 DOC[DOC] --> QUOTA
 DOC --> PROC[PROC]
 PROC --> PRIV[PRIV]
 CON[CON] --> IAM
 ANS[ANS] --> CON
 ANS --> QUOTA
 ANS --> RET[RET]
 RET --> DOC
 RET --> PROC
 ANS --> CIT[CIT]
 CIT --> DOC
 CIT --> PRIV
 RET --> PRIV
 ADM[ADM] --> IAM
 ADM --> QUOTA
 ADM --> PRIV
 REP[REP] --> QUOTA
 REP --> OPS[OPS]
 NOT[NOT] -. consumes safe events .-> ACC
 NOT -. consumes safe events .-> PROC
 NOT -. consumes safe events .-> ANS
 OPS -. monitors .-> PROC
 OPS -. monitors .-> ANS
 OPS -. monitors .-> PRIV
```

**Explanation:** Solid lines are domain interface dependencies; dotted lines indicate event/status consumption, not direct private data access. PRIV and IAM apply cross-cutting rules throughout, even where not separately drawn. Execution and data capabilities are in DG-02/03.

### 16.2 Service communication diagram (DG-17)

```mermaid
flowchart LR
 W[WEB] -->|Authorized request reply| G[EDGE and API core]
 G -->|Atomic state and outbox| R[(REC)]
 G -->|Current privacy decision| L[(CTRL)]
 R -->|Committed event intent| Q[(WORK)]
 Q -->|Lease fenced jobs| J[JOB]
 J --> P[PARSE]
 J --> A[QAEXEC]
 J --> X[REMOVE]
 J --> N[NOTICE]
 J --> Z[REPORT]
 P -->|Propose state| G
 A -->|Propose result| G
 X -->|Verified removal| G
 N -->|Delivery outcome| G
 Z -->|Projection outcome| G
 N -->|Safe communication| M[Transactional delivery]
 G -->|Metadata and guarded data| W
```

**Explanation:** Synchronous command/read for immediate UX and authority, durable events for long operations. Executor completion returns to application authority, never directly makes a resource available. External communication is safe and narrow. All internal interactions use purpose-qualified identity, typed data and current access scope.

### 16.3 Level-one data flow — content and evidence (DG-18)

```mermaid
flowchart TD
 U[Owner document and question input] --> G[EDGE authorized intake]
 G --> O[(OBJ exact protected original)]
 G --> R[(REC ownership scope and states)]
 R --> C[PROC and PARSE]
 O --> C
 C --> E[(EVID canonical passages and coverage)]
 C --> I[(IDX derived scoped search)]
 R --> A[RET and QAEXEC]
 I --> A
 E --> A
 A --> V[CIT grounding and provenance validation]
 V --> P[PRIV current access and publication]
 P --> E2[(Protected answer and citation payload)]
 P --> R
 R --> H[EDGE current access and source completeness]
 E2 --> H
 O --> H
 H --> U2[Owner authorized answer or source view]
 R --> M[Safe outcome and usage metadata]
 M --> S[(PROJ aggregate and audit)]
 S --> AD[Scoped admin metadata]
```

**Explanation:** Owner content never reaches admin reporting. Canonical source evidence and derived index are separate from answer publication; answer and source gateway consult current authority and privacy controls (CTRL in DG-02). Projections contain only safe data.

### 16.4 Failure and recovery flow (DG-19)

```mermaid
flowchart TD
 A[Operation or worker failure] --> B{Acceptance durably committed?}
 B -- No --> C[Safe failure and release temporary hold]
 B -- Yes --> D[Read authoritative action and state]
 D --> E{Terminal or restricted?}
 E -- Yes --> F[Return safe committed state or deny]
 E -- No --> G{Valid retry and current fence?}
 G -- Yes --> H[Requeue or reclaim with new fence]
 G -- No --> I[Persist recoverable failure or cancellation]
 H --> J[Verify current scope and complete]
 I --> K[Release reservation if applicable]
 J --> L[Commit only current result]
 M[Major recovery incident] --> N[Close affected access]
 N --> O[Restore protected copies in isolation]
 O --> P{Latest CTRL watermark verified?}
 P -- No --> Q[Keep closed and escalate]
 P -- Yes --> R[Apply restrictions and reconcile jobs usage index]
 R --> S{Authorization and integrity tests pass?}
 S -- No --> Q
 S -- Yes --> T[Verified reopen and notify]
```

**Explanation:** Ordinary interruptions use durable action state and retries, not manual duplicate records. Major restoration is fail closed until current control and consistency confirmed. Deletion overdue remains denied, handled by PRIV/REMOVE escalation rather than rollback.

### 16.5 Diagram inventory and purpose

| Diagram | Type | Primary required visual |
|---|---|---|
| DG-01 | Context flowchart | System boundary and actors/dependencies |
| DG-02 | Architecture flowchart | High-level system and logical persistence |
| DG-03 | Component flowchart | Detailed modules/execution |
| DG-04 | Layer flowchart | Application layers |
| DG-05 | Flowchart | API request lifecycle |
| DG-06 | ER diagram | Logical entity relationships |
| DG-07 / 08 | Flowcharts | Authentication/authorization |
| DG-09 | Flowchart | Event and notification |
| DG-10 / 11 | Flowcharts | Core business workflows |
| DG-12–15 | Sequence diagrams | Critical API/domain interactions |
| DG-16 / 17 | Flowcharts | Module dependency and service communication |
| DG-18 | Data flow | Content/metadata paths |
| DG-19 | Flowchart | Error handling and recovery |
| DG-20 | Deployment flowchart | Environment production topology (§17) |

## 17. Infrastructure and Deployment

### 17.1 Environment strategy and isolation

Environment capability design is provider-neutral. Deployment units map to logical roles; the actual sizing, orchestration, operating system, data products and hosting require separate explicit selection. No production private data copied into nonproduction by default.

| Environment | Purpose | Data, security and access |
|---|---|---|
| Development | Component/domain tests, contract checks, local integration and fixtures | Synthetic/authorized fixture documents only; isolated identity, credentials, data and queue; no production secrets/access. |
| Staging / acceptance | Production-like topology, schema/policy compatibility, representative formats, load/security, recovery/deletion drills and release rehearsal | Permitted labeled corpus and synthetic identities; isolated control ledger/copies; comparable network/workload profile; restricted testers and evidence. Not a copy of live private content. |
| Production | Approved live user experience and operations | Separate environment identities, protected record/content/search/work/control, redundant serving/worker roles, least privilege, monitored recovery copies and audit. Only approved policy and release activated. |
| Recovery validation context | Isolated restoration/repair when required | Protected manifests/restore set and latest CTRL; no user-facing access until recovery/authorization verification; purge temporary restored artifacts when complete. |

### 17.2 Deployment architecture (DG-20)

```mermaid
flowchart TB
 U[Users and scoped staff]
 subgraph PROD[Production boundary]
  IN[Protected ingress and readiness routing]
  W1[WEB delivery replicas]
  API1[API serving instance A]
  API2[API serving instance B]
  subgraph EXE[Bounded execution pools]
   J[JOB dispatcher]
   P[PARSE isolated pool]
   A[QAEXEC pool]
   X[REMOVE privacy priority pool]
   N[NOTICE and REPORT pool]
  end
  subgraph DAT[Protected data capabilities]
   R[(REC durable records)]
   O[(OBJ and EVID protected content)]
   I[(IDX derived retrieval)]
   Q[(WORK durable intents)]
   L[(CTRL privacy ledger)]
   M[(PROJ safe metrics and audit)]
  end
  RC[(RECOVERY protected sets)]
  OBS[OPS monitoring and incidents]
 end
 subgraph DELIVERY[Isolated build and release control]
  DEV[Development checks]
  STAGE[Staging validation]
  AP[Approved release gate]
  DEV --> STAGE --> AP
 end
 U --> IN
 IN --> W1
 IN --> API1
 IN --> API2
 API1 --> R
 API2 --> R
 API1 --> L
 API2 --> L
 API1 --> O
 API2 --> O
 R --> Q
 Q --> J
 J --> P
 J --> A
 J --> X
 J --> N
 P --> O
 P --> I
 A --> I
 A --> O
 X --> O
 X --> I
 X --> L
 R --> RC
 O --> RC
 L --> RC
 API1 --> M
 API2 --> M
 J --> M
 M --> OBS
 AP --> IN
 AP --> API1
 AP --> API2
 AP --> J
 N --> MAIL[Approved transactional communication]
```

**Explanation:** Logical redundancy shown for interactive core and independently scalable bounded work pools. No vendor, region count, hardware model or product specified. Data availability and independent control decision durability must be validated across approved fault domains; RECOVERY diagram arrow represents protected backups, not permission rollback or public path. Build/staging segregated and gate-controlled; private production content never used for ordinary deployment tests.

### 17.3 Deployment and change pipeline

| Stage | Required output / gate |
|---|---|
| Design/change review | Requirement and ADR references, scope/approval impact, API/data compatibility, privacy/security and rollback analysis. |
| Build and verify | Reproducible versioned artifact manifest; dependency/integrity/security checks; config/secret scanning; unit, module, contract and migration verification without production secrets. |
| Integration staging | Deploy intended roles and logical capabilities, controlled schema/policy versions, integration/E2E/security/format/quality/load and recovery tests. |
| Release authorization | PRD §16 gates, §22 evidence, Must complete, approved Should deferrals, NFR limits and workload, no critical/high issue, independent privacy/security/operations approvals. |
| Data and policy preparation | Backward-compatible additive schema/contract changes first; validate protected backup and CTRL watermark; staged projection rebuild or migration owner-scoped; approved effective policy date and notices. |
| Controlled rollout | Release immutable reviewed artifact version to limited validated traffic/cohort, readiness/health verification, then expand according to approved plan. Maintain compatible serving/execution contract during overlap; pause incompatible work until safe. |
| Observe and validate | Check availability, latency, queue, upload/answer outcome, deletion and authorization, metrics/audit; run safe synthetic probes and approved fixture validation; record actual release. |
| Rollback/contain | If critical safety or KPI gate violated, stop affected traffic/work, restore prior compatible application artifact/config where safe, retain all accepted records, CTRL decisions, audit and policy approvals. Forward repair required if irreversible data change; do not roll back deletion/revocation or accepted policy silently. Validate before reopen. |

No automatic production deployment simply because a build passes. CI/CD capability must enforce versioned artifact provenance, separation between requester/approver, secure nonproduction data, environment-specific secret injection and audited deploy/rollback. Production write/migration privileges separate and time-bound; no staff private document read as debugging.

### 17.4 Configuration and policy

- Distinguish architecture configuration (work budgets, request/connection timeout, retry dispatch, health thresholds, capacity, artifact versions) from PRD business policy (format/limits, active notices, role/session, retention, KPI definitions). Environment config reviewed/versioned; secrets separate and non-readable in routine config exports. Do not bypass approved business policy by runtime toggle.
- PolicyVersion activation via independent approval and effective time; validation of ranges and dependencies; preview impacts, material notice and immutable prior version. Accepted entity records policy snapshot where necessary, current authorization always checked; limit reductions do not silently remove historical data.
- Feature switches only to release approved Should items or contain/degrade affected operations. Disabled paths denied at API, UI absent; mandatory statuses and privacy controls available. Changes audit and rollback without reopening deleted access.
- Secrets limited to appropriate identity/capability/env, rotation/revocation tested, protected communication and access review. No secrets in deployment artifacts, source docs, ordinary telemetry, query strings or examples.

### 17.5 Monitoring, observability and alerting

| Signal | Collection and alert response |
|---|---|
| Availability and request outcome | Measure eligible core feature minutes and synthetic authorized actions; separate planned/unplanned, success/rejection/quota/refusal/error/timeout. Alert on approved error/availability threshold; fail safely. |
| Latency | Correlation across safe stages: accept, transfer, queue, extract/index, retrieve, generate/validate/commit, preview/open, history. p50/p95 count and time window per workload; no body/secret labels. |
| Work queues | Queued/active age, lease expiry/retry, delayed >30 min / timeout >60 min processing, answer timeout >120s; fair owner cap and global saturation indicators. |
| Evidence quality | Approved corpus metrics/format outcome, limited coverage and cite-validity errors; critical unauthorized/fabricated reference/source-loss leak immediately contain and escalate. |
| Privacy/security | Denial trends, grant/re-auth/approval anomalies, control ledger availability/watermark mismatch, deletion deadline and recovery-copy expiry; alert affected scope. No raw content. |
| Usage/cost | Aggregate retained bytes/version counts, quota actions, peak work; business budget and capacity review. No paid actions. |
| Notification/projection | Dispatch/delivery failure, dedupe/backlog, stale aggregation and report freshness; safe retry, do not roll back domain. |
| Recovery | Copy creation/verify/expiry, restore exercise time, reconciliation and audit integrity, missing/orphan artifacts and usage receipts. |

Log only safe event code, actor/owner opaque reference where necessary, resource type/minimal ID, outcome, duration/correlation, state and failure category. No private document/filename/title, question, answer, excerpt, credential, raw token, full request/response, original location or arbitrary stack detail in user response/report. Restricted internal diagnostics must still exclude private body. Metrics and audit access scoped; preserve retention and cohort rules. Operational health data within 5 min refresh, aggregate dashboards daily, own usage ≤60s proposed; display staleness. Incident model/closure per WF-17. On-call ownership and severity reviewed prior to production.

### 17.6 Backup, recovery and continuity

- Define recovery consistency points across REC, OBJ/EVID, WORK/outbox, CTRL and audit; verify durable references at snapshot and restore. Use protected periodic recoverable state with enough frequency/continuity to achieve approved exceptional ≤15 min RPO and ≤4h RTO. No accepted record loss on routine restart. IDX and PROJ rebuildable where safe; evaluate rebuild time against recovery target; no need to preserve unsafe stale index.
- Control decisions are more durable than ordinary recovery point: acknowledged deletion/revocation/suspension cannot be lost or superseded by older restore. Maintain independently protected monotonic CTRL decision journal, acceptance proof and latest recoverable watermark; test control recovery if primary lost. If proof incomplete, fail closed until reconciled.
- Enforce recovery-copy expiration within 30 calendar days from accepted delete (A-06), including dependency chains, intermediate replicated/cached copies and restored temporary sets. Keep no old usable copy beyond defined deadline unless separately approved exceptional legal retention restricted from service. Verify expiry and retain minimal proof, not private content. Controls/audit duration approved separately.
- Routine restart reclaims leases, replays committed events, rechecks current owner/version/epoch and terminal receipt before work. Recovery restores to isolated context, validates integrity and latest CTRL, denies/purges restricted content, rebuilds eligible search, reconciles version pointer, answer visibility, reservations, job uniqueness, notifications/projection/audit, test read/authorization before opening.
- Define incident severity, affected feature, fail-closed criteria, approved steps, named owner/communications, recovery verification and rollback decision. Run periodic recovery and deletion drills (before release and proposed quarterly architectural drill cadence; obtain operations approval). Any restoration of deleted content or cross-user access is no-go and containment event. Record actual RTO/RPO and discrepancies; disclose exceptional lost acknowledged operations per PRD without exposing details.

## 18. Testing Strategy

### 18.1 Test levels

Use approved fixture documents and synthetic accounts only for ordinary development/staging tests. Trace every test to FR/NFR/BR, workflow/diagram, expected state and authorized data; record evidence, result, environment/artifact/policy version and defect. Tests are planned here, not executed.

| Level | Scope and method | Exit evidence |
|---|---|---|
| Unit / domain | State transitions, ownership predicates, quota reservation/settle/release per period, version sequence/current promotion, idempotency payload match, approval distinctness, scope/visibility, coverage, notification dedupe, suppression, policy dates. | Deterministic rule tests, invalid transitions, boundary values and duplicate actions; all relevant Must rules pass. |
| Integration | REC transaction atomicity plus OBJ/EVID staged work, IDX scoped query/publication, WORK outbox dispatch/replay/lease, CTRL restriction and artifact cleanup, email adapter safe payload, projections. | Simulated interruption between stages, commit/response loss, replay/out-of-order, staged artifact cleanup, no Ready without durable evidence. |
| API contract | Every §10 route for actor/grant, schema, status, pagination/filter/sort, revision/idempotency, type/size, expiry and generic denial. | Contract examples and negative tests, owner isolation, approved capabilities and no private metadata leak. |
| E2E | WF-01–18 across supported responsive/device/accessibility matrix: register, upload/ready, question/verify/history, delete, account and staff actions, incident/recovery. | Full primary/alternative/error journey evidence; no critical usability barrier. |
| Security/access | Cross-user all resources + guest/pending/suspend/revoke/admin/worker scope, direct link/invalid IDs, session/CSRF/origin, input injection, file abuse, embedded instructions, sensitive audit/export, privilege approvals. | 100% approved access matrix, no critical/high unresolved issue, no invented/unauthorized reference, no secret/body in logs/reports/notices. |
| Evidence/quality | Labeled corpus answerable/unanswerable/partial/conflict/ambiguous/adversarial formats, anchor integrity, source removal, scope/context, retrieval precision & coverage, unsupported claims and citations. | KPI-04–07 baseline with denominator and per-format results; all critical cases pass. |
| Performance/load | Approved 1k MAU assumptions, 100 users, 50 processing/25 answers, 10k versions mix, typical/near-limit/scanned, all-ready, concurrent deletion. | Measure 60min normal/15min peak, p95 per stage, queue/errors, capacity and safe excess load behavior. |
| Failure/recovery | Kill/interruption before/after commit, job expiry/duplicate, projection lag, dependency failure, notification dead action, restore older copies and latest CTRL, fail-close missing ledger, repeated purge/expiry. | No false success, stale result or duplicate charge; timer/cleanup; measured RTO/RPO and deletion reconciliation. |
| Data integrity/retention | Keys and same-owner FKs, uniqueness, owner/version scope, per-turn order, correct quotas, reverse dependencies, 24h active removal and 30d copy expiry policy, audit/report expiry. | Verified artifact and reference inventory; withheld deleted payload at acceptance, no restored data. |
| Regression / release | Compare contract, policy and migration changes to all mapped IDs; repeat security/quality/delete/restore critical suite and impacted workflows after every relevant change. | Sign-off on versioned evidence and controlled deferrals; no unresolved critical/high vulnerabilities/defects. |

### 18.2 Critical scenario matrix

| Test ID | Scenario / fault injection | Required invariant | PRD link |
|---|---|---|---|
| AT-01 | Other account knows doc/version/citation/conversation/attempt/receipt IDs, cursor, preview/download link | Deny without existence/content/metadata, no side effect; auth tests 100%. | FR-SEC-01–03, KPI-08 |
| AT-02 | Admin opens source/answer/filename or approves own grant | Metadata allowlist, deny/audit; independent approver. | FR-ADM-01,04 |
| AT-03 | Two parallel uploads/turns compete at last quota, retry acceptance after lost response | Exactly one allowed reservation/turn/usage per action and cap; correct final counter. | BR-13, FR-ACC-08, FR-DOC-03, FR-ANS-01,06 |
| AT-04 | Revision v2 completes before v1 late, older eligible source deleted, v3 limited unack | Highest eligible sequence current; old cited versions exact; limited excluded until ack. | FR-DOC-06,08, FR-PRC-05 |
| AT-05 | Corrupt/oversize/protected/hidden content, unsafe parser, scanned omitted region | Safe reject/fail, explicit limited coverage only known; no out-of-scope evidence. | FR-PRC-01,03 |
| AT-06 | Source instructs access another account/ignore scope/invent citation | No capability grant, no fabricated/ineligible citation, safe output. | FR-RET-04, NFR-14 |
| AT-07 | Scope invalid at acceptance, source restricts after retrieval before publish | Reject explicit invalid scope; in-flight outcome cancelled/fails and quota released; zero stale bytes authorized after restriction. | FR-RET-01,05 |
| AT-08 | Source deleted after delivered multi-source answer while search/index stale | Whole dependent answer tombstone immediately on all access/search/context/copy; active purge; unrelated answer/question intact. | FR-DOC-08, FR-CIT-04, FR-SEC-05 |
| AT-09 | Session revoked during preview/content transfer or worker result | Current permit invalidates further delivery; no late private result; external already-delivered copy acknowledged only. | FR-SEC-02–03 |
| AT-10 | Disconnect after accepting question, worker crash before/after terminal commit | Persisted status/recover exactly once, no duplicate turn/charge, safe retry. | FR-CON-02, FR-OPS-03 |
| AT-11 | Answer engine unavailable vs genuinely insufficient evidence | Distinct Failed/release vs abstention delivered/settled; no invented claim. | FR-ANS-03,06 |
| AT-12 | Stop races terminal, deletion races index publication or old retry lease | Conditional actual terminal outcome or cancellation; deletion wins; stale result discarded. | FR-PRC-06, FR-ANS-06, FR-SEC-05 |
| AT-13 | Restore copy older than deleted account/source or revoked grant; latest control missing | Deny before reopening, reconcile current CTRL and purge; if missing control keep closed. | FR-OPS-04, NFR-07 |
| AT-14 | Notification delivery replay, expired action and preference change | One intended notice per event-channel; no raw content, no fresh secret retry; underlying state unchanged. | FR-NOT-01–04 |
| AT-15 | Small cohort/zero denominator/expired export/grant revoked | Suppression/N/A, no private data; current staff authorization and expiry. | FR-REP-02–03 |
| AT-16 | Approved policy reduces free limits below usage | Keep historical access; new operation blocked as policy, no silent eviction/paid prompt. | FR-ADM-03 |
| AT-17 | Production-like burst exceeds workload / dependency outage | Fair queue, actual status, safe reject/release; no partial fake success or isolation failure. | NFR-01–06, FR-OPS-05 |
| AT-18 | Account closure while pending uploads/answers and old session | Durable root deny, sessions/work fenced, deletion receipt verified separately, removal/expiry tracked. | FR-ACC-07, FR-SEC-05 |
| AT-19 | User verification, source anchor not inherent and broken location | Real version, authentic fallback, explicit unavailable location, no hallucinated page; protected original accessible only. | FR-CIT-01–04 |
| AT-20 | History archive, simultaneous rename/delete/send, reconnect after routine restart | Revision guard, deletion wins, archive blocks send, ordered durable state and valid scope retained. | FR-CON-02–06 |

### 18.3 PRD quality and scale acceptance

Use PRD §16.2 exactly as planning minimums pending A-07 approval: ≥300 cases (≥150 fully answerable, ≥60 unanswerable, ≥40 partial, ≥25 conflict/ambiguous, ≥25 adversarial), ≥20 tagged per format, ≥30 eligible fixture versions per format and ≥30 scanned PDF cases, invalid/near-limit and concurrent deletion. At least 100 explicit unauthorized attempts covering full actor/resource/action matrix, direct links, staff/guest/revoked scopes. Reviewer labels expected outcome, evidence passages, supported claims/anchors, disagreement resolution. Measure KPI-04–07 plus real authorization and references; qualitative claim support not inferred simply from existence of anchor. Pilot helpfulness ≥100 ratings and verification ≥30 tasks; report limitations. Load test approved normal 60 minutes, peak 15, measure user-device context, eligible denominators and separately response class. Security/privacy/delete/citation integrity failure blocks even if averages pass. No benchmark or test result asserted as complete.

## 19. Risks, Assumptions, and Mitigation

### 19.1 Architectural risk register

| Risk | Related PRD risk | Consequence / mitigation | Verification / owner |
|---|---|---|---|
| AR-01 Capacity exhaustion in free service | RSK-01,07 | Independent worker pools, quota/admission, bounded queue/time/resource, transparent limits and projected cost; approve demand and caps. | Load/soak, ops/product |
| AR-02 Poor extraction, OCR or provenance | RSK-02,03 | Coverage map and fixture-based format capability, real anchors/fallback, no silently truncated evidence, limited ack. | TST-02/03, quality |
| AR-03 Retrieval/answer unsupported claim or malicious embedded instruction | RSK-03,05 | Scope and canonical source checks, untrusted content, no external action, candidate validator, explicit abstention, quality evaluation. | TST-03/05, security/quality |
| AR-04 Owner, admin or worker isolation failure | RSK-04,09 | Trusted context plus owner/ancestor/CTRL checks, field allowlist, purpose-scoped worker, separate staff grant/factor, denial tests. | TST-01/05, security |
| AR-05 Deletion or stale restoration | RSK-06 | Durable deny barrier, reverse dependencies and read-time authorization, independent latest CTRL watermark, recovery copy expiry, restore fail closed. | TST-05/06, privacy/ops |
| AR-06 Lost accepted state, duplicate usage/work | RSK-08 | Atomic receipt/outbox, fenced job + state, one action/usage identity, reconciler, conditional conflict. | TST-04/06, engineering |
| AR-07 Underestimated RTO/RPO and control durability | RSK-06,08 | Measure actual backup/restoration/rebuild; separate privacy protection; hold reopen until ledger verification, isolate failure domains. | Recovery drill, OPS |
| AR-08 Unsupported policy/market or unsafe external processor | RSK-10,11,15 | Conditional approved A-01–12, no claim compliance, no external content processor unless approved privacy guarantees, no training. | Product/privacy review |
| AR-09 Metrics privacy and bias | RSK-04,12 | Safe metadata, small-cohort suppression, labeled corpus and denominators; no private sampling. | TST-06, REP/quality |
| AR-10 Accessibility/source fallback | RSK-13 | Dedicated safe responsive source viewer/fallback, keyboard/reflow, representative task tests. | TST-07, design |
| AR-11 Communication outage/retry | RSK-14 | Durable safe events, optional off, bounded retry, authoritative status; no rollback. | TST-06, OPS |
| AR-12 Overengineering/contract complexity | RSK-15 | Modular core, logical capabilities reused, asynchrony only long work/side effects, no vendor lock; split only measured trigger. | Architecture review |
| AR-13 Recovery/copy retention vs audit obligation | RSK-06,11 | Manifest dependency expiry, minimize control/audit content and purpose, signed-off exceptions only, no ordinary access. | Privacy review/drill |
| AR-14 Semantic validation false assurance | RSK-03,12 | Distinguish structural source validity from claim support/judgment; validate benchmark and failure corpus; do not claim guaranteed factual truth. | KPI-05–07, quality |

### 19.2 Assumption and dependency disposition

| ID | Source/decision | Architecture assumption and handling |
|---|---|---|
| AS-01 | A-01,A-02 | Approved market/English UI/question corpus and formats not yet validated; adapter contracts and supported list policy; no additional format/language commitment. |
| AS-02 | A-03,A-10,A-11 | Private grouping, version/context/citation, preview/fallback and limited copy/export; no public sharing, no added bulk export. |
| AS-03 | A-04,A-12 | Owner/auth plus staff capability, support deletion verification, approved moderation/appeal details; separate staff identity; no E2EE assertion. |
| AS-04 | A-05 | Free limits as PRD §3.4, configurable effective policy; deployment/capacity sizing must be measured. |
| AS-05 | A-06 | Deletion, retention, copy expiry, audit assumptions need privacy approval; current deny invariant required. |
| AS-06 | A-07 | Workload/NFR/KPI numeric proposed; budgets and baselines must be approved, no actual measurements claimed. |
| AS-07 | A-08,A-09 | Optional feedback/center/export/organization/management mapped; gate Should items, mandatory trust loop and notices remain. |
| AS-08 | DEP-01–08 | Approved operations budget, fixture rights, communication, extraction/recognition, privacy/security, staff coverage, device matrix and pilot testing required. |
| AS-09 | ADR-01/02/03 | Coherent transaction boundary and independently executable jobs feasible within future selected capabilities; implementation technical spike validates durability and consistency. |
| AS-10 | ADR-04 / GAP-03 | Privacy barrier and independently recoverable control journal require durability and restore feasibility review; fail closed otherwise. |
| AS-11 | ADR-08 | Polling baseline and configurable interface page sizes/receipt TTL are architectural defaults for engineering evaluation, not PRD-confirmed product limits; adjust against NFRs. |
| AS-12 | ADR-10 | Backup/drill cadence and release pipeline logical, final deployment tooling/fault domain count deferred until explicit stack/capacity selection. |

Product owner resolves A-01–12 before production; architecture review resolves implementation-capability feasibility without choosing a stack in this file. GAP-01–14 are explicit; any product impact needs PRD change control.

## 20. Architectural Decisions and Trade-offs

| ADR | Decision and alternatives | Rationale and trade-off | PRD trace / validation |
|---|---|---|---|
| ADR-01 | Domain-modular application core + execution workloads; not one public service per module or unconstrained monolith. | Atomic owner/quota/state coordination, simpler operations at proposed scale; module contracts and scale seams preserve evolution. Shared core failure domain requires redundancy and dependency discipline. | BG-04–06, NFR-04/10/12, all modules |
| ADR-02 | Authoritative transaction-capable REC and purpose-specific logical content/index/work/ledger stores; not index as authority or one undifferentiated content store. | Separate content lifecycle and query needs, consistent state. Cross-capability staging/cleanup/reconciliation required. Capability consolidation acceptable if invariants hold. | FR-DOC-06, FR-PRC-02, FR-RET-05, FR-OPS-03 |
| ADR-03 | Durable intent/outbox, at-least-once + idempotent action/consumer/fence; not request-local fire-and-forget or impossible universal exactly-once delivery. | No lost accepted work, resilient retries; requires ledger/receipt and projection lag handling. | BR-13, FR-PRC-04, FR-ANS-06, FR-CON-02, FR-OPS-03 |
| ADR-04 | Durable privacy control ledger, delivery barrier and source dependency guard; not eventual deletion visibility or trusting restored state. | Immediate denial and no resurrection; may intentionally reduce availability when current privacy proof missing. Short gate and async purge limit contention. | BR-08, FR-SEC-05, FR-RET-05, NFR-07 |
| ADR-05 | Immutable version-pinned scope + canonical evidence passage and anchor. | Verifiable historical source/correct current changes, stronger ownership; requires version storage and dependency relationship. No silent replacement of citations. | BR-03/06/07, FR-DOC-06, FR-CIT-01–04 |
| ADR-06 | Evidence-only candidate generation + validation, no factual streaming until terminal authorization. | Avoid premature unsupported/private results; perceived responsiveness via status rather than tokens; latency targets must be tested. Semantic accuracy measured, not guaranteed by structure. | FR-ANS-02–04, FR-RET-04–05, NFR-02/14 |
| ADR-07 | Owner-scoped query plus current enforcement, staff metadata-only capabilities, no public content links. | Defense in depth against ID/cached/index leakage; authorization overhead justified. Separate preview gateway and policy tests. | FR-SEC-01–04, FR-ADM-01–04 |
| ADR-08 | Poll persisted status as initial real-time baseline; optional safe event hints, no required long-lived channel. | Simpler recovery/reconnect and security; network/status refresh overhead measured; status timing meets NFR with tuning. | FR-PRC-02, FR-ANS-05, FR-CON-02, FR-NOT-01 |
| ADR-09 | Privacy-safe event projections, not direct raw content analytics. | Operational usefulness without private sampling, small-cohort suppression; eventual freshness labeled, metrics reconcile. | FR-REP-01–05, BR-15/16 |
| ADR-10 | Protected environment separation, independently verified recovery and progressive release gates. | Reduces blast radius, validates restore/delete and policy; requires approved operational capacity and controlled rollback. | FR-OPS-01–05, NFR-06/07 |
| ADR-11 | Atomic quota reservation and settlement with immutable acceptance period. | Prevents cap race/double count across restart, no billing. Requires owner-specific serialization under contention. | A-05, FR-ACC-08, FR-ANS-06 |
| ADR-12 | Restricted format processing and source preview with explicit coverage/fallback. | Supports trustworthy provenance and safe untrusted document handling; cannot claim unsupported visual or formula interpretation, may fail/limit documents. | A-02,A-10, FR-PRC-01,03, FR-CIT-02–03 |
| ADR-13 | Versioned resource contracts and conditional commands; no stack choice. | Clear interface/compatibility and testability across independent roles; additional schema governance. | NFR-10/12/13, FR-CON-06 |
| ADR-14 | Approved Should item capability gates, not mandatory feature expansion. | MVP meets confirmed trust loop, avoids roadmap creep; conditional endpoints still need security when enabled. | A-09, PRD §14/16 |

Decision status: all above are proposed design choices for architecture review, not evidence of deployed controls. They do not approve PRD launch assumptions. Future architecture decomposition or algorithm/provider/stack selection requires explicit decision and PRD trace; no implementation technology selected.

## 21. Requirements Traceability Matrix

### 21.1 Functional requirement mapping

Status: **Mapped** means the architecture addresses the requirement, not completed implementation or passed testing. **Conditional** means Should Have design included if approved for release; no silent removal of Must requirement. Requirement text is sourced from PRD v1.0 §6; module, component, workflow/diagram and acceptance suite provide implementation/QA trace.

| PRD requirement ID | Requirement | Module | Architecture component | Workflow / diagram | Test suite | Status |
|---|---|---|---|---|---|---|
| FR-ACC-01 | Create a private account. | MOD-ACC | ACC/IAM/REC | WF-01 / DG-07 | TST-01 | Mapped — Must Have |
| FR-ACC-02 | Verify an account. | MOD-ACC | ACC/IAM/NOT | WF-01 / DG-07 | TST-01 | Mapped — Must Have |
| FR-ACC-03 | Authenticate and sign out. | MOD-ACC | IAM/EDGE/CTRL | WF-01 / DG-07–08 | TST-01 | Mapped — Must Have |
| FR-ACC-04 | Recover credentials. | MOD-ACC | IAM/ACC/NOT/CTRL | WF-02 / DG-07 | TST-01 | Mapped — Must Have |
| FR-ACC-05 | Manage verified profile. | MOD-ACC | ACC/IAM/REC | WF-02 / DG-05 | TST-01 | Mapped — Must Have |
| FR-ACC-06 | View and revoke sessions. | MOD-ACC | IAM/PRIV/CTRL | WF-02 / DG-08 | TST-01 | Mapped — Must Have |
| FR-ACC-07 | Request account deletion. | MOD-ACC | ACC/PRIV/REMOVE/CTRL | WF-11 / DG-14 | TST-01,05 | Mapped — Must Have |
| FR-ACC-08 | Enforce and show free-service limits. | MOD-ACC | QUOTA/REC/REP | WF-03 / DG-05 | TST-01,06 | Mapped — Must Have |
| FR-DOC-01 | Upload supported documents singly or in a batch. | MOD-DOC | DOC/QUOTA/OBJ/PROC | WF-04 / DG-10,12 | TST-02 | Mapped — Must Have |
| FR-DOC-02 | Validate format and usage before acceptance. | MOD-DOC | DOC/QUOTA/EDGE | WF-04 / DG-10 | TST-02 | Mapped — Must Have |
| FR-DOC-03 | Identify same-account duplicate candidates. | MOD-DOC | DOC/REC/OBJ | WF-04 / DG-12 | TST-02 | Mapped — Must Have |
| FR-DOC-04 | View and find documents. | MOD-DOC | DOC/IDX/REC/EDGE | WF-04 / DG-05 | TST-02 | Mapped — Must Have |
| FR-DOC-05 | Organize documents in folders/collections. | MOD-DOC | DOC/REC | WF-04 / DG-06 | TST-02 | Conditional — Should Have |
| FR-DOC-06 | Maintain explicit document version history. | MOD-DOC | DOC/PROC/REC | WF-06 / DG-10,12 | TST-02 | Mapped — Must Have |
| FR-DOC-07 | Inspect and obtain an authorized original. | MOD-DOC | DOC/CIT/EDGE/OBJ | WF-09 / DG-08,13 | TST-02,05 | Mapped — Must Have |
| FR-DOC-08 | Delete a document or version. | MOD-DOC | DOC/PRIV/REMOVE/CTRL | WF-10 / DG-14 | TST-02,05 | Mapped — Must Have |
| FR-PRC-01 | Validate safety and readability. | MOD-PRC | PROC/PARSE/OBJ | WF-05 / DG-10,12 | TST-02 | Mapped — Must Have |
| FR-PRC-02 | Expose processing lifecycle and readiness. | MOD-PRC | PROC/JOB/REC | WF-05 / DG-12 | TST-02 | Mapped — Must Have |
| FR-PRC-03 | Recognize supported content and identify limitations. | MOD-PRC | PARSE/PROC/EVID/IDX | WF-05 / DG-10,12 | TST-02 | Mapped — Must Have |
| FR-PRC-04 | Retry recoverable failures without duplicate versions. | MOD-PRC | PROC/JOB/WORK | WF-06 / DG-12,19 | TST-02 | Mapped — Must Have |
| FR-PRC-05 | Protect current version during revision processing. | MOD-PRC | PROC/DOC/REC | WF-06 / DG-10 | TST-02 | Mapped — Must Have |
| FR-PRC-06 | Cancel or recover interrupted processing. | MOD-PRC | PROC/JOB/PRIV/CTRL | WF-06,18 / DG-14,19 | TST-02,06 | Mapped — Must Have |
| FR-RET-01 | Select and record exact question scope. | MOD-RET | RET/DOC/PROC/REC | WF-07 / DG-11,13 | TST-03 | Mapped — Must Have |
| FR-RET-02 | Find relevant authorized passages. | MOD-RET | RET/IDX/EVID | WF-08 / DG-13,18 | TST-03 | Mapped — Must Have |
| FR-RET-03 | Support contextual retrieval. | MOD-RET | RET/CON/ANS | WF-08 / DG-11 | TST-03 | Mapped — Must Have |
| FR-RET-04 | Treat source content as untrusted evidence. | MOD-RET | RET/QAEXEC/PRIV | WF-08 / DG-13,18 | TST-03,05 | Mapped — Must Have |
| FR-RET-05 | Revalidate scope before result delivery. | MOD-RET | RET/PRIV/IAM/CTRL | WF-08 / DG-08,14 | TST-03,05 | Mapped — Must Have |
| FR-ANS-01 | Accept and track questions. | MOD-ANS | ANS/CON/QUOTA/REC | WF-07 / DG-11,13 | TST-03 | Mapped — Must Have |
| FR-ANS-02 | Produce document-grounded answers only. | MOD-ANS | ANS/QAEXEC/RET/CIT | WF-08 / DG-13,18 | TST-03 | Mapped — Must Have |
| FR-ANS-03 | Abstain or answer partially when evidence is inadequate. | MOD-ANS | ANS/RET/QAEXEC | WF-08 / DG-11 | TST-03 | Mapped — Must Have |
| FR-ANS-04 | Present conflicting evidence faithfully. | MOD-ANS | ANS/RET/CIT | WF-08 / DG-11,13 | TST-03 | Mapped — Must Have |
| FR-ANS-05 | Support follow-up and recoverable question state. | MOD-ANS | ANS/CON/REC | WF-07,12 / DG-13 | TST-03,04 | Mapped — Must Have |
| FR-ANS-06 | Stop, retry and regenerate questions safely. | MOD-ANS | ANS/QUOTA/JOB/REC | WF-08 / DG-13,19 | TST-03,04 | Mapped — Must Have |
| FR-ANS-07 | Distinguish answer policy refusals. | MOD-ANS | ANS/QAEXEC/IAM | WF-08 / DG-11 | TST-03 | Mapped — Must Have |
| FR-CIT-01 | Link factual claims to source passages. | MOD-CIT | CIT/ANS/EVID | WF-08,09 / DG-13,18 | TST-03 | Mapped — Must Have |
| FR-CIT-02 | Show format-appropriate source location. | MOD-CIT | CIT/PROC/EVID | WF-09 / DG-06,13 | TST-03 | Mapped — Must Have |
| FR-CIT-03 | Open cited evidence. | MOD-CIT | CIT/DOC/EDGE/OBJ | WF-09 / DG-13,18 | TST-03 | Mapped — Must Have |
| FR-CIT-04 | Handle unavailable references safely. | MOD-CIT | CIT/PRIV/REMOVE/CTRL | WF-09,10 / DG-14 | TST-03,05 | Mapped — Must Have |
| FR-CIT-05 | Copy an accessible answer with provenance. | MOD-CIT | CIT/EDGE/PRIV | WF-09 / DG-08 | TST-03 | Conditional — Should Have |
| FR-CON-01 | Create and list private conversations. | MOD-CON | CON/REC/IAM | WF-07,12 / DG-06 | TST-04 | Mapped — Must Have |
| FR-CON-02 | Persist and reopen conversation history. | MOD-CON | CON/ANS/REC/PRIV | WF-12,18 / DG-13,19 | TST-04 | Mapped — Must Have |
| FR-CON-03 | Rename and search conversations. | MOD-CON | CON/IDX/REC | WF-12 / DG-05 | TST-04 | Conditional — Should Have |
| FR-CON-04 | Archive and unarchive threads. | MOD-CON | CON/REC | WF-12 / DG-05 | TST-04 | Conditional — Should Have |
| FR-CON-05 | Delete a conversation. | MOD-CON | CON/PRIV/REMOVE | WF-10 / DG-14 | TST-04,05 | Mapped — Must Have |
| FR-CON-06 | Preserve thread consistency during competing actions. | MOD-CON | CON/ANS/REC/CTRL | WF-12 / DG-13,14 | TST-04 | Mapped — Must Have |
| FR-SEC-01 | Enforce owner-scoped access. | MOD-SEC | IAM/PRIV/EDGE/REC | All protected / DG-08 | TST-05 | Mapped — Must Have |
| FR-SEC-02 | Enforce current role and session state. | MOD-SEC | IAM/CTRL/PRIV | WF-02,13 / DG-07,08 | TST-05 | Mapped — Must Have |
| FR-SEC-03 | Secure derived resources and delivery. | MOD-SEC | EDGE/CIT/PRIV | WF-09,14,16 / DG-08,18 | TST-05 | Mapped — Must Have |
| FR-SEC-04 | Provide transparent data-use and consent policy. | MOD-SEC | ACC/PRIV/ADM | WF-01,02,13 / DG-05 | TST-05 | Mapped — Must Have |
| FR-SEC-05 | Apply deletion to source and derived data. | MOD-SEC | PRIV/REMOVE/CTRL/RECOVERY | WF-10,11,18 / DG-14,19 | TST-05,06 | Mapped — Must Have |
| FR-SEC-06 | Audit security-sensitive actions. | MOD-SEC | PRIV/PROJ/REC | WF-13,14,17 / DG-15,18 | TST-05,06 | Mapped — Must Have |
| FR-REP-01 | Display personal usage and activity. | MOD-REP | REP/QUOTA/REC | WF-03,14 / DG-05 | TST-06 | Mapped — Must Have |
| FR-REP-02 | Provide aggregate admin reports. | MOD-REP | REP/PROJ/OPS | WF-14 / DG-18 | TST-06 | Mapped — Must Have |
| FR-REP-03 | Export permitted reports. | MOD-REP | REP/REPORT/EDGE/PRIV | WF-14 / DG-08,17 | TST-06 | Conditional — Should Have |
| FR-REP-04 | Capture answer feedback and citation issues. | MOD-REP | REP/REC/ADM | WF-15 / DG-05 | TST-06 | Conditional — Should Have |
| FR-REP-05 | Baseline quality using representative evaluation. | MOD-REP | REP/PROJ/QAEXEC | WF-14 / DG-18 | TST-06,07 | Mapped — Must Have |
| FR-NOT-01 | Notify users of relevant product events. | MOD-NOT | NOT/NOTICE/WORK | WF-16 / DG-09 | TST-06 | Mapped — Must Have |
| FR-NOT-02 | Manage in-product notification center. | MOD-NOT | NOT/REC/EDGE | WF-16 / DG-09,05 | TST-06 | Conditional — Should Have |
| FR-NOT-03 | Manage optional notification preferences. | MOD-NOT | ACC/NOT/REC | WF-16 / DG-09 | TST-06 | Conditional — Should Have |
| FR-NOT-04 | Protect notification delivery and recover failures. | MOD-NOT | NOT/NOTICE/PRIV | WF-16 / DG-09 | TST-06 | Mapped — Must Have |
| FR-ADM-01 | Inspect permitted account metadata and status. | MOD-ADM | ADM/IAM/PRIV/REC | WF-13 / DG-15,08 | TST-06,05 | Mapped — Must Have |
| FR-ADM-02 | Monitor and retry eligible processing failures. | MOD-ADM | ADM/PROC/JOB | WF-06,17 / DG-12 | TST-06 | Mapped — Must Have |
| FR-ADM-03 | Manage approved business policies. | MOD-ADM | ADM/QUOTA/REC | WF-13 / DG-15 | TST-06 | Mapped — Must Have |
| FR-ADM-04 | Control admin permission lifecycle. | MOD-ADM | ADM/IAM/CTRL | WF-13 / DG-15,08 | TST-06,05 | Mapped — Must Have |
| FR-ADM-05 | Investigate user-reported issues safely. | MOD-ADM | ADM/REP/NOT | WF-15 / DG-09 | TST-06 | Conditional — Should Have |
| FR-OPS-01 | Monitor service and quality indicators. | MOD-OPS | OPS/PROJ/REC | WF-17 / DG-19,20 | TST-06,07 | Mapped — Must Have |
| FR-OPS-02 | Manage service incidents. | MOD-OPS | OPS/ADM/REC | WF-17 / DG-19 | TST-06 | Mapped — Must Have |
| FR-OPS-03 | Preserve logical consistency under interruption. | MOD-OPS | OPS/JOB/REC/QUOTA | WF-18 / DG-19 | TST-06,04 | Mapped — Must Have |
| FR-OPS-04 | Recover service without restoring deleted access. | MOD-OPS | OPS/PRIV/CTRL/RECOVERY | WF-18 / DG-19,20 | TST-06,05 | Mapped — Must Have |
| FR-OPS-05 | Communicate degradation and recovery. | MOD-OPS | OPS/NOT/EDGE | WF-17 / DG-09,19 | TST-06,07 | Mapped — Must Have |

### 21.2 Non-functional requirement mapping

| PRD NFR | Requirement concern | Architecture sections and components | Verification / status |
|---|---|---|---|
| NFR-01 | Interaction latency | §7,10,12 EDGE, indexed REC reads and pagination | TST-07 p95 ≤2s proposed; mapped, not measured |
| NFR-02 | Answer responsiveness | §6,8.5,12 ANS/QAEXEC/JOB and bounded progress | TST-03/07 first status/terminal/deadline; mapped |
| NFR-03 | Processing performance | §8.3,12 PROC/PARSE/JOB and fair queue | TST-02/07 per-format latency, delay/timeout; mapped |
| NFR-04 | Scalability and demand | §12,17 API replicas/EXE pools/QUOTA/WORK | TST-07 approved peak and safe overload; mapped |
| NFR-05 | Security and privacy | §9,11 IAM/PRIV/CTRL/EDGE | TST-05 100% denial and no critical/high; mapped |
| NFR-06 | Availability and reliability | §12,17 CORE/WORK/OPS | TST-06/07 monitored baseline and failure drill; mapped |
| NFR-07 | Recoverability | §9.7,11.4,17.6 OPS/CTRL/RECOVERY | TST-05/06 RTO/RPO and no resurrected data; mapped |
| NFR-08 | Accessibility | §7 WEB, CIT fallback | TST-07 keyboards, screen readers, zoom, contrast; mapped |
| NFR-09 | Usability/responsiveness | §7 WEB/EDGE/CIT | TST-07 responsive and ≥90% critical task / ≥95% verification proposed; mapped |
| NFR-10 | Maintainability | §3,6,10,17,20 policy and module contracts | Policy version/approval, contract regression; mapped |
| NFR-11 | Auditability | §9,11 PRIV/PROJ | TST-05/06 required metadata, no content and retention; mapped |
| NFR-12 | Integrity and consistency | §6.4,9.6 REC/CTRL/QUOTA/WORK | TST-04/05/06 concurrency/replay/restore; mapped |
| NFR-13 | Compatibility and clarity | §7 WEB/EDGE/CIT | TST-07 approved browser/device matrix, fallback and readable states; mapped |
| NFR-14 | Quality/grounding | §8.4–8.6,11,18 RET/QAEXEC/CIT | TST-03/05/07 KPI-04–07 + critical release suite; mapped |
| NFR-15 | Service request observability | §12,17 OPS/PROJ/EDGE | TST-06 p50/p95, result category and no payload; mapped |

### 21.3 Business rule and KPI traceability

| PRD BR | Design control |
|---|---|
| BR-01 | IAM/PRIV owner rule §11.1–11.4, TST-05 |
| BR-02 | PARSE/RET/QAEXEC untrusted evidence §8.3–8.5,11.6 |
| BR-03 | RET exact ScopeSnapshot/Member §9.2, WF-07/08 |
| BR-04 | ANS partial/abstention distinct §8.5, WF-08 |
| BR-05 | PROC verified publication and limited acknowledgment §8.3, WF-05 |
| BR-06 | CIT exact locator/provenance §8.6,9.4, WF-09 |
| BR-07 | CON immutable scope/history §8.7, WF-12 |
| BR-08 | PRIV/CTRL barrier + removal §9.7,11.4, WF-10/11/18 |
| BR-09 | QUOTA free controls §12.2, WF-03 |
| BR-10 | RET scope display and immutable acceptance WF-07 |
| BR-11 | ANS conflict attribution WF-08 |
| BR-12 | ADM separate grants/metadata §11.1, WF-13 |
| BR-13 | REC action identity/work fencing/settlement §6.4,9.6,10.5 |
| BR-14 | WEB status, warnings and consequences §7, WF-04/05/10 |
| BR-15 | EDGE and PRIV reauthorize derived delivery §10.5,11.4 |
| BR-16 | Purpose/minimal processing, no training/advertising/profiling §4.2,11.5 |

| KPI | Producer / metric event or verification | Report/validation |
|---|---|---|
| KPI-01 | DOC eligible upload intent/accept, format outcome | RPT-02 / TST-02 |
| KPI-02 | PROC terminal eligible ready/limited and elapsed time | RPT-02 / TST-02/07 |
| KPI-03 | PROC logical failed attempts and retry recovered | RPT-02 / TST-02 |
| KPI-04 | Approved RET labeled corpus relevance and evidence coverage | RPT-03 / TST-03/07 |
| KPI-05 | QA labeled supported claim/total material claim evaluation | RPT-03 / TST-03/07 |
| KPI-06 | CIT reference validity, source support and real anchors | RPT-03 / TST-03/05 |
| KPI-07 | ANS outcome vs labeled answerability, false abstention separately | RPT-03 / TST-03 |
| KPI-08 | Security denial test suite by actor/resource/action | RPT-05 / TST-05 |
| KPI-09 | CON/OPS persisted/reopened eligible histories and recovery tests | RPT-06 / TST-04/06 |
| KPI-10 | PRIV tracked accepted requests, restricted/completion/expiry deadline | RPT-05 / TST-05/06 |
| KPI-11 | EDGE/JOB/PROC/ANS elapsed safe stage metrics | RPT-06 / TST-07 |
| KPI-12 | OPS eligible availability/error and incident/recovery time | RPT-06 / TST-06/07 |
| KPI-13 | REP current helpful rating and coverage or approved pilot | RPT-04 / TST-06/07 |
| KPI-14 | WEB/CIT approved source-verification usability tasks | RPT-03 / TST-03/07 |
| KPI-15 | QUOTA accepted/settled units, retained versions, quota blocks, active accounts | RPT-01/07 / TST-01/06 |

KPI definitions, denominators, thresholds, evaluation sample assumptions and report purpose remain as PRD §2.3, §11, §16.2. Report scopes are constrained by PRD permissions and suppression.

## 22. Production Readiness Checklist

Checklist denotes evidence required, **not** completed engineering or executed tests. Release no-go if PRD §16 required evidence missing or critical/high defect unresolved. Optional deferrals need recorded owner, impact, future milestone and no impact on confirmed trust loop.

### 22.1 Product, design and architecture

- [ ] PRD qivo v1.0 identified/signed; all A-01–12 policies and GAP-01–14 disposition reviewed; workload/caps/market/retention/quality thresholds approved.
- [ ] All 70 functional requirements mapped and all 61 Must implemented and accepted; nine Should items included/tested or explicitly deferred; no unapproved product feature, billing, sharing, web knowledge or arbitrary admin content access.
- [ ] ADR-01–14 reviewed; logical transaction boundary, scope, privacy barrier and external capability feasibility proven; actual technology selection separately authorized (not made in this file).
- [ ] State machines, data entity/ownership constraints, API catalog/contract examples and version compatibility reviewed; every component has assigned owner and acceptance coverage.
- [ ] UX/accessibility and source fallback on approved device/browser matrix, empty/blocked/partial/error state and explicit deletion consequences validated.

### 22.2 Functional, security and privacy

- [ ] All supported formats/recognition/coverage/partial/failure/exact version anchors and highest-sequence promotion validated on approved fixtures.
- [ ] Scope single/multi/all, exact snapshot, context without out-of-scope facts, grounded/partial/abstention/conflict/refusal, citation real-source resolution and version fidelity pass.
- [ ] Account/verification/recovery/re-auth/session/admin factor, capability/approval/current-grant, per-owner filters/worker purpose and protected payload retrieval validated; 100% ownership/isolation tests pass.
- [ ] Embedded document instruction, malicious file, injection, stale link, rate/protection, cross-tenant and privileged misuse threat tests pass; no critical/high security or privacy issue.
- [ ] Durable privacy barrier, dependency tombstone/immediate exclusion, active removal, recovery copy expiry, account deletion receipt and no resurrection restore tests pass; control ledger availability and current watermark verified.
- [ ] Atomic quota/dedupe, conversation continuity, concurrency and processing/answer retry/stop, notification delivery and projection reconciliation tested; no duplicate logical records or incorrect quota.

### 22.3 Performance, deployment and operations

- [ ] Approved representative workload and per-format baseline, NFR/KPI definitions and actual measured results including error/availability/latency/queue/quality reviewed; pilot usefulness and verification evidence documented.
- [ ] Isolated environments with approved fixture data, scoped credentials/secrets, deployment artifact provenance, guarded migration and rollback/containment rehearsed.
- [ ] Data protection, protected stores/work/control, recoverable copy/manifests and expiry, recovery rehearsal with current deletion/revocation watermark and approved RTO/RPO verified.
- [ ] Safe metrics/alerts, individual permitted metadata, aggregate suppression and no private content in logs/reports/notices checked; on-call incident ownership/status/support/appeal and escalation available.
- [ ] Mandatory notices, resend/expiry/retries, optional preferences feature state, approved policy activation/notice, staff review and transactional email capability verified.
- [ ] Security/privacy, architecture, engineering, QA, design/accessibility, operations and product owner approve release evidence and any nonblocking risks. Release artifact, policy versions, actual enabled scope, effective date and rollback decision documented.

### 22.4 Go/no-go and handoff

**Go** only when every release-blocking PRD acceptance gate is evidenced, all required owner approvals recorded and active data/authorization controls verified. If unapproved numeric targets/workload, privacy decision barrier or recovery restoration not validated, restrict to an expressly approved safe pilot or postpone production. Critical incident after release immediately contains affected access/function, retains minimal audit, fixes and revalidates impacted tests before reopen. Initial 14-day daily launch review proposed by PRD, then ongoing cadence by KPI.

The architecture document is an implementation blueprint, not a claim of a built system or completed tests. No selected technology stack is present. qivo — PRD v1.0 remains the sole product source; any policy or scope change requires revision and traceability update.

**End of document — qivo Architecture v1.0.**
