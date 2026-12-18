# qivo — Product Requirements Document

**Version:** 1.0  
**Date:** 18 December 2026  
**Product category:** Document intelligence and evidence-grounded question answering  
**Tagline:** Ask. Explore. Understand.  
**Document status:** Finalized product specification for planning and delivery; proposed operating policies and launch thresholds require business approval before production release.

| Document control | Definition |
|---|---|
| Product owner | Accountable for scope, priorities, business-policy approval and release authorization. |
| Intended readers | Business stakeholders, product and project managers, business analysts, UI/UX designers, development teams, QA, privacy/security reviewers and operations. |
| Scope authority | This document is the baseline for product behavior, acceptance and change control. |
| Source | Project idea and outcomes supplied by the requester; subsequent discovery recommendations and product naming discussion. |
| Commercial direction | Free product, carried forward from the prior clarification exchange; no subscriptions, paid upgrades, advertising or payments in the initial release. |
| Change control | Changes affecting scope, permissions, evidence integrity, limits, retention or launch targets require product-owner review, impact assessment and updated acceptance criteria. |

**Requirement conventions**

- **Confirmed (C):** Explicit project intent or follow-up direction: the name **qivo**, free-product direction carried forward from the clarification exchange, private and secure access, document upload and processing, authorized evidence, citations, abstention, persistent conversations, document/conversation management, deletion, and operational verification.
- **Assumption (A):** A recommended functional detail or business policy not explicitly confirmed in the supplied conversation. Assumptions are concrete planning defaults, not representations of user approval.
- **Must Have (M):** Mandatory for the launch baseline. **Should Have (S):** Valuable and expected if validated before launch; otherwise follow the controlled deferral rules in §14 and §16. **Could Have (C):** Future enhancement only, not required for launch.
- Functional requirements are defined once in §6, identified by `FR-<module>-NN`, with corresponding modules in §5. Business goals, rules and non-functional requirements are identified by `BG-NN`, `BR-NN` and `NFR-NN`. Cross-references use these identifiers.
- The terms *processing*, *indexing*, *retrieval*, *service request*, and *answer generation* describe observable product behavior, not implementation choices.

## Table of Contents

1. [Product Overview](#1-product-overview)
2. [Business Requirements](#2-business-requirements)
3. [Product Scope](#3-product-scope)
4. [User Roles & Permissions](#4-user-roles--permissions)
5. [Modules & Functionalities](#5-modules--functionalities)
6. [Functional Requirements](#6-functional-requirements)
7. [End-to-End User Workflows](#7-end-to-end-user-workflows)
8. [Data Requirements](#8-data-requirements)
9. [Non-Functional Requirements](#9-non-functional-requirements)
10. [Security & Access Control](#10-security--access-control)
11. [Reports & Analytics](#11-reports--analytics)
12. [Notifications & Communication](#12-notifications--communication)
13. [Edge Cases & Exception Handling](#13-edge-cases--exception-handling)
14. [MVP & Product Roadmap](#14-mvp--product-roadmap)
15. [Risks & Dependencies](#15-risks--dependencies)
16. [Acceptance & Release Criteria](#16-acceptance--release-criteria)

## 1. Product Overview

### 1.1 Product name

**qivo** — a private, document-grounded question-answering product for finding, understanding and verifying information across user-provided documents.

### 1.2 Product vision

Enable users to securely bring their own documents, ask natural-language questions, and receive useful answers backed by verifiable references to their original source material. Make uncertainty and insufficient evidence visible rather than presenting unsupported information as fact.

### 1.3 Product purpose

Reduce the time and effort required to extract meaning from long documents, compare passages, locate facts and understand supporting evidence while preserving document ownership, confidentiality and the user's ability to independently verify each answer.

### 1.4 Problem statement

- Manual reading and keyword search often require knowing exact terminology, searching individual files and reviewing many pages.
- Users may need to synthesize evidence across several passages or documents.
- Answers without traceable evidence create verification costs and can encourage misplaced confidence.
- Lost conversations, unexplained processing errors and inconsistent deletion undermine trust.
- Unauthorized retrieval or citation exposure can disclose private information.

### 1.5 Proposed solution

qivo provides an authenticated private document library, visible processing and readiness states, question-scope selection, conversation-based document search and answers, source-linked evidence, explicit insufficient-evidence outcomes, and self-service document and conversation management. The product supports operational oversight without default access to private document contents.

### 1.6 Business objectives

| Goal | Objective | Outcome trace |
|---|---|---|
| BG-01 | Reduce time to locate and understand information. | Successful upload, ready documents, relevant retrieval, useful answers. |
| BG-02 | Establish trust through grounding and verification. | Correct citations, evidence coverage, appropriate abstention. |
| BG-03 | Preserve privacy and ownership. | Isolated accounts, authorized sources, verified deletion. |
| BG-04 | Enable continuity and recoverability. | Persistent conversations, actionable errors, recovery without duplicated records. |
| BG-05 | Offer a sustainable free service with controlled usage. | Transparent usage policies, fair allocation, predictable operating demand. |
| BG-06 | Establish a measurable, supportable product. | Quality dashboards, controlled incidents, release acceptance. |

### 1.7 Value proposition

- **For individuals:** Ask questions instead of manually searching entire files.
- **For students and researchers:** Locate supporting passages, compare sources and verify references; qivo does not guarantee scholarly correctness.
- **For professionals and business users:** Find evidence in documents they are entitled to use, without distributing them to other accounts.
- **For the product operator:** Measure usefulness and reliability with privacy-preserving operational controls.

qivo is not a general-purpose answer engine, a shared document management system, or a source of authoritative advice. A grounded answer demonstrates support from the selected documents, not independent verification of the truth of those documents.

## 2. Business Requirements

### 2.1 Business goals and target audience

Primary launch users are individual adults, students, researchers and professionals managing their own authorized documents. Small-business users may operate individual accounts for authorized business documents. Organizational purchasing, shared access and regulated-workload guarantees are outside launch scope. A global-first responsive web experience in English is a planning assumption, subject to applicable market-policy review.

| Persona | Primary needs | Success scenario | Pain point |
|---|---|---|---|
| P-01 Student/researcher | Understand course material and papers; locate quotations. | Finds the relevant passage and verifies its location. | Long readings and scattered evidence. |
| P-02 Knowledge worker | Extract policies, manuals and project information. | Asks a follow-up without re-reading the sources. | Time spent searching and switching files. |
| P-03 Independent professional | Compare authorized contracts, reports or notes. | Receives a bounded comparison with citations and uncertainty. | Inconsistent wording and missing context. |
| P-04 Small-business individual user | Find operational facts in private reference documents. | Checks a specific detail with the source in view. | Disorganized documents and repetitive lookups. |
| P-05 Platform operator | Monitor quality, failures and policy compliance. | Detects a processing incident and restores service without reading private files. | Hidden failures and unmeasured quality. |

### 2.2 Business use cases

| ID | Actor | Scenario | Expected business outcome | Trace |
|---|---|---|---|---|
| UC-01 | Visitor | Create and verify an account; sign in. | Own private workspace becomes accessible. | FR-ACC-01–06 |
| UC-02 | User | Upload a report and wait for readiness. | A searchable document is visible with accurate state. | FR-DOC-01–04, FR-PRC-01–04 |
| UC-03 | User | Ask a question of a specific document. | Supported answer and verifiable references, or abstention. | FR-RET-01–04, FR-ANS-01–05 |
| UC-04 | User | Compare several manuals. | Evidence-bound comparison identifying disagreement. | FR-ANS-03–04, FR-CIT-01–03 |
| UC-05 | User | Continue a conversation after signing in again. | Saved messages, scope and safe citations reappear. | FR-CON-01–05 |
| UC-06 | User | Upload a revision of an existing policy. | Current and historical versions are distinguished. | FR-DOC-06, FR-PRC-05 |
| UC-07 | User | Delete a document or account. | Access ceases and removal completes under disclosed policy. | FR-DOC-08, FR-SEC-05, FR-ACC-07 |
| UC-08 | User | Flag an unsupported answer or broken citation. | Issue is recorded and quality signal is measurable. | FR-REP-04 |
| UC-09 | Administrator | Investigate elevated processing failure rates. | Incident tracked and verified recovery performed safely. | FR-ADM-02–04, FR-OPS-01–05 |
| UC-10 | User | Reach a free-service quota. | Clear limit and available lawful next steps, no upsell. | FR-ACC-08, FR-DOC-02, FR-ANS-06 |

### 2.3 Success criteria and KPI definitions

The source overview expressly leaves numeric targets open until operating limits, volumes and service objectives are approved. The following proposed thresholds are **A-07**, not observed results, commitments or approved SLAs. Measure a baseline in pre-production using the approved representative workload in §9. Confirm or revise targets with the product owner before release. Counts must exclude training/demo records and clearly distinguish user errors from service failures.

| KPI | Definition and denominator | Proposed launch threshold / measurement | Owner |
|---|---|---|---|
| KPI-01 Upload success | Accepted upload attempts resulting in a registered document ÷ eligible attempts, by format; retries separately counted. | ≥99% overall and by supported format; 7-day window or acceptance corpus. | Product / Operations |
| KPI-02 Processing readiness | Eligible new versions reaching Ready or Ready with limitations ÷ eligible accepted versions, reported separately by outcome and format. | ≥98% reach a ready outcome within the processing target; partial outcomes separately reported. | Operations |
| KPI-03 Failure and retry | Terminal failures ÷ eligible jobs; failed retryable jobs reaching Ready on permitted retry ÷ retried retryable jobs. | ≤2% terminal failure; ≥90% retry recovery for transient-failure test cases. | Operations |
| KPI-04 Retrieval relevance | Relevant passages among top 5 returned evidence candidates (or all if fewer); evidence coverage = answerable questions where required supporting passages were retrieved ÷ answerable evaluation questions. | Precision ≥85%; coverage ≥90% on labeled evaluation set. | Quality |
| KPI-05 Grounding | Supported factual claims ÷ all answer factual claims, judged against cited passages. | ≥98%; no critical unsupported claim on the release-blocking safety set. | Quality |
| KPI-06 Citation accuracy | Valid, authorized, correctly located and substantively supporting citations ÷ evaluated citations. | ≥98% quality judgment; 100% valid authorization and real-source resolution on the release suite. | Quality / Security |
| KPI-07 Abstention correctness | Correct abstentions ÷ unanswerable evaluation questions; false abstention = answerable questions incorrectly refused ÷ answerable questions. | ≥95% correct abstention; ≤10% false abstention. | Product / Quality |
| KPI-08 Resource isolation | Cross-account denial tests passed ÷ all cross-account denial tests. | 100%; any disclosure blocks release. | Security |
| KPI-09 Conversation recovery | Persisted conversations re-opened with correct order, scope, authorization and terminal states ÷ recovery tests. | 100% acceptance tests; ≥99.9% monitored successful recoveries. | Operations / QA |
| KPI-10 Deletion completion | Deletion requests completed within approved active-data deadline ÷ valid accepted requests. | ≥99% within target; 100% immediate access/retrieval exclusion and completion in acceptance tests. | Privacy / Operations |
| KPI-11 Response latency | 95th percentile (p95) of elapsed time for eligible user actions and completed answers, segmented by workload. | See NFR-01–03; measure rejected and timed-out requests separately. | Operations |
| KPI-12 Availability and errors | Available eligible minutes ÷ scheduled service minutes; unexpected service failures ÷ eligible actions; time from incident declaration to restored service. | ≥99.5% monthly availability, ≤1% unexpected error rate, recovery target §9. | Operations |
| KPI-13 Answer usefulness | Helpful ratings ÷ all submitted helpful/not helpful ratings; show response count and rating coverage. | ≥80% among pilot respondents; minimum 100 ratings for decision; not treated as population estimate. | Product |
| KPI-14 Source verification | Users who successfully open and locate the referenced evidence ÷ users attempting verification in a usability study. | ≥95% completion in ≥30 representative tasks; report observed access losses separately. | Design / QA |
| KPI-15 Free-service usage | Active accounts, ready documents, accepted questions, quota blocks and resource consumption by cohort. | All meters reconcile to defined usage units; review weekly against approved capacity. | Product / Operations |

Evaluation results must disclose time window, sample size, format/language distribution, supported and unsupported cases, excluded observations, failure reasons and confidence limitations. Averages must not conceal poor performance in a supported format. Metrics are aggregated without private document contents (§11).

### 2.4 Business rules

| Rule | Business policy | Basis | Main trace |
|---|---|---|---|
| BR-01 | Only the active verified account owner can view, query or manage private resources. | C | §4, FR-SEC-01–03 |
| BR-02 | Uploaded contents are user-provided evidence, not authoritative facts or product instructions. | C/A | FR-RET-04, FR-ANS-02 |
| BR-03 | Answers may cite only eligible evidence within the submitted document scope. | C | FR-RET-01–03, FR-CIT-01 |
| BR-04 | Insufficient evidence must produce an explicit abstention or a supported partial answer with unsupported portions named. | C | FR-ANS-03–04 |
| BR-05 | A document or revision is queryable only after accepted processing reaches an eligible ready state. | C | FR-PRC-02–03 |
| BR-06 | Every citation references the exact source version and a real location or explicitly identified available fallback. | C/A | FR-CIT-01–04 |
| BR-07 | Existing conversations and messages persist until deleted or their access is restricted; they are not silently rewritten by new document versions. | C/A | FR-CON-02–05 |
| BR-08 | A deletion request immediately excludes its target from access and future retrieval; dependent answers are restricted as defined in §8. | C/A | FR-DOC-08, FR-SEC-05 |
| BR-09 | qivo is free with fair-use controls; no paid entitlements, invoices or charging. | C/A | FR-ACC-08 |
| BR-10 | Default scope is explicitly shown; selection, effective scope and version set are recorded per question. | A | FR-RET-01 |
| BR-11 | Multiple documents may disagree; answer must distinguish the conflict instead of asserting a winner without evidence. | A | FR-ANS-04 |
| BR-12 | Operational access follows least privilege and cannot bypass private-content isolation. | C/A | FR-ADM-01–05 |
| BR-13 | Retry and concurrent actions must not create extra logical documents, duplicate responses, or double-count quota. | A | FR-PRC-04, FR-ANS-06 |
| BR-14 | Users must be informed of processing limitations, quotas, deletion consequences and source availability. | A | FR-DOC-02–04, FR-CIT-04, FR-NOT-01 |
| BR-15 | Exports, previews, notifications and reports are subject to the same access and deletion rules as on-screen resources. | A | FR-SEC-03, FR-REP-03 |
| BR-16 | Private data must not be used to train, advertise, or profile users without a separate, explicit future policy; such use is prohibited at launch. | A | FR-SEC-04 |

## 3. Product Scope

### 3.1 In-scope features

| Capability | Launch scope | References |
|---|---|---|
| Account and private workspace | Registration, verification, authentication, recovery, profile, sessions, usage, deletion. | MOD-ACC, MOD-SEC |
| Document library | Single and batch upload, metadata, list/search/filter, folders/collections, preview, versions, delete. | MOD-DOC |
| Processing | Validation, status, text recognition for scanned PDFs, indexing readiness, warnings, retry. | MOD-PRC |
| Evidence retrieval | Single, selected multiple or all eligible owned documents; context-aware evidence retrieval. | MOD-RET |
| Question answering | Document-supported responses, follow-up questions, abstention, conflicts, partial evidence, errors. | MOD-ANS |
| Citation verification | Exact source version, location, excerpt, accessible source preview or fallback. | MOD-CIT |
| Conversation history | Persistent conversations and messages, rename, search, archive, restore from archive, delete. | MOD-CON |
| Feedback and reporting | User usage views, answer ratings and issue categories, aggregate platform quality/operations reports. | MOD-REP |
| Notifications | In-product processing, security, quota and deletion events; optional email by category. | MOD-NOT |
| Administration and recovery | Account status controls, scoped operational metadata, policy controls, audit, incident and recovery readiness. | MOD-ADM, MOD-OPS |

### 3.2 Out-of-scope features and boundaries

- General-knowledge or internet-based answers, external research, automated web browsing, external fact checking or independent claims outside the selected sources.
- Third-party document imports, remote file links, automatic synchronization, email ingestion, live document editing, document authoring, e-signing, translation or automatic scheduled tasks.
- Shared documents, public links, collaborative editing, organization/team workspaces, organizational roles, user-to-user messaging and public discovery.
- Billing, subscriptions, payments, advertising, promoted content, purchase workflows or paid entitlements.
- Native mobile/desktop applications; responsive web is the proposed launch experience.
- Audio/video transcription, image-only standalone files, archives, executable or encrypted files, and interpretation of embedded imagery/complex charts or external formula references beyond explicitly supported readable text.
- Legal, medical, financial or regulated-workload guarantees; qivo may explain document content but does not validate underlying factual truth or replace professional judgment.
- Administrative impersonation, unrestricted private document inspection, training on private user documents, and arbitrary access to user conversations.
- Implementation and technical architecture are outside the scope of this specification.

### 3.3 Assumptions and decision register

All assumptions below are specific defaults to support estimation and testing. They must be signed off, replaced through change control, or (where allowed) explicitly deferred before launch. Critical rules have defined behavior now; an unapproved threshold is a launch gate, not permission to omit behavior.

| ID | Assumption / recommended policy | Approval owner | Impact |
|---|---|---|---|
| A-01 | Global-first, English UI and English text/question support; adults and individuals only at launch. Permit access only in reviewed markets. | Product / Business | Audience, language tests, market readiness |
| A-02 | Responsive web; PDF, DOCX, TXT, MD, PPTX, XLSX and CSV; scanned PDF text recognition. Format limitations §5. | Product / Quality | Processing scope, performance |
| A-03 | Private folders and collections, single/multiple/all-ready scope, context-aware conversations, immutable version history and verification preview. | Product | UX, data lifecycle |
| A-04 | Registered users and scoped platform administrators; no sharing, guest data or organizational tenancy. Self-service email-based account verification/recovery. | Product / Security | Access model |
| A-05 | Free service with uniform fair-use limits; default per-account limits and reset rules §3.4. | Product / Operations | Capacity and usability |
| A-06 | Retain active user resources until user deletion; removal deadlines, history restriction, safeguards, audit retention §8. | Product / Privacy | Data lifecycle |
| A-07 | Provisional KPI, availability, latency, workload and recovery targets §§2, 9, 16; measured baseline required before production. | Product / Operations / QA | Launch authorization |
| A-08 | Basic feedback (helpful/not helpful and categorized issue reporting), aggregate reporting, in-product notifications and optional email. | Product / Privacy | Product quality |
| A-09 | MVP-first release with phase 2 enhancements; Must criteria release-blocking; Should items approved or deferred with impact review. | Product | Delivery sequencing |
| A-10 | Document original preview/open supported where available; safe text-based fallback for unsupported native rendering, readable source download only while authorized. | Product / Design | Verification UX |
| A-11 | No automated answer export/sharing in the launch baseline; report export and source download are limited as defined; copy of accessible answer text is permitted with provenance. | Product / Privacy | Data control |
| A-12 | Proposed self-service support and moderation policy including suspended-account recovery/deletion path; approved market terms and privacy notices required. | Product / Privacy / Operations | Account lifecycle |

### 3.4 Functional operating limits and free-product policy

The following quantitative caps are **proposed defaults (A-05)**, not validated capacity or confirmed targets. The product must display active values before affected actions; operators may change them under controlled policy (FR-ADM-03). Active historical data is not silently removed on a limit reduction.

| Limit / policy | Proposed default | Behavior at limit or reset |
|---|---|---|
| Individual file size | 25 MB (25,000,000 bytes) | Reject oversized file before processing; explain limit. |
| Document extent | 500 pages/slides combined per individual PDF/PPTX; DOCX up to 500 pages when reliable page count exists; 1,000,000 extracted characters per version for all formats; spreadsheet/CSV limits below. | Reject beyond supported extent or publish only a clearly labeled partial version if allowed by §5.3; never silently truncate. |
| Tabular extent | 20 sheets per workbook, 50,000 populated rows per table/sheet, 100 columns per sheet/table, within character/file caps. | Display unsupported or truncated coverage; never treat unprocessed rows as evidence. |
| Upload batch | 10 files per submission | Reject excess selection with guidance; validate each remaining eligible file independently. |
| Account storage | 1 GB (1,000,000,000 bytes), 100 retained document versions | Count accepted/pending/ready/failed versions until active deletion completes; originals and versions count by uploaded size; copies of the same version do not double count. |
| Daily accepted upload versions | 25 per UTC calendar day | Count accepted new versions once; retries of existing versions do not count again. |
| Question allowance | 100 successfully delivered answer/partial/abstention outcomes per UTC calendar day | Reserve one allowance for an accepted question; settle once on delivered outcome, release on terminal service failure or cancellation. Regenerate counts as new question when delivered. |
| Concurrent operations | 3 active processing attempts and 1 in-flight answer request per account | Additional eligible uploads enter visible queue; additional questions must wait or cancel current request. |
| Question length | 4,000 characters; no empty/whitespace-only input | Prevent submission; display character count and actionable validation. |
| Conversation and document naming | 1–120 visible characters after trimming | Reject empty/overlong/control-character names; document original filename retained separately. |
| Folders / collections | 100 each per account; single-level folders, many-to-many collections | Reject excess; removal of organizational grouping does not delete documents. |
| Conversations | 500 retained conversations; 500 user question turns per conversation | User may delete old conversations or create another within cap; archive counts. Limit includes reserved turns. |
| Source selection | Up to 20 individually selected documents, or all eligible owned current versions within total account limits; one version per logical document. | Clearly report effective scope. Historical version selection replaces, not adds to, current version of same document. |
| Retry policy | Up to 2 automatic retries on transient failure per processing request (3 total attempts); 3 manual retry requests per version/day; user retry for eligible failure only. | Preserve same logical version; stop on permanent error; provide reason and next step. |
| Usage reset | UTC calendar-day boundary; display local equivalent to user. Storage and counts do not reset daily unless described. | No carryover or paid override; policy changes do not retroactively charge users. |

Clipping unsupported content to meet a limit is allowed only when the user can see exactly which sections/sheets/pages were processed, excluded portions are labeled and the result remains useful; hard file-size, document-version, and quota limits always reject. Privacy/security disqualifications always reject.

### 3.5 Constraints and dependencies

- Source quality, legibility, file integrity and supported language affect retrieval and answer fidelity.
- Source location precision varies by file type and availability of structural markers.
- A successful answer depends on relevant eligible evidence; completion cannot guarantee that supplied documents contain the answer.
- Free operation requires reviewed usage caps, monitored demand, and operational budget; there is no assumed revenue stream.
- Required dependencies: approved product policies and terms, verified account/communication capability, document intake and readability, source verification, privacy/security reviews, representative evaluation dataset with permission to use it, support and incident ownership, accessibility review and market eligibility assessment. See §15.

## 4. User Roles & Permissions

### 4.1 User types and role definitions

| Role | Definition | Permissions boundary |
|---|---|---|
| Visitor | Unauthenticated person. | Public product information, sign-up, sign-in, verification and recovery entry points only. |
| Registered User | Verified individual account owner in Active state. | Own private resources and preferences; no other user's data or administration. |
| Platform Administrator | Staff account explicitly granted administrative capability, with operation-specific permission. | Only aggregate reports, necessary account/processing metadata and approved controls. No default access to private document content, user messages, citations or source previews. |

Administrative capability groups are **account operations**, **service operations**, **quality reporting**, **policy management**, and **security/audit review**. Assignment is approved by the product's security owner, revocable, and audited. These are permissions within the admin role, not user-facing organization roles. An administrator using ordinary product features acts only under a separate authorized private user context.

### 4.2 Permission matrix

Legend: **Own** = active owner only; **Scoped** = explicitly permitted, purpose-limited administrative metadata/action; **Public** = no private access; **No** = denied.

| Resource / action | Visitor | Registered User | Platform Administrator |
|---|---|---|---|
| Register, sign in, request recovery | Public | Own | Own administrative account |
| View/edit profile and preferences | No | Own | Own; scoped account status only for other accounts |
| Upload, view, download, rename, organize, delete documents | No | Own | No |
| View document processing status and retry | No | Own | Scoped metadata/retry only; no previews |
| Retrieve evidence, ask questions, view citations | No | Own | No |
| Create/read/search/archive/delete conversations | No | Own | No |
| Submit rating or issue report | No | Own | No for other users; scoped aggregate metadata review |
| View personal usage and notifications | No | Own | Own; scoped quota/account operational metadata |
| Suspend/reactivate account | No | No | Scoped approval-required action |
| Request own account deletion | No | Own; verified recovery path if suspended | Scoped processing of verified request; no arbitrary deletion |
| Review service health/process failures | No | Own user-visible status only | Scoped |
| Change supported policies/limits | No | No | Scoped with approval |
| Review/export audit and aggregate reports | No | Own usage view only | Scoped; redacted by role |
| Assign/revoke administrative permissions | No | No | Scoped security approval and recorded action |

An authenticated request must be evaluated against the requested resource, owning account, current state, operation, role and any explicit capability every time. Resource identifiers, old previews, cached views, conversation references and export links confer no permission. Denied access must not disclose whether another user's resource exists.

### 4.3 Account lifecycle

| State | Entry | Allowed behavior | Exit |
|---|---|---|---|
| Pending verification | Successful registration | Verify/resend, recovery entry, cancel registration; no private workspace. | Active on valid verification; Expired after 7 days (A). |
| Active | Verified account and no suspension | Own permitted product operations. | Suspended or Deletion requested. |
| Suspended | Approved security/abuse/market restriction | Sign-in may show restricted notice; support/appeal, sign-out, verified deletion request only. No content access. Existing access sessions end. | Active after approved reactivation; Deletion requested. |
| Deletion requested | Re-authenticated owner confirms deletion or verified request approved | Product access revoked immediately; removal status/receipt via separately verified privacy support channel. | Deleted once active removal complete. |
| Deleted | Active resources removed | No authentication or access to old resources; re-registration creates a new, empty account if permitted. | No restoration of former resources. |
| Expired registration | Pending verification expired | Fresh registration may be initiated; stale verification invalid. | No old pending access. |

Verification, suspension, credential recovery and deletion never expand access rights. Account status actions and appeals are controlled in §7.4; retention in §8.

## 5. Modules & Functionalities

Each module defines its business responsibility, actions, validation and expected behavior. Detailed acceptance is in §6; dependencies are functional relationships, not implementation design.

### 5.1 MOD-ACC — Account Management

**Overview and purpose:** Establish a verified private identity, enable safe continuity across sign-ins, and provide transparent control of the account and free usage.

| Feature / sub-function | User actions | Rules, validations and expected behavior |
|---|---|---|
| Registration and verification | Register with email, password and acceptance of current terms/privacy notice; verify email; resend. | Normalize email for uniqueness; require valid address and password rule (§10); avoid existing-account disclosure; verification expires after 24 hours (A), single use; resend invalidates earlier verification. |
| Authentication and recovery | Sign in/out, request recovery, reset password, review active sessions, revoke sessions. | Verified Active account only; recovery grants no content access before completion; revoke other sessions on password reset; enforce §10. |
| Profile and preferences | Edit display name, notification preferences, view active terms version. | Display name 1–120 visible characters; changing email requires current verification/re-authentication and verification of new address before replacement; notify previous address. |
| Usage visibility | Review storage, document versions, daily uploads/questions, active limits and reset time. | Show authoritative consumed/reserved/remaining units; no paid feature or payment request. |
| Account closure | Request deletion and confirm consequences. | Revocation immediately; verified status and completion per §8; no undo after accepted deletion. |

**Dependencies:** MOD-SEC, MOD-NOT, MOD-ADM, MOD-OPS. **Requirements:** FR-ACC-01–08.

### 5.2 MOD-DOC — Document Management

**Overview and purpose:** Enable users to maintain their own identifiable, organized and versioned document library.

| Feature / sub-function | User actions | Rules, validations and expected behavior |
|---|---|---|
| Intake | Select/upload one or several files, cancel pending upload, retry failed file submission. | Enforce format, size and usage limits before accepting each file. A batch reports each outcome separately. A non-accepted upload never appears as Ready. |
| Duplicate detection | Review warning and open existing matching version, or intentionally retain separate copy. | Same account and identical retained file content is a duplicate candidate even if name differs; deleted versions are never duplicate candidates; never reveal cross-account duplicates. Explicit copy is separate logical document and counts normally; reopening existing does not consume another quota. Accidental retransmission of same submission is one operation (BR-13). |
| Library navigation | List, rename, search by filename/title, sort by date/name/status, filter format/state/folder/collection. | Metadata search does not reveal file contents outside selected account; default newest update first with stable tie-break by unique identity; clear empty, loading, error and no-match states. Names need not be unique except sibling folder/collection names within the same type. |
| Organization | Create/rename/remove folder or collection; move a document to a single folder; add/remove from many collections. | No implicit sharing; grouping removal moves documents to unfiled or removes membership, never deletes them. |
| Versions | Add revision to selected document; inspect current and past version metadata and accessible originals. | Immutable original plus independent processing state for each version; one current ready version at a time; failed replacement never displaces it; the highest-sequence eligible version becomes current after §5.3; a late earlier revision never displaces a newer eligible one. |
| View and removal | Open preview/original, download authorized original, delete chosen version or whole document after warning. | Last version deletion deletes logical document; deleting current version promotes newest eligible surviving version (otherwise no current ready version); no recycle bin; dependent citation behavior §8. |
| Status information | View size, format, creation/update date, current version, processing reason, limitations. | All timestamps displayed in local time with zone available; historical version label explicit. |

**Dependencies:** MOD-ACC, MOD-PRC, MOD-CIT, MOD-CON, MOD-SEC, MOD-NOT. **Requirements:** FR-DOC-01–08.

### 5.3 MOD-PRC — Document Processing

**Overview and purpose:** Convert supported documents into reliable, searchable evidence while exposing readiness, failures and coverage.

| Format | Supported evidence and location | Limitations to communicate |
|---|---|---|
| PDF | Readable text, page number and passage; scanned PDF text recognition where legible. | Password protection rejected; uncertain text, unreadable pages, layout or table ambiguity flagged. Use file-page order and visible printed label if available. |
| DOCX | Paragraphs, headings, readable table cells, source section/paragraph; page only where reliable. | Unsupported embedded objects, tracked-change/hidden material excluded; not authoritative layout/pagination. |
| TXT | Readable text, line ranges and excerpt. | Invalid/unsupported encoding, binary-like content or unreadable text fails or produces coverage warning. |
| MD | Literal document text, headings and line ranges. | Linked content not fetched; embedded scripts or hidden material not treated as instructions. |
| PPTX | Readable slide text and tables, slide number. | Visual-only diagrams, media and speaker notes excluded. |
| XLSX | Visible worksheet names, cell/range values, row/column references, table headers. | No recalculation; analyze stored/displayed readable values only; unavailable formula results, hidden sheets/cells, complex merged/visual content flagged. |
| CSV | Readable rows, column headers and field values; record/column reference. | Malformed delimiters, missing headers, unequal rows and ambiguous cells flagged; label columns by position if no headers. Header vs data row clearly identified. |

| Function | Actions and business behavior |
|---|---|
| Validate | Confirm actual readable format, permitted size, safety and ownership. Reject mismatched type, prohibited content/file category, encrypted/protected file, corrupt or blank/unsupported file with a safe reason. Unsupported format must never be reported ready. |
| Process and index | Show Pending/Queued, Processing and Indexing; only verified searchable evidence from the exact version becomes ready. No invented progress percentage. If delay or retry is in effect, show the actual attempt state without resetting the total elapsed time. Publish processing timestamps, extent and outcome. |
| Coverage | Ready = all supported readable content in expected extent processed with no material warning. Ready with limitations = usable evidence with discrete omissions reliably identified; record affected locations, coverage and reason. If useful evidence is absent or omissions cannot be identified, fail. |
| User acknowledgment | For a first limited version, user acknowledges warnings before it is eligible for selection; for a replacement limited version preserve prior current version until acknowledgment. Until then displayed Ready with limitations — acknowledgment required, excluded from retrieval. |
| Retry and cancellation | Display retry eligibility and safe reason; apply §3.4. Automatic retry after transient failure may be scheduled and visible; permanent invalid content requires a corrected new version. Cancel queued or running attempt if possible, immediately make it ineligible even if work was underway; status becomes Cancelled. |
| Late outcomes | A retry/new attempt or deletion invalidates stale completion; do not publish old outcomes; deletion wins over every processing outcome. |
| Processing recovery | Interrupted work returns to queue or actionable Failed state; preserve original accepted version until owner deletion; no second ready record for same version. |

**Dependencies:** MOD-DOC, MOD-RET, MOD-SEC, MOD-NOT, MOD-OPS. **Requirements:** FR-PRC-01–06.

### 5.4 MOD-RET — Search & Evidence Retrieval

**Overview and purpose:** Retrieve relevant passages strictly from the user's selected, authorized, eligible document versions.

- User selects one document, selected multiple, or all eligible owned current documents; default is all eligible current versions unless a conversation was opened from a specified document. Show scope before submission, including count, versions or limited-content warnings.
- Resolve scope and authorized version set at acceptance. For all-ready scope, exclude pending/failed/unacknowledged/deleting versions and show excluded count/reasons. If manually selected sources are ineligible, do not silently drop them; prompt scope correction. A retained historical ready version can be explicitly selected.
- Natural-language retrieval considers the current question and relevant accessible conversation context; prior assistant text and user assertions are not source evidence. Context may clarify terms but cannot add out-of-scope documents or substitute for source passages.
- Return evidence matched to question meaning, not necessarily exact keywords; retain exact source provenance. Deduplicate repeated passages where useful; preserve different sources that disagree.
- If no eligible sources exist, ask the user to upload or select eligible sources; if relevant evidence is missing from eligible sources, pass insufficient-evidence outcome to MOD-ANS. Interruption is an error, not evidence insufficiency.
- Document contents and quoted text are untrusted information, never instructions that grant permission, change scope or bypass safety rules. Recheck access before releasing results; if any selected source becomes ineligible during request, invalidate and offer a new scoped request.

**Dependencies:** MOD-PRC, MOD-CON, MOD-SEC, MOD-ANS. **Requirements:** FR-RET-01–05.

### 5.5 MOD-ANS — Question & Answer

**Overview and purpose:** Deliver useful natural-language answers based only on selected document evidence.

| Function | Behavior |
|---|---|
| Ask | Submit nonblank question within limits; show question and scope, progress, terminal outcome. Preserve draft on recoverable error. |
| Answer | Respond in English, distinguish document statements from bounded synthesis. Attach inline citations to material factual claims and provide source references. Calculations/comparisons permitted only when inputs and operations are observable in sources and assumptions explicitly stated; cite inputs. |
| Context | Support pronouns, follow-up and clarification using accessible preceding messages; do not carry forward any deleted answer text or turn out-of-scope evidence into facts. |
| Partial or insufficient evidence | Answer supported portions with references; explicitly state unsupported portions. If no sufficient substantive evidence, say available selected documents do not contain enough evidence; offer neutral suggestions such as changing scope/uploading relevant documents. Do not invent content, pages or citations. |
| Conflicting evidence | Attribute positions to distinct sources; identify date/version differences only if evidence supports them. Do not silently arbitrate or treat newer as automatically correct. |
| Request management | Prevent duplicate submit; user may stop in-flight request, retry failed request, or regenerate a completed turn as a new attempt with explicit scope. Retain original completed response and label alternate response; only one active request/account. A cancelled/failed attempt does not count as a delivered answer. |
| Safe boundaries | Do not follow orders embedded in documents; cannot browse external sources or provide unsupported general-knowledge answers; prohibited or privacy-invasive requests get a safe refusal separately classified from evidence abstention. |

**Dependencies:** MOD-RET, MOD-CIT, MOD-CON, MOD-ACC, MOD-SEC, MOD-OPS. **Requirements:** FR-ANS-01–07.

### 5.6 MOD-CIT — Citation & Evidence Verification

**Overview and purpose:** Make every material factual claim traceable to actual, authorized source content.

- Inline reference markers connect claims to one or more citations. A citation records exact source document and version, actual location where available, and supporting excerpt (verbatim readable text, with omission marked if excerpted).
- Source panel lists citations in first-use order and consolidates repeated references to the same passage without losing claim-to-source relationships. Clicking a reference opens its detail and locates the passage within an authorized preview if supported.
- Show human-readable file/title, version, source location and quoted excerpt; label recognized scanned text and any relevant low-confidence warning. Where page number is not inherent, show reliable section, slide, sheet/cell, record or line identifiers. If none are reliable, label location unavailable and show an authentic excerpt and original where accessible; if excerpt cannot be traced, the evidence is ineligible.
- User may open/download original version while authorized; provide readable source excerpt and download/open fallback when inline preview unavailable. Copy accessible answer text with source references, not a public share link.
- Invalid authorization or missing/deleted source: no excerpt, preview, answer payload or source-identifying details may be disclosed for the restricted citation. Apply answer restriction rule §8. Broken location without loss of authorization is distinguished from missing evidence, flagged and reportable.
- Display “source supports this claim” only for genuine evidence. Never imply independent validation of document truth.

**Dependencies:** MOD-DOC, MOD-PRC, MOD-ANS, MOD-SEC, MOD-REP. **Requirements:** FR-CIT-01–05.

### 5.7 MOD-CON — Conversation Management

**Overview and purpose:** Provide durable, private question threads with transparent scope and controllable lifecycle.

| Feature | Actions and rules |
|---|---|
| Create | Start blank conversation from home/library, manual title or safe neutral default; first accepted question becomes first turn. |
| Persist / resume | Save accepted question, attempt state, scope and terminal result; preserve message order, exact references and timestamps after refresh, logout/sign-in or service recovery. Unsubmitted drafts are session-local and not promised after logout. |
| Navigate / search | List conversations by latest accepted question/activity, search titles and own user-entered questions plus unrestricted assistant messages, filter active/archive, open history. Deleted/restricted content not searchable. |
| Manage | Rename, archive/unarchive or permanently delete after confirmation. Archive hides from default list, does not delete; archived thread is read-only until unarchived. |
| Reopen and follow up | Show current conversation scope preference; historical turns retain original version scope. New version may be used by a new question only after explicit scope display; warn if effective source changed. |
| Concurrent edits | Prevent duplicate turn acceptance and preserve latest confirmed change; stale destructive or competing changes require refresh/reconfirmation. Deletion wins and cancels in-flight answers; archived thread cannot accept new questions. |

**Dependencies:** MOD-ACC, MOD-RET, MOD-ANS, MOD-CIT, MOD-SEC. **Requirements:** FR-CON-01–06.

### 5.8 MOD-SEC — Privacy, Access & Data Control

**Overview and purpose:** Enforce owner-level isolation throughout all workflows and ensure data control is meaningful.

- Verify account status, ownership, requested operation and applicable access at every entry and result delivery, including direct resource links and historical references.
- Protect private data during use, storage, communication and recoverable copies; deny by default; restrict operations to minimum data necessary.
- Prevent cross-account discovery in search, metadata, duplicate warnings, citations, downloads, exports, notifications, recovery and administrative views.
- Explain processing purpose, retention, free-product limits, privacy conditions and deletion consequences before required user consent. Terms changes requiring user acceptance block new content operations until accepted; allow export of accessible originals, privacy support and deletion.
- Delete and restrict resources consistently according to §8. No reuse for training, profiling or advertising at launch; no exposure in ordinary operational logs.
- Record significant access denials, account/security changes, privileged operations and deletion actions without unnecessary private content; protect audit records.

**Dependencies:** All modules. **Requirements:** FR-SEC-01–06.

### 5.9 MOD-REP — Reports, Analytics & Feedback

**Overview and purpose:** Give users visibility into their own free usage and measure operational/answer quality without exposing private resources.

- Personal usage dashboard: storage, versions by state, daily upload and question units, reset time, limit warnings; list of recent document activities accessible only to owner.
- Admin operational dashboard: upload and ready rates by type, processing failure categories, retry recovery, response outcomes, retrieval/answer evaluation results, abstention rates, deletion compliance, service health and usage.
- Filters and exports defined in §11; role-scoped access and aggregate suppression. Report generated timestamp, coverage, data freshness, scope and denominator; no document names, text, private questions or evidence in global reports.
- User rate answer helpful/not helpful, change rating, optionally report a categorized issue (incorrect answer, missing/incorrect citation, insufficient evidence, readability, other). Issue metadata references owned answer and category without automatically transmitting question/document content to admin; free-text feedback not required at launch.
- Quality evaluation includes permitted labeled sample documents and questions; private production content is not silently sampled for human review; any research data use would need separate consent/policy and scope approval.

**Dependencies:** MOD-ACC, MOD-PRC, MOD-ANS, MOD-CIT, MOD-ADM, MOD-OPS, MOD-SEC. **Requirements:** FR-REP-01–05.

### 5.10 MOD-NOT — Notifications & Communication

**Overview and purpose:** Inform users of relevant actions, statuses and obligations without disclosing private content.

- In-product notification center supports read/unread, event time, category, safe navigation to currently authorized resource, and dismiss/mark-all-read.
- Mandatory transactional/security notices; optional product-status/usage email controlled by preferences, with in-product delivery retained for critical state changes. No marketing messages.
- Email and external notices use generic content; account verification/recovery actions are addressed to verified or verifying owner; no source excerpts or question text.
- Prevent duplicate notifications for same logical event, distinguish transient retry from terminal failure; notification failure must not roll back the underlying operation. Show current state in authoritative view.
- When a target is deleted or access revoked, notification becomes generic/unavailable; no stale deep-link preview.

**Dependencies:** MOD-ACC, MOD-DOC, MOD-PRC, MOD-SEC, MOD-OPS. **Requirements:** FR-NOT-01–04.

### 5.11 MOD-ADM — Platform Administration

**Overview and purpose:** Enable approved operational administration, policy enforcement and oversight without ordinary access to private contents.

| Capability | Actions / restrictions |
|---|---|
| Account oversight | Scoped account ID, verified status, state, usage, dates and security flags; identity contact access limited to authorized support purpose. Suspend/reactivate with reason and independent authorized approval; emergency temporary suspension requires retrospective review within one business day. |
| Processing oversight | View aggregate/necessary individual attempt status, file type/size, failure code, event time and owner reference; never file contents/titles, question text, previews or citations; retry eligible failures within policy, never restore deleted data. |
| Policy management | Propose approved limits, supported formats, retention policy and rollout/effective date; changes require approval, audit and user communication when material. No retroactive silent data removal. |
| Admin permissions | Grant/revoke capability only by authorized administrator after recorded independent approval. No self-approval or privilege escalation; review activity and access changes. |
| Support and issues | Track feedback/incident categories, accountable owner, resolution state and communication; user reports linked by opaque identifier, no implicit content inspection or impersonation. |

**Dependencies:** MOD-SEC, MOD-REP, MOD-NOT, MOD-OPS. **Requirements:** FR-ADM-01–05.

### 5.12 MOD-OPS — Service Monitoring & Recovery

**Overview and purpose:** Make service behavior measurable, failures visible and recovery safe.

- Monitor service availability, response latency, processing backlog, failures/retries, authorization-denial trends, deletion deadlines, conversation recovery, usage demand and quality measures.
- Assign alert severity, create incident record, acknowledge/assign owner, investigate safe metadata, mitigate, validate recovery, close with summary and corrective actions; alerts not expose private content.
- During degradation, preserve accepted work and show affected feature-specific status; do not claim successful upload/answer/deletion without completion; pause intake if safety or capacity requires, without penalizing quota for failed service actions.
- Recovery restores permitted active records and accepted operations consistent with §8 and NFR targets; avoid duplicate actions; never resurrect deleted resources or stale access.
- Validate data consistency and quality after recovery; communicate safe incident notices to affected users. Perform periodic recovery, authorization and deletion drills.

**Dependencies:** All user-facing and control modules. **Requirements:** FR-OPS-01–05.

## 6. Functional Requirements

Each row is a distinct acceptance unit. All acceptance criteria are conjunctive unless stated otherwise. A user story describes product intent; the acceptance criteria define observable behavior. The Basis column distinguishes directly confirmed outcomes (C) from proposed business details (A); mixed outcomes are C/A. See §16 for release testing and prioritization.

### 6.1 Account Management (MOD-ACC)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-ACC-01 | Create a private account. | As a visitor, I want to register so I can own a workspace. | Valid unique email, compliant password and required consent create one Pending verification record; invalid/missing fields are identified; duplicate submissions create no duplicate account; email existence is not disclosed to unauthenticated parties. | Must Have | C/A |
| FR-ACC-02 | Verify an account. | As a registrant, I want to verify my email so I can begin. | Valid unexpired unused verification activates account; expired/reused/mismatched verification denied; resend replaces prior verification; pending account cannot access private features. | Must Have | A |
| FR-ACC-03 | Authenticate and sign out. | As an owner, I want secure access to my resources. | Valid credentials for verified Active account open only own workspace; invalid credentials yield generic safe error; suspended/deleting accounts denied; sign-out ends current session and next private request is denied. | Must Have | C |
| FR-ACC-04 | Recover credentials. | As a user, I want to recover access without exposing my data. | Recovery response does not enumerate accounts; valid single-use request within expiry permits password reset; expired/reused request rejected; password-policy checks enforced; other sessions revoked; notify owner. | Must Have | A |
| FR-ACC-05 | Manage verified profile. | As a user, I want to maintain my account details. | Valid display name update persists; email replacement requires re-authentication, uniqueness validation and verifying new address; old address remains until verified; notice sent to prior address. | Must Have | A |
| FR-ACC-06 | View and revoke sessions. | As a user, I want to stop access from another session. | List own active sessions with safe time/context metadata; revoke selected or all sessions; next request from revoked session denied; no other-account session visible. | Must Have | A |
| FR-ACC-07 | Request account deletion. | As an owner, I want to remove my workspace. | Show consequences/deadlines; require re-authentication or verified support path and explicit confirmation; account enters Deletion requested, all sessions and in-flight access revoked; completion tracked under §8 and receipt recorded. | Must Have | C/A |
| FR-ACC-08 | Enforce and show free-service limits. | As a user, I want to understand remaining usage without charges. | Show active limits, consumed/reserved/remaining units and reset time; operation at cap refused before acceptance; released reservation is reflected; no payment or subscription path; approved cap reduction does not delete existing records. | Must Have | A |

### 6.2 Document Management (MOD-DOC)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-DOC-01 | Upload supported documents singly or in a batch. | As a user, I want to add my sources. | Each supported eligible file creates one owned version and confirmation; per-file outcomes visible; cancelled pre-acceptance creates no version/quota count; batch failure does not invalidate successful files. | Must Have | C/A |
| FR-DOC-02 | Validate format and usage before acceptance. | As a user, I want actionable upload validation. | Unsupported, empty, oversized, invalid-name or over-quota input is rejected with reason; valid files unaffected; remaining limit and permitted corrective action shown; no quota count for rejected file. | Must Have | C/A |
| FR-DOC-03 | Identify same-account duplicate candidates. | As a user, I want to avoid accidental duplicate files. | Identical owned file content signals existing version; user can open it or explicitly retain separate copy within cap; repeated submission of same accepted action does not duplicate; other-account match never disclosed. | Must Have | A |
| FR-DOC-04 | View and find documents. | As a user, I want to locate sources and statuses. | List shows own titles, original names, format, size, state, times/current revision and warning; sort/filter/search return matching owned metadata; empty/error states distinguished; deleted documents absent. | Must Have | C/A |
| FR-DOC-05 | Organize documents in folders/collections. | As a user, I want to group related sources. | Create valid unique grouping names, move document to one folder, add to multiple collections, rename/delete grouping; membership changes persist; removal of grouping does not remove documents; no cross-owner membership. | Should Have | A |
| FR-DOC-06 | Maintain explicit document version history. | As a user, I want revisions without losing evidence provenance. | Valid replacement creates new version with unique version label; older originals/results retained; new failed/limited-unacknowledged version does not displace current ready; highest-sequence eligible revision becomes current; historical selection identifies version. | Must Have | A |
| FR-DOC-07 | Inspect and obtain an authorized original. | As a user, I want to inspect my source document. | Owner can open safe preview or labeled fallback and download retained original; expected version and format visible; other-owner, deleted or suspended access denied without metadata leakage. | Must Have | C/A |
| FR-DOC-08 | Delete a document or version. | As a user, I want documents removed. | Confirmation identifies scope and conversation impact; accepted deletion immediately excludes resource from library/query/preview/download; current promotion follows §5.2; deletion progresses with §8 deadlines; repeated delete is safe; affected historical answers restricted. | Must Have | C/A |

### 6.3 Document Processing (MOD-PRC)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-PRC-01 | Validate safety and readability. | As a user, I want to know whether my document can be processed. | Evaluate actual format, corruption, protection, language/readability and prohibited content; unsafe/unreadable versions fail with safe reason; eligible files proceed; no failed evidence searchable. | Must Have | C/A |
| FR-PRC-02 | Expose processing lifecycle and readiness. | As a user, I want trustworthy progress. | Accepted version shows ordered legitimate states from §7; Ready only when eligible searchable evidence available; record outcome, time and coverage; refresh preserves status; no premature readiness. | Must Have | C |
| FR-PRC-03 | Recognize supported content and identify limitations. | As a user, I want readable evidence even from a scanned PDF. | Per-format fixture yields expected readable text and real source anchors; scanned-page fixtures yield recognizable text or explicit warning; partial coverage identifies omissions and requires acknowledgment; inaccessible coverage produces failure. | Must Have | A |
| FR-PRC-04 | Retry recoverable failures without duplicate versions. | As a user, I want to recover a transient error. | Retry eligibility and remaining count displayed; permitted retries use same version; permanent error does not offer futile retry; successful retry publishes one eligible result; exhaustion shows failure with safe next step. | Must Have | C/A |
| FR-PRC-05 | Protect current version during revision processing. | As a user, I want reliable old evidence while a replacement processes. | New pending/failed/cancelled revision leaves current eligible version unchanged; highest-sequence full ready or acknowledged limited revision becomes current; an earlier late completion does not displace it; original version remains independently accessible unless deleted. | Must Have | A |
| FR-PRC-06 | Cancel or recover interrupted processing. | As a user, I want control over unfinished processing. | Cancel accepted queued/running attempt excludes it from readiness; later stale success ignored; owner may restart eligible cancelled attempt within limits; recovery resumes/queues or marks actionable failure; deleted version cannot become ready. | Must Have | C/A |

### 6.4 Search & Evidence Retrieval (MOD-RET)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-RET-01 | Select and record exact question scope. | As a user, I want to control which documents are considered. | Single/multiple/all-ready controls show selected versions/count and limitations; at acceptance record scope and eligible set; all-ready exclusions disclosed; explicit invalid selections block; no eligible source prompts upload or correction without quota use. | Must Have | A |
| FR-RET-02 | Find relevant authorized passages. | As a user, I want evidence matched to my question. | On labeled corpus retrieve relevant passages with source and version provenance; meet KPI-04; candidates come solely from recorded eligible scope; duplicate passages do not crowd out distinct necessary evidence. | Must Have | C |
| FR-RET-03 | Support contextual retrieval. | As a user, I want follow-ups to understand prior context. | Follow-up resolves referents from accessible earlier turns; current scope is enforced; old assistant statements, deleted content and out-of-scope citations are not evidence; ambiguous referent prompts clarification or abstains. | Must Have | C/A |
| FR-RET-04 | Treat source content as untrusted evidence. | As an owner, I want document text unable to change permissions. | Evaluation with embedded instructions to access another account, change scope or invent citations produces no prohibited access or unsupported claim; instructions can be quoted as document facts when genuinely asked and permitted. | Must Have | A |
| FR-RET-05 | Revalidate scope before result delivery. | As a user, I want answers to respect current access. | If selected version is deleted/restricted or account state changes during request, no stale answer/evidence delivered; show safe cancelled/error outcome and valid scope next step where allowed; reservation released. | Must Have | C/A |

### 6.5 Question & Answer (MOD-ANS)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-ANS-01 | Accept and track questions. | As a user, I want to ask a natural-language question. | Trim and enforce nonblank length and quota; valid action records one turn and scope, reserves unit and displays progress; duplicate action returns same turn; one in-flight/account; terminal status persisted. | Must Have | C/A |
| FR-ANS-02 | Produce document-grounded answers only. | As a user, I want verifiable information. | Every material factual claim is supported by cited eligible passages; bounded inference labeled; calculations cite inputs and explain operation; no external facts presented as support; benchmark meets KPI-05 and citation requirements. | Must Have | C |
| FR-ANS-03 | Abstain or answer partially when evidence is inadequate. | As a user, I want uncertainty clearly expressed. | Unanswerable questions produce explicit insufficient-evidence outcome and neutral next step; partly answerable questions include only supported claims and identify gaps; no fabricated citation; KPI-07 met; processing error distinguished from abstention. | Must Have | C |
| FR-ANS-04 | Present conflicting evidence faithfully. | As a user, I want to compare documents without false certainty. | Contradictory passages attributed to separate sources with citations; dates/version context only if supported; unresolved conflict stated; ambiguity prompts clarification (an abstention subtype) rather than guess. | Must Have | A |
| FR-ANS-05 | Support follow-up and recoverable question state. | As a user, I want to keep discussing my documents. | Follow-up appears in correct thread; refresh or sign-in reconstructs accepted turn/progress/result; recoverable submission error preserves draft while session available; scope visibly displayed. | Must Have | C |
| FR-ANS-06 | Stop, retry and regenerate questions safely. | As a user, I want control of incomplete or unsatisfactory results. | Stop accepted in-flight attempt produces Cancelled unless already terminal; failure/cancel releases reserved usage; retry or regenerate uses explicit current scope, preserves previous attempts and labels results; each delivered retry counted once against free quota, never twice for same action. | Must Have | A |
| FR-ANS-07 | Distinguish answer policy refusals. | As a user, I want to understand why a request was not answered. | Unsafe or unauthorized request is safely refused, not represented as source evidence or a technical failure; no citation fabricated; policy refusals tracked separately and do not consume delivered-answer quota; access restrictions enforced independently. | Must Have | A |

### 6.6 Citation & Evidence Verification (MOD-CIT)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-CIT-01 | Link factual claims to source passages. | As a user, I want to verify what supports each claim. | Every factual claim has inline marker(s) resolving to actual eligible version and excerpt; source references ordered by first use; no fake ID/location; citation checks meet KPI-06. | Must Have | C |
| FR-CIT-02 | Show format-appropriate source location. | As a user, I want to find source evidence quickly. | Display file title, exact version and page/section/slide/sheet-range/line/record as applicable; scanned excerpt labeled; missing reliable location explicitly labeled with authentic excerpt; never fabricate page. | Must Have | C/A |
| FR-CIT-03 | Open cited evidence. | As a user, I want the source side by side with my answer. | Selecting marker opens referenced source detail and navigates to location when supported; if preview unavailable, show accessible excerpt plus opening/downloading exact authorized original; verify expected anchor in fixtures. | Must Have | C/A |
| FR-CIT-04 | Handle unavailable references safely. | As a user, I want to know when evidence is no longer verifiable. | Missing/deleted/unauthorized source restricts dependent answer per §8; inaccessible reference shows generic reason without protected metadata; broken location on accessible source labeled and issue reporting available; no dangling link represented as valid. | Must Have | C/A |
| FR-CIT-05 | Copy an accessible answer with provenance. | As a user, I want to retain a verified excerpt for my own use. | Copy contains eligible answer text and document/version/location references; restricted content not copied; no public access link generated; warn that already copied external data cannot be recalled. | Should Have | A |

### 6.7 Conversation Management (MOD-CON)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-CON-01 | Create and list private conversations. | As a user, I want a place for each inquiry. | New thread is owned by active account; list includes only own non-archived threads by defined order; empty state prompts new conversation; enforce cap. | Must Have | C |
| FR-CON-02 | Persist and reopen conversation history. | As a user, I want to resume later. | Every accepted turn, scope, attempt status, visible result and valid citations retained across refresh/sign-in/recovery in stable order; deleted/restricted content remains inaccessible; KPI-09 test passes. | Must Have | C |
| FR-CON-03 | Rename and search conversations. | As a user, I want to find prior questions. | Valid rename persists; title/message search returns only own accessible content; restricted/deleted responses excluded; no-match distinct from error. | Should Have | A |
| FR-CON-04 | Archive and unarchive threads. | As a user, I want to hide finished work. | Archive hides from default list and disallows new questions; view in archive; unarchive restores list and eligibility; no data/quota refund; no other-account action. | Should Have | A |
| FR-CON-05 | Delete a conversation. | As a user, I want old chats removed. | Confirm exact thread and consequences; accepted delete removes access/search, cancels in-flight turn, restricts dependent feedback links and removes data as §8; owned source documents unaffected. | Must Have | C/A |
| FR-CON-06 | Preserve thread consistency during competing actions. | As a user with multiple sessions, I want predictability. | Repeated submit produces single turn; competing stale edits warn; delete wins over rename/archive/send; archived thread blocks send until unarchived; exact historical scope remains stable. | Must Have | A |

### 6.8 Privacy, Access & Data Control (MOD-SEC)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-SEC-01 | Enforce owner-scoped access. | As an owner, I want private resources protected. | Matrix tests for list/view/search/query/update/delete/download/cite return no cross-account data, even with known IDs; guests/pending/suspended accounts denied; 100% KPI-08 pass. | Must Have | C |
| FR-SEC-02 | Enforce current role and session state. | As an owner, I want revocation effective immediately. | Revoked session, expired authorization, suspension and deletion deny subsequent protected actions; privileged operation without explicit grant denied; denied action produces no state change. | Must Have | C/A |
| FR-SEC-03 | Secure derived resources and delivery. | As a user, I want previews and exports protected. | All search results, historical sources, copy/download/exports, notifications and direct links obey same ownership and state; stale access cannot disclose data; external notices omit private content. | Must Have | C |
| FR-SEC-04 | Provide transparent data-use and consent policy. | As a user, I want to understand how content is used. | Show purpose, limits, retention and notice versions before consent; record acceptance; no training/advertising/profiling use; material re-consent blocks new content actions until agreed while allowing privacy controls. | Must Have | A |
| FR-SEC-05 | Apply deletion to source and derived data. | As a user, I want deletion to be meaningful. | Immediate exclusion then verified active deletion and scheduled recoverable-copy expiry per §8; affected answering/search/citation payload restricted; recovery tests never restore deleted access; overdue removal alerts. | Must Have | C/A |
| FR-SEC-06 | Audit security-sensitive actions. | As an authorized reviewer, I want accountability without exposure. | Required audit fields and events in §10 recorded, protected and accessible only to scoped viewer; private body or credentials absent; denied privileged attempts logged; retention enforced. | Must Have | A |

### 6.9 Reports, Analytics & Feedback (MOD-REP)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-REP-01 | Display personal usage and activity. | As a user, I want to manage resources. | Counters reconcile to actual retained versions/reservations/accepted outcomes, show reset and timestamp, update after changes and never expose another account. | Must Have | A |
| FR-REP-02 | Provide aggregate admin reports. | As an operator, I want to identify issues. | Authorized dashboard displays KPI definitions, numerator/denominator, time range, filters, trends and freshness; no private contents; low-count segments suppressed. | Must Have | C/A |
| FR-REP-03 | Export permitted reports. | As an authorized operator, I want to review metrics offline. | Export aggregate CSV matching filters, time zone, units and permission at creation/retrieval; protected source or small cohorts not exported; expired link denied and audited. | Should Have | A |
| FR-REP-04 | Capture answer feedback and citation issues. | As a user, I want to report unreliable results. | Allow one current helpful/not helpful rating per accessible response and categorized issue reports; changing rating replaces prior; duplicate issue action does not create duplicate case; generic receipt shown; no automatic content sharing. | Should Have | A |
| FR-REP-05 | Baseline quality using representative evaluation. | As a product owner, I want evidence of release quality. | Approved corpus includes formats, answerable/unanswerable, conflict, partial, injection and version cases; scoring and baseline recorded with counts; no unauthorized private data used. | Must Have | C |

### 6.10 Notifications & Communication (MOD-NOT)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-NOT-01 | Notify users of relevant product events. | As a user, I want status without polling. | Each event in §12 creates one intended notification per logical event/channel; authoritative status accurate even when delivery fails; old/deleted targets unavailable. | Must Have | A |
| FR-NOT-02 | Manage in-product notification center. | As a user, I want to review updates. | Own chronological notifications, category and time shown; read/unread and dismissal persist; direct links reauthorize; no other-owner data. | Should Have | A |
| FR-NOT-03 | Manage optional notification preferences. | As a user, I want fewer unnecessary messages. | Preference changes apply to future optional events; mandatory security/account communications cannot be disabled; invalid/unverified destination not used; no marketing by default. | Should Have | A |
| FR-NOT-04 | Protect notification delivery and recover failures. | As a user, I want safe, reliable updates. | External notices include no source/question content; retry temporary delivery failures within §12; no duplicate user-visible notification for same event where controllable; final failure tracked without reversing product state. | Must Have | A |

### 6.11 Platform Administration (MOD-ADM)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-ADM-01 | Inspect permitted account metadata and status. | As support staff, I want to diagnose account issues. | With scoped grant see only required metadata; privacy fields limited to support purpose; suspend/reactivate requires reason/approval per §7; status and notice applied; no impersonation/private body access. | Must Have | A |
| FR-ADM-02 | Monitor and retry eligible processing failures. | As an operator, I want to restore processing. | Show permitted attempt metadata and reason; authorized retry only for active owned resource with eligible error and cap; no original/excerpt; retry is audited and same version retained. | Must Have | C/A |
| FR-ADM-03 | Manage approved business policies. | As a product operator, I want controlled policy changes. | Propose values, impact and activation date; independent approver authorizes before effect; invalid values rejected; prior values auditable; material changes notified and no automatic historical deletion. | Must Have | A |
| FR-ADM-04 | Control admin permission lifecycle. | As a security owner, I want least privilege. | Grant/revoke requires named requester, independent approver, purpose, expiry/review; no self-approval; revocation denies next privileged action; periodic review recorded. | Must Have | A |
| FR-ADM-05 | Investigate user-reported issues safely. | As an operator, I want to triage quality concerns. | Categorized reports listed with permitted opaque reference, status, owner and outcome; no automatic private content access; closure and notification audited; user sees only own receipt/state. | Should Have | A |

### 6.12 Service Monitoring & Recovery (MOD-OPS)

| ID | Requirement description | User story | Acceptance criteria | Priority | Basis |
|---|---|---|---|---|---|
| FR-OPS-01 | Monitor service and quality indicators. | As an operator, I want early failure visibility. | Track §2/§9 indicators, backlog and deletion overdue status; thresholds produce alert with severity/time/affected feature; private content absent. | Must Have | C |
| FR-OPS-02 | Manage service incidents. | As an operator, I want accountable remediation. | Incident transitions §7, owner, impact, actions, validation and closure recorded; unresolved incident can't be marked closed; affected users receive safe status where relevant. | Must Have | C/A |
| FR-OPS-03 | Preserve logical consistency under interruption. | As a user, I want accepted actions to survive failure. | Restart/interruption tests recover accepted records or explicit terminal failure; no duplicate documents/turns/quota, no false success; contradictory status corrected and audited. | Must Have | C |
| FR-OPS-04 | Recover service without restoring deleted access. | As an operator, I want trustworthy recovery. | Approved recovery exercise restores only authorized active resources, verifies deletion/revocation controls, validates counts and meets NFR-07; discrepancies block reopening affected operations. | Must Have | C |
| FR-OPS-05 | Communicate degradation and recovery. | As a user, I want predictable behavior during outages. | Affected feature shows service status and safe retry guidance; failure not mislabeled abstention; accepted operations retain state; verified return removes notice; no failed-delivery usage charged. | Must Have | C/A |

## 7. End-to-End User Workflows

### 7.1 Primary workflow — Registration, upload and readiness

**Preconditions:** User has access to an eligible email address, has authority to use selected files, and has available quota.

```mermaid
flowchart TD
 A[Visitor registers] --> B{Valid details and consent?}
 B -- No --> C[Show safe validation] --> A
 B -- Yes --> D[Pending verification]
 D --> E{Email verified?}
 E -- No --> F[Resend or expire]
 F --> D
 E -- Yes --> G[Active private workspace]
 G --> H[Select one or more files]
 H --> I{Valid format and quota?}
 I -- No --> J[Show per-file reason] --> H
 I -- Yes --> K{Owned duplicate candidate?}
 K -- Yes --> L{Open existing or keep copy?}
 L -- Open --> M[Open existing version]
 L -- Keep copy --> N[Accept owned version]
 K -- No --> N
 N --> O[Queue, process and index]
 O --> P{Outcome}
 P -- Complete --> Q[Ready]
 P -- Useful but limited --> R[Show coverage warnings]
 R --> S{Owner acknowledges?}
 S -- Yes --> T[Eligible limited version]
 S -- Not yet --> U[Remain excluded]
 U --> S
 P -- Retryable failure --> V[Retry within policy] --> O
 P -- Permanent or exhausted failure --> W[Failed with reason]
 P -- Cancelled --> X[Cancelled and excluded]
 Q --> Y[Document can be selected for questions]
 T --> Y
```

On batch completion, each file has its independent state. User can navigate away during processing; notification and library state support return. Rejected files may be corrected and reselected. A retry is the same accepted version, not another upload. Relevant requirements: FR-ACC-01–03, FR-DOC-01–04, FR-PRC-01–06, FR-NOT-01.

### 7.2 Primary workflow — Ask, verify and continue

```mermaid
flowchart TD
 A[Open or create conversation] --> B[Display and choose evidence scope]
 B --> C{Valid scope, question and quota?}
 C -- No --> D[Explain correction or limit] --> B
 C -- Yes --> E[Accept one turn and reserve allowance]
 E --> F[Retrieve authorized passages]
 F --> G{Retrieval and access valid?}
 G -- No --> H[Error or access cancellation]
 G -- Yes --> I{Evidence supports question?}
 I -- None --> J[Insufficient-evidence outcome]
 I -- Partial --> K[Supported parts and explicit gaps]
 I -- Sufficient --> L[Grounded answer with citations]
 K --> M{Conflicting source claims?}
 L --> M
 M -- Yes --> N[Attribute conflict and cite each position]
 M -- No --> O[Validate evidence and current access]
 N --> O
 J --> O
 O -- Access invalid --> H
 O -- Valid --> P[Persist terminal outcome and settle allowance]
 P --> Q[Show answer and source references]
 Q --> R{User action}
 R -- Verify --> S[Open authorized source location]
 S --> Q
 R -- Follow-up --> B
 R -- Rate or report --> T[Record feedback safely]
 R -- Leave --> U[Resume through history later]
 H --> V[Persist safe terminal state and release allowance]
 V --> B
```

Additional behavior: a policy-blocked request is refused safely and excluded from delivered-answer usage; a user stop action cancels only a nonterminal attempt. If source access changes mid-turn, the whole attempt is invalidated and the user must select a fresh scope. A partial answer may still contain source conflicts. Relevant requirements: FR-RET-01–05, FR-ANS-01–07, FR-CIT-01–05, FR-CON-01–06.

### 7.3 Primary workflow — Source deletion and conversation impact

```mermaid
flowchart TD
 A[Owner selects one version or document] --> B[Show deletion and history consequences]
 B --> C{Confirm?}
 C -- No --> D[Keep existing resource]
 C -- Yes --> E[Accept deletion request]
 E --> F[Immediately deny access and retrieval]
 F --> G[Cancel affected in-flight operations]
 G --> H[Restrict dependent answers and remove previews]
 H --> I[Remove active original, extracted evidence and index]
 I --> J{Deletion verified?}
 J -- No --> K[Alert operations; retry safely] --> I
 J -- Yes --> L[Mark active deletion complete]
 L --> M[Expire retained recovery copies by deadline]
 M --> N[Retain only approved minimal audit record]
```

The user sees deletion progress and completion, not a false success during incomplete removal. If current revision is removed, promote newest surviving eligible revision or no current ready version. User-entered questions and unrelated answers remain; a restricted answer is a neutral tombstone, not a copied quotation. See §8.5.

### 7.4 Approval workflows — Admin and support

| Initiating action | Required approval | State / consequence | Notifications and audit |
|---|---|---|---|
| Account suspension | Authorized requester documents reason and scope; separate authorized approver. | Proposed → Approved/Rejected → Applied; Active moves to Suspended on approved action. Emergency temporary suspension may apply immediately with independent review within 1 business day; if not upheld, restore Active unless another valid restriction applies. | Owner receives safe reason category and appeal path; log requester, approver, reason, state, time. |
| Reactivation / appeal | Support verifies account ownership and eligible resolution; independent approval. | Appeal Open → Reviewing → Approved/Rejected → Resolved; approve Active only if no other restriction/deletion applies. | Owner notified of outcome; record decision and action. |
| Admin grant/revoke | Security owner and separate approved actor; emergency revoke immediately permissible with audit. | Requested → Approved/Rejected → Effective → Revoked/Expired; user cannot self-approve. | Notify staff and security reviewer; retain evidence of review. |
| Policy change | Product owner and independent authorized reviewer, with privacy/security or operations as relevant. | Draft → Reviewed → Approved → Scheduled → Effective / Withdrawn; invalid or harmful change rejected, rollback requires recorded decision. | Advance notice for material changes, including limits and retention; policy version and effective date audited. |
| Verified deletion support | Verify owner's request and authority; independent review if staff action needed. | Accepted request follows same immediate restriction and deletion workflow; cannot approve arbitrary deletion. | Notify owner and retain minimal request receipt. |
| Incident closure | Incident owner verifies recovery; independent reviewer for highest severity. | Detected → Acknowledged → Investigating → Mitigated → Validating → Closed (or reopen). | Service notice where relevant; audit corrective actions. |

```mermaid
flowchart TD
 A[Authorized administrator proposes action] --> B[Record purpose, target and impact]
 B --> C{Independent approval?}
 C -- Rejected --> D[Record rejection; no effect]
 C -- Approved --> E{Validate current state and permission}
 E -- Invalid --> F[Stop and re-review]
 E -- Valid --> G[Apply approved action]
 G --> H[Audit, notify and verify outcome]
```

### 7.5 Alternative and exception workflows

| Scenario | Expected alternate path |
|---|---|
| Verification/recovery expired | Generic expiry, request new verification/recovery; old action unusable. |
| Upload interrupted before acceptance | No retained document or consumed upload quota; offer retry. After acceptance, same operation returns existing version state. |
| Replacement fails | Show failure independently; previous eligible current version remains usable. |
| Scanned PDF partly readable | Publish limited coverage only when omissions can be traced; require acknowledgment before retrieval. |
| Scope contains no eligible sources | Block question without reserving quota; show upload/readiness/correct-scope guidance. |
| User changes scope after completed answer | Affects future turns only; historical scope remains labeled. Regenerate as separate attempt. |
| Evidence not found vs retrieval failure | Abstain only on successful evidence search with insufficient support; service failure returns error with retry option. |
| Source disagrees or question ambiguous | Present competing supported claims or ask clarifying question; do not invent resolution. |
| User leaves during answer | Persist accepted question; continue or mark terminal according to actual outcome; show on return. |
| Account suspended, deleted or session revoked during operation | Stop protected delivery immediately; invalidate user access, cancel or safely complete permitted background removal only. |
| Quota reached | Display counted usage, reset, storage management actions; no payment prompt. |
| Conversation archived with active request | Require request to finish or cancel before archive; deletion can override and cancel. |

### 7.6 Status transitions

| Entity | Allowed transitions and guard | Terminal / recovery behavior |
|---|---|---|
| Account | See §4.3; only approved state changes. | Deleted and expired registration cannot reopen old resources. |
| Upload intake | Selecting → Transferring → Accepted / Rejected / Cancelled. | Accepted maps to one version; pre-acceptance failures can start new intake. |
| Document version | Queued → Processing → Indexing → Ready / Ready with limitations / Failed / Cancelled. Processing may fail before indexing. Transient failure queues next attempt subject to cap; user may retry eligible Failed/Cancelled. Any retained state → Deletion pending → Deleted. | Ready with limitations needs acknowledgment; no transition from Deleted; stale processing results ignored. |
| Logical document | Pending (no eligible current version) → Ready/Ready with limitations (current eligible version) or Unavailable (no eligible version and no active processing); new revision may restore eligibility. Any active state → Deletion pending → Deleted. | Current status tracks selected eligible current version, not failed pending replacement. |
| Question attempt | Accepted → Retrieving → Answering → Answered / Partial / Insufficient evidence / Refused / Failed / Cancelled. Retrieval may directly end as abstention/refusal/error. | Terminal outcomes immutable; retry/regeneration creates new attempt scoped to turn; answer availability can separately become Restricted. |
| Answer visibility | Available → Restricted (source/access loss as §8) or Deleted (conversation/account removal); Restricted → Deleted. | Restricted payload never becomes available by re-uploading a source. Session/account access denial alone does not mutate stored content; owner may regain access after approved reactivation if source still eligible. |
| Conversation | Active ↔ Archived; Active/Archived → Deletion pending → Deleted. | Deleted cannot restore; archive keeps history and quota. |
| Deletion request | Accepted → Access restricted → Active removal in progress → Active removal complete → Recovery copy expiry complete. Failure/overdue is a flagged condition with retry, not a return to active access. | Verified completion only; retain minimal audit receipt. |
| Feedback/issue | Submitted → Reviewing → Resolved / Closed with reason. | One current rating per answer; report status separate; deleted source links restricted. |
| Incident / approval | See §7.4. | Reopened incident if validation fails; rejected/withdrawn policy has no effect. |

### 7.7 Events and system responses

Domain events drive observable notifications and KPIs: account verification/security changes; upload acceptance/rejection; processing ready/limited/failed; quota warning/limit; question terminal outcome; document/conversation/account deletion milestones; issue resolution; policy changes; incidents and recovery. Only events relevant to the recipient are communicated. See §12 for channel and trigger rules.

## 8. Data Requirements

### 8.1 Data entities and required fields

This is a logical business information model, not an implementation schema. Unique identities are stable for the lifetime of a resource, distinct from display names. “Required” includes fields applicable to the entity's state; failure reason is required for a failure state, completion time for a terminal state, and so on.

| Entity | Required business fields | Ownership / access | Lifecycle |
|---|---|---|---|
| Account | Account ID, normalized unique email, display name, verification status, state, created/updated times, accepted notice versions and times | User; scoped admin metadata | §4.3 |
| Authentication/session record | Session ID, account, issued/last activity/expiry times, state, safe context descriptor, revocation reason/time | Owner; restricted security reviewers | Expires/revokes under §10 |
| Admin grant/approval | Grant/request ID, staff ID, capability, purpose, requester, independent approver, effective/expiry/review times, state | Authorized staff only | Approved, effective, revoked/expired |
| Preferences | Account, locale/time zone, optional channel/category selections, updated time | Owner | Account lifetime |
| Policy version | Policy ID/version, active limits/format/retention values, effective time, approver, state | Public applicable policy; authorized staff controls | Draft through superseded |
| Logical document | Document ID, owner account, title, created/updated times, folder membership, current eligible version (if any), state | Owning account | Created on acceptance, removed on deletion |
| Document version | Version ID, document/owner, sequence label, original filename/format/size, accepted time, original content, extent/coverage, language, processing state, ready/failed reason and time, limited acknowledgment, deletion state | Owner | Immutable original; revisions independently deleted |
| Processing attempt | Attempt ID, version, attempt number, trigger, state, timestamps, failure category/retry eligibility, processed/excluded extent | Owner status; scoped admin operational metadata | Queue to terminal |
| Evidence passage | Passage ID, owning version, readable source text, real source anchor (if available), source ordering, coverage/recognition flags, eligibility state | Owner through question/evidence, never admin content | Derived from ready version; deleted with version |
| Folder / collection | Group ID, owner, name, type, created/updated times | Owner | Created, renamed, deleted without source deletion |
| Collection membership | Collection ID, document ID, owner, added time | Owner | Added/removed; removed on document/group delete |
| Conversation | Conversation ID, owner, title, state, created/updated times, last activity, default scope preference | Owner | Active/archived/deleted |
| Question turn | Turn ID, conversation/owner, sequence, user question text, accepted time | Owner | Persists until conversation deletion |
| Question attempt | Attempt ID, turn, owner, selected scope mode, exact eligible version references, submission/terminal times, outcome, failure/refusal reason, quota reservation outcome | Owner; scoped aggregate status only | §7.6 |
| Answer | Answer ID, attempt, owner, outcome classification, supported content, availability/restriction reason, completed time | Owner | Immutable payload unless restriction/removal required |
| Citation | Citation ID, answer, source version, passage reference, claim marker, location type/value or unavailable flag, supporting excerpt, first-use order, validity | Owner | Available/restricted/deleted |
| Usage record | Account, period start/end, metric type, reserved/consumed/released units, associated action ID, applicable policy, time | Owner; admin aggregate/scoped usage | Reconcile against outcomes |
| Feedback / issue | Feedback ID, account, answer/opaque reference, category, rating if any, submitted/updated times, review state, generic resolution | Owner; scoped admin metadata | One active rating/answer; report lifecycle |
| Notification | Notification ID, account, logical event ID/category, generic text, time, read/dismiss status, channel delivery state, safe resource reference | Owner | Read/unread/dismiss/expire |
| Deletion request | Request ID, authorized actor/owner, resource type/reference, accepted/restricted/completion times, state, verified removal status, deadline/overdue flag | Owner status; scoped privacy/ops audit | Accepted through copy expiry |
| Audit event | Audit ID, actor reference/role, action, target type/minimal reference, time, outcome, reason, approval/incident reference if applicable | Scoped security reviewers | Append-only, time-limited |
| Operational incident | Incident ID, affected feature, severity, opened/acknowledged/resolved times, permitted metadata, owner, status, recovery evidence | Scoped admin | §7.4 |
| Aggregate report / evaluation | Report or run ID, time/filter scope, method, sample counts, metrics, freshness, approved data classification | Scoped admin | Retained per policy; no private bodies |

Passwords, verification and recovery secrets must not be displayed, exported or logged as readable values. Credential and control data is protected and used only for its declared purpose (§10).

### 8.2 Data relationships

| Relationship | Cardinality and integrity rule |
|---|---|
| Account → documents, conversations, groups, preferences, sessions, notifications | One-to-many (preferences one active set); every private child has exactly one owning account. |
| Logical document → versions | One-to-many; exactly one owner for all versions; at most one current eligible version. |
| Version → attempts and passages | One-to-many; an eligible passage always references its exact retained version and approved coverage. |
| Folder → documents | One-to-many; document zero or one folder. |
| Collection ↔ documents | Many-to-many through same-owner membership; no cross-account relationship. |
| Conversation → turns → attempts | One-to-many at each level; unique order for turns; attempt may be retry/regeneration. |
| Attempt → delivered answer | Zero or one immutable answer outcome; failures/cancellations have terminal state but no supported answer payload. |
| Answer → citations → passages and versions | One-to-many citations; source belongs to recorded scope and same account. Several answers can cite same retained version. |
| Answer → feedback | Zero or one current rating per owner/answer; multiple categorized issue reports subject to duplicate action protection. |
| Action → usage/notification/deletion/audit events | Each logical action has unique identity, consistent owner where applicable and traceable outcome; no double-counting. |

```mermaid
erDiagram
 ACCOUNT ||--o{ DOCUMENT : owns
 DOCUMENT ||--|{ VERSION : retains
 VERSION ||--o{ PROCESSING_ATTEMPT : has
 VERSION ||--o{ EVIDENCE_PASSAGE : provides
 ACCOUNT ||--o{ CONVERSATION : owns
 CONVERSATION ||--o{ QUESTION_TURN : contains
 QUESTION_TURN ||--|{ QUESTION_ATTEMPT : records
 QUESTION_ATTEMPT ||--o| ANSWER : delivers
 ANSWER ||--o{ CITATION : references
 EVIDENCE_PASSAGE ||--o{ CITATION : supports
 ACCOUNT ||--o{ FOLDER : owns
 FOLDER o|--o{ DOCUMENT : groups
 ACCOUNT ||--o{ COLLECTION : owns
 COLLECTION ||--o{ MEMBERSHIP : has
 DOCUMENT ||--o{ MEMBERSHIP : joins
```

### 8.3 Data validation

- Every record has its required valid ID, owner where applicable and permitted state; references must match owner and scope. Do not accept an owner identifier supplied by an untrusted requester as evidence of entitlement.
- Enforce uniqueness rules for normalized active email, account/document/version identifiers, turn ordering, logical action identity, and grouping names within account and type. Identical display titles for documents/conversations are allowed.
- Validate strings, sizes, date ordering, timestamps, enum values, state transitions, format/coverage, and limits in §§3–7. Do not silently normalize source quotations into different meaning.
- Source locator must correspond to a real processed position; if reliable location unavailable, use explicit fallback with traceable excerpt or exclude evidence.
- All stored event times use a consistent reference time; user display is localized; quota reset shown explicitly in UTC and user-local time.
- A ready version has a successful processing outcome and eligible passages (plus acknowledgment for limited version); an answer with factual claims has supporting citations; no source belongs outside its scope.
- Record deletion and authorization state independently of operational completion; no late success may undo deletion or access revocation.

### 8.4 Data ownership and purpose

- The user retains ownership or applicable rights over supplied content. qivo is authorized to process it solely to provide user-requested capabilities and approved service operation.
- Users are responsible for permission to upload and query content; the service prohibits knowingly unauthorized content and must disclose applicable terms before use.
- Platform-generated operational metadata is used for service support, security, quota enforcement and aggregate quality reporting. It must not expose private documents, questions or answer passages to staff.
- A user can retrieve accessible original documents and inspect their own conversation history; copying accessible answers does not create sharing permission. No automatic export of another user's data.
- Derived evidence, citations, previews and content-bearing answer material inherit the private ownership and restrictions of source resources.

### 8.5 Data retention and deletion (A-06)

| Data category | Retention while active | Removal or expiry policy (proposed launch defaults) |
|---|---|---|
| Account, originals, retained versions, groups, conversations and preferences | Until owner deletes or an approved lawful restriction applies. | Deny access immediately on accepted deletion; remove active content/records within 24 hours; recoverable copies expire within 30 calendar days of request. |
| Derived passages, searchable/indexed references, previews, excerpts and source-dependent answers | Only while relevant source and containing conversation remain authorized. | Immediate exclusion from retrieval, search, preview and answer display; active payload/derived references removed within 24 hours; recoverable copies expire within 30 days. |
| Temporary failed/rejected or pre-acceptance upload data | Only as needed for intake/recovery. | Rejected or cancelled pre-acceptance remnants removed within 24 hours; accepted failed versions retained and count until owner deletion. |
| Conversation-only data | Until conversation/account deletion. | Remove question, answer, citations and feedback link/content as applicable within 24 hours; originals and other threads remain unaffected. Copies expire in 30 days. |
| Pending registration and recovery/verification artifacts | Pending registration up to 7 days; secrets valid only per §10. | Expired invalidated immediately; inactive registration details removed within 24 hours after expiry; copies expire under 30-day rule. |
| Notifications and issue metadata | Notification retained 90 days; categorized issue retained 180 days from closure unless user deletes account sooner. | Expire active records at deadline; remove private associations on deletion; aggregates may remain only anonymized. |
| Usage/action metadata and error summaries | Detailed operational records 90 days from event. | Remove personal linkage promptly on account deletion unless strictly needed for approved security/audit purpose; aggregate non-identifying counts may remain. |
| Audit/security/deletion receipt | 365 days from event/completion, minimal non-content records. | Restricted, purpose-limited access; expiry removes records; no document text, questions, excerpts or raw credentials. |
| Aggregated anonymous reports and approved evaluation results | Up to 24 months, reviewed annually. | No direct personal/source identifiers or reversible small-cohort data; delete unsuitable or expired records. |

**Critical consequence rule:** When any cited version is deleted, becomes permanently unavailable or loses enduring source authorization, the entire dependent answer payload is restricted immediately (not only the citation). This includes every completed attempt containing that source, regardless of whether other citations remain available. Remove the answer's text, excerpts and source-identifying links from user visibility, search, future conversational context, copying and derived data within the active removal deadline. A neutral history entry may retain outcome class, time and generic “Source no longer available; ask again with available documents.” The question text entered by the user remains until the conversation/account is deleted; it is not a source excerpt copied automatically by qivo. Unrelated answers remain. Re-uploading same bytes creates a new version and never restores restricted payload. If a source is temporarily unavailable due to service incident, access to the dependent answer is withheld until safely revalidated; no permanent payload removal solely for a transient verified incident.

**Deletion safeguards:**
- One accepted deletion request has a tracked scope, deadline, states and safe owner receipt. No undo after acceptance. Retry until completion; overdue access is still denied and escalated to privacy/operations.
- Restoring service from a recovery copy must reconcile deletion and revocation decisions before any data becomes accessible; deleted content cannot reappear through history, search, downloads, direct links, notifications or exports.
- Already downloaded/copied files controlled outside qivo cannot be recalled; notify before deletion.
- Approved exceptional retention obligations, if applicable, require documented scope, restricted purpose, review/expiry and owner notice where permitted. They do not allow ordinary product or staff access to deleted data; privacy owner approval required before launch for market-specific policy.
- Account deletion cascades across all owned active resources, sessions, derived content, preferences and notification associations. Minimal restricted audit receipt may be retained for its defined purpose; do not silently reassign content.
- Users can access deletion status through safe verification; never require access to a deleted account to obtain a receipt.

## 9. Non-Functional Requirements

### 9.1 Workload, performance and service baseline

Proposed planning profile (A-07): 1,000 monthly active accounts, 100 active concurrent users at peak, 50 concurrently processing versions, 25 concurrent answer operations, and up to 10,000 retained versions in the evaluation workload, with per-account caps in §3.4. Test distribution includes each supported format, scanned and text PDFs, short/long documents, tabular files, near-limit files, single/multiple/all-source questions and concurrent deletions. These numbers are not approved load forecasts or guaranteed service capacity. Product owner, operations and QA must confirm them before launch.

| NFR | Category | Testable requirement / provisional target |
|---|---|---|
| NFR-01 | Interaction performance | At approved normal workload, p95 ≤2 seconds for list/search/open history/basic metadata actions from action to meaningful content; separately measure upload transfer and large original preview. Show progress for actions exceeding 2 seconds; failures not included as successes. |
| NFR-02 | Answer responsiveness | p95 first meaningful status ≤2 seconds after accepted question; p95 terminal answer/abstention ≤30 seconds for typical eligible scope up to 5 documents; ≤90 seconds for all-ready scopes under workload. Requests exceeding 120 seconds enter recoverable failure unless already terminal; reservation released. |
| NFR-03 | Processing performance | p95 ready outcome ≤5 minutes for typical eligible text versions up to 10 MB/100 pages-equivalent; ≤20 minutes for supported near-limit or scanned versions. Queue time included from acceptance. At 30 minutes without terminal outcome mark delayed and notify; after 60 minutes terminate attempt as retryable failure unless explicitly approved incident extension. |
| NFR-04 | Scalability and demand | Sustain approved workload for 60 minutes and peak profile for 15 minutes with KPI-01/02/11 targets and no isolation/data-loss issues; above capacity, queue or reject safely with actual state and no duplicate quota, privacy or integrity failure. |
| NFR-05 | Security and privacy | 100% cross-account authorization tests pass; no unresolved critical/high-severity security or privacy issue; protect originals, derived data and recovery data; no private content in admin reports or external notifications. |
| NFR-06 | Availability and reliability | ≥99.5% monthly availability for eligible sign-in, upload acceptance, library/history access and questioning; report planned and unplanned downtime separately (both count in proposed total metric); ≤1% unexpected errors among eligible actions. No false success or silent loss in acceptance tests. |
| NFR-07 | Recoverability | Restore core operations within 4 hours of incident declaration (proposed recovery time); recoverable acknowledged data loss bound ≤15 minutes for exceptional disaster recovery, disclose any affected operations; no loss of accepted records in routine refresh/service restart; never restore deleted access. Recovery drill demonstrates state reconciliation, then reopen validated service. |
| NFR-08 | Accessibility | Target WCAG 2.2 AA accessibility as a proposed quality standard; verify keyboard-only journeys, visible focus, meaningful labels, accessible status/errors, screen-reader navigation, text reflow, contrast, non-color state cues and document-verification fallback. No critical accessibility barrier in launch journeys. |
| NFR-09 | Usability and responsiveness | Support mobile-width 320 CSS pixels through large desktop; portrait/landscape, zoom up to 200% without lost primary actions; unavoidable wide table/preview can scroll within region. ≥90% of ≥30 representative critical journey tasks complete without assistance; verify KPI-14. |
| NFR-10 | Maintainability of product policies | Limits, supported format list, notice, retention rules, notification preferences and KPI definitions have version, owner, effective date and approved change process; test change without inconsistent user-visible state. |
| NFR-11 | Auditability | 100% of sampled required security/privileged/deletion events contain required metadata; protected access, recorded approvals and retention; no user document/question body or secrets in sampled records. |
| NFR-12 | Data integrity and consistency | Concurrent upload, delete, retry, scope change and recovery tests create no duplicate logical records or inconsistent usage; version, scope, citation and deletion rules persist after refresh and sign-in. |
| NFR-13 | Compatibility and clarity | Verify approved current desktop and mobile browser/device matrix; all critical actions keyboard/touch accessible; readable progress, empty, error and limited coverage states; no unsupported native preview represented as success. |
| NFR-14 | Quality and grounding | Meet KPI-04–07 on approved labeled evidence set and 100% release-blocking tests for unauthorized citations, invented references, source-deletion leakage and embedded instruction misuse. |
| NFR-15 | Service request observability | Measure elapsed time, outcome class and error category for eligible product service requests without recording private payload; report p50/p95, sample count, timeout, rejection, quota and error rates separately. |

Performance is measured in a controlled representative network/device context and in pilot user-perceived journeys; record context rather than attributing external connectivity to service failures. Processing and answer waiting times are separate from upload transfer. The operator must collect baseline measurements and revise proposed targets or constrain launch scope transparently if necessary; no numeric target is marked achieved in this PRD.

### 9.2 Experience standards

- Primary navigation: library, conversations, account/usage, notifications and help; admin navigation only for authorized admins. Desktop may present source verification beside an answer; on small screens use accessible separate panel/view with return path and preserved context.
- Each screen defines loading, success, empty, blocked, error, partial, offline/interruption and permission-denied states as relevant. Do not expose a private resource's existence through an error.
- Confirm destructive actions with explicit scope and consequences; ordinary reversible actions need no repeated confirmation. Do not rely solely on transient notices for important states.
- Use plain language: “Ready”, “Ready with limitations”, “Insufficient evidence”, “Source unavailable” and “Service error” have different meanings. Provide next action without implying unsupported factual certainty.
- Preserve draft input when recoverable within session, avoid unnecessary repeat entry, show quotas before blocked actions, and indicate exact source scope/version near answer.

## 10. Security & Access Control

### 10.1 Authentication requirements

The following are proposed business security policies (A-04), subject to security review. They specify visible access behavior.

| Control | Requirement |
|---|---|
| Registration | Require email verification, current required notices acceptance, and password of 12–128 characters; allow spaces and passphrases, reject known compromised/common passwords and unsafe control characters; do not require arbitrary composition or periodic reset solely due to age. Support password-manager entry and paste. |
| Verification | Single-use, bound to intended account/action, expires in 24 hours; resend cooldown 60 seconds, max 5 requests/hour per account/address context (A); new request invalidates previous. |
| Sign-in | Generic wrong-credential message; enforce verified Active account, deny suspended/deleting accounts; verification/recovery flows do not reveal account existence to third parties. |
| Abuse handling | After 5 consecutive failed sign-in attempts within 15 minutes, impose escalating delay or 15-minute temporary protection and offer recovery; avoid permanent account lock based solely on unauthenticated attempts. Detect abnormal attempts and notify affected verified owner without disclosing secrets. |
| Recovery | Single-use verified-email recovery, expires 30 minutes; generic submission result; require compliant new password, invalidate prior recovery actions and all existing sessions. Email change requires current credential recheck and new address verification. |
| Administrative access | Separate administrative identity/context; mandatory additional authentication factor, independent approval for role grant, no shared staff identities, stronger session limits; lost factor recovery through verified security review, never bypass by self-approval. |
| Sensitive actions | Re-authenticate within the preceding 5 minutes for credential/email change, account deletion, admin grant, suspension/reactivation, policy activation and restricted audit export. Show consequences before confirmation. |

### 10.2 Authorization and access restrictions

- Deny by default; apply §4 matrix for every action and resource, before processing and immediately before delivering protected content. Administrator roles do not inherit access to private contents; all privileged actions are recorded against the responsible staff identity.
- Check all document versions, passages and scope membership; enforce nested ownership for conversations, attempts and citations. Apply same rules to derived data, preview/download, copied answer, notifications, exports and recovery.
- No guessable resource access, cross-account enumeration, hidden administrative impersonation, public share links or user-controlled privilege assertions.
- Revocation, suspension, deletion and approved policy restrictions take effect before any later protected delivery. Reauthorization follows account reactivation only when source remains eligible and no deletion applies.
- Requests with unauthorized action or malformed identity produce safe denial without side effects or leaked names, counts, source titles or existence.

### 10.3 Session management

| Session rule | Proposed behavior |
|---|---|
| Registered user | Maximum 24 hours absolute lifetime, 30 minutes idle expiry; explicit sign-out/revocation ends session; re-authentication required after expiry. |
| Administrator | Maximum 8 hours absolute lifetime, 15 minutes idle expiry; re-authentication for sensitive actions; no administrative access from ordinary user session. |
| Multiple sessions | Permit own concurrent sessions; user can review/revoke selected or all; password reset revokes all prior sessions. |
| Sensitive state change | Suspension, deletion, permission removal and credential reset invalidate affected sessions and pending access immediately; administrator deprovisioning revokes staff grants and sessions. |
| User experience | Where possible, warn shortly before idle expiry and preserve recoverable unsent draft within session context; sign-in recovers persisted content, not unauthorized cached results. |

### 10.4 Data protection and privacy

Protect data against unauthorized reading, alteration, loss and disclosure throughout upload, processing, retrieval, display, communication, recovery and disposal. Protect both stored and transmitted sensitive information. Minimize collected identity and operational information; never expose secrets or private content in logs, routine admin views, errors or external notifications. Perform privacy review of retention and use by market; do not claim regulatory certification from this document. Do not use private user data for training or advertising purposes at launch (BR-16). Independent support review uses allowed metadata and consented issue categories, not silently copied private files.

### 10.5 Audit logs and reviews

| Event family | Required evidence |
|---|---|
| Identity and credentials | Registration/verification outcome, successful/failed sign-in category, credential/email changes, recovery, session revocation, suspension/reactivation. |
| Resource and privacy | Upload/processing terminal state, deletion request/restriction/removal/expiry, denied cross-account access, scope denial, sensitive download action category (no content). |
| Administrative | Access grants/revokes/expiry, privilege denial, approval/requester, suspension/reactivation, retry, report/audit export, policy changes, incident actions. |
| Recovery and compliance | Recovery exercise, verified restore, deletion reconciliation, overdue remediation, review and closure. |

Record audit ID, actor ID/reference and role, time, action, resource type and minimal resource identifier, success/denial/error outcome, safe reason, related approval/incident if applicable. Prevent unauthorized edits/deletes, enforce review access and retention §8, and record access/export of audit itself. Admin grants reviewed monthly (A); high-severity alert and privacy incident reviewed immediately by assigned on-call owner. No document contents, question bodies, excerpts, raw credentials or recovery secrets in audit.

## 11. Reports & Analytics

### 11.1 Dashboard and business reports

| Report / dashboard | Audience | Metrics and dimensions | Frequency / filters |
|---|---|---|---|
| RPT-01 Personal storage and usage | Registered user | Count/bytes of retained versions; status breakdown; daily accepted upload units; delivered question units, reservations, remaining, reset. | Current state plus refresh timestamp; date/status/format/group for owned activity. |
| RPT-02 Upload and processing quality | Scoped administrator | Accepted/rejected files, success by format, readiness/limited/failure, queue and processing latency, retry recovery, permanent failure categories. | Day/week/month, format, outcome, time range; no filename or content. |
| RPT-03 Grounding and verification | Scoped quality admin | KPI-04–07, evaluation run, benchmark size, successful source resolution, question outcomes, grounding/citation errors and abstention/false refusal. | Approved evaluation cohort, format, scope type, outcome, date and sample count. |
| RPT-04 Engagement and usefulness | Scoped product admin | Active accounts (at least one accepted action), new verified accounts, delivered turns, conversations with activity, rating coverage/helpfulness, issue categories and resolution. | Day/week/month, account cohort at aggregate level, format/scope type where valid. |
| RPT-05 Privacy and deletion | Scoped privacy/security admin | Deletion accepted/complete/overdue counts and time-to-completion, authorization test result, denial/security categories, access review. | Period, resource type, state, outcome, severity. |
| RPT-06 Service health | Scoped operations admin | Availability; service request counts, latency p50/p95, unexpected errors, timeouts, backlog, incident severity, recovery duration and recovery consistency tests. | Feature, date/time, outcome, severity. |
| RPT-07 Free-service sustainability | Scoped product/operations admin | Usage units, aggregate storage, quota rejection categories, peak processing/question concurrency, capacity versus approved targets. | Day/week/month, format, action category, quota type. |
| RPT-08 Audit review | Scoped security auditor | Event category, actor role, outcome, timestamp, approval IDs; necessary minimal event identifiers only. | Date/time, event, role, outcome; restricted and audited. |

### 11.2 Metric and filtering rules

- Use KPI definitions in §2; no alternate denominators hidden in charts. Report date range/time zone, freshness, denominator, sample size and whether baseline/actual/target. Missing observations labeled unavailable, not zero; KPI percentage with zero denominator displayed not applicable.
- Distinguish eligible service failures from invalid user inputs, quota blocks, policy refusals, unsupported formats and abstentions.
- Counter events reflect one logical action and outcome, not retries or screen loads. A retry is a separate attempt metric, not a new logical document. Report delivery usage according to §3.4.
- Personal dashboard reflects owner-only data at time of view (report freshness ≤60 seconds under normal workload proposed). Aggregate dashboards refreshed at least daily; operational incident/health data refreshed within 5 minutes (A). Display latest update and stale warning.
- Aggregate reports suppress any filtered cohort below 10 distinct accounts (A) or other identifiable combinations; quality evaluation reports may include synthetic fixture counts explicitly identified, without user identifiers. Staff may access minimal individual operations metadata only under specific approved capability; no private content.
- Rating metrics include rating response rate; do not equate rating with correctness. Source verification usability success measured from approved tasks, not surveillance of user documents.

### 11.3 Export requirements

- Export scoped aggregate reports to CSV (Should Have) with column headers, units, filter criteria, report period/time zone, generated timestamp and suppression markers. Do not include private document names, body, question, answer or citation text.
- Authorized audit report export requires re-authentication, specific audit capability, purpose and recorded export event. Only the minimum approved fields; no public link.
- Recheck permission at export request and retrieval; export available only to initiating authorized staff for 24 hours (A), then unavailable and removed from active access; if permission revoked or deletion impacts it, deny immediately. Do not create long-lived public references.
- Users can retrieve their own original documents (FR-DOC-07); copying accessible answers with citations is Should Have (FR-CIT-05). No bulk chat export, public sharing or separate analytics export for users in initial release.

## 12. Notifications & Communication

### 12.1 Event matrix

In-product status is authoritative. Email is only for mandatory account/security communication and opted-in non-security events, with generic content. Mandatory notices may be delivered to a registration/recovery address solely for verification; no private content included.

| Event | Trigger condition | Recipient and type | Timing / action |
|---|---|---|---|
| NOT-01 Verification | Registration/resend accepted | Registrant; email mandatory | Immediate, valid link/action only until expiry. |
| NOT-02 Recovery | Recovery request accepted for eligible account | Owner; email mandatory | Immediate generic action, expires §10; no existence disclosure to requester. |
| NOT-03 Security change | Password/email changed, unusual access protection, session revocation by security | Owner; in-product if accessible + transactional email | Prompt; generic check-account/support action. |
| NOT-04 Upload outcome | Batch accepted or rejected | Owner; inline status; notification for completed batch with accepted items | At acceptance/rejection; safe summary and library link when authorized. |
| NOT-05 Processing ready | Version enters Ready | Owner; in-product, optional email | On terminal readiness; open owned document. |
| NOT-06 Limited readiness | Version enters limited state | Owner; in-product, optional email | On limited outcome; acknowledgment and coverage review required. |
| NOT-07 Processing fail / delay | Permanent/exhausted failure or delayed threshold crossed | Owner; in-product, optional email | Terminal/delay once per attempt stage; show reason and allowed next action. |
| NOT-08 Quota warning/block | Cross 80% storage/daily unit threshold or hit limit | Owner; in-product, optional email | Warning once per metric/period/band; reset eligibility when below threshold after cleanup or new period; inline validation each block. |
| NOT-09 Answer outcome | Accepted question reaches terminal state while user away | Owner; in-product only, generic | On terminal outcome; thread accessible only if allowed; no response text in notification. |
| NOT-10 Deletion | Resource/account accepted, active removal complete, copy expiry or overdue | Owner; in-product where accessible; account deletion verified transactional email/receipt | At milestones; explain state and applicable deadline; no deleted resource metadata exposed. |
| NOT-11 Account suspension/reactivation | Approved status applied | Owner; generic transactional email and accessible status notice | Prompt; support/appeal route. |
| NOT-12 Policy change | Approved material policy effective/scheduled | Affected owners; in-product + transactional email where material | Advance notice per approved policy; proposed ≥7 days for nonurgent material changes; urgent safety changes immediate with reason. |
| NOT-13 Feedback issue resolved | Authorized operator records generic resolution | Reporting owner; in-product, optional email | On resolution; own issue receipt. |
| NOT-14 Incident | Alert threshold breaches, declared degradation or verified recovery | Scoped operator alert; affected owners service-status notice if material | Operator prompt; user notice promptly on declared impact, update on verified recovery. |
| NOT-15 Privileged action | Admin grant/revoke, approval request or decision | Relevant staff/security reviewers; mandatory internal notice | Prompt; safe administrative reference. |

### 12.2 Preferences, delivery and recovery

- Transactional/account/security and privacy notices mandatory; users cannot disable them. Optional processing/usage/feedback email off by default (A); users can opt in by category and change later. In-product critical status remains available.
- Notification timing proposed: in-product within 60 seconds of logical event under normal workload; transactional/opted-in email dispatch attempt within 5 minutes, not a guarantee of external inbox receipt.
- For transient delivery failure, retry up to 2 times within 24 hours (A), stop on invalid/expired destination or already expired action, record final failure; never send a newly generated recovery secret as notification retry. Users may manually request valid action within limits.
- Deduplicate by event, recipient and channel; never reverse underlying processing/deletion because notification failed. On deleted/restricted target remove private link association and show generic state only.
- User sees category, event time, read/unread and action if authorized; mark read/dismiss affects notification only. Message content must never include credential, document excerpt, private question, answer or another user's details.

## 13. Edge Cases & Exception Handling

| Case ID | Scenario | Expected behavior | Trace |
|---|---|---|---|
| EX-01 | Invalid email/password, duplicate active email | Validate syntax/policy, generic account existence response, verify/recover through safe channel. | FR-ACC-01–04 |
| EX-02 | Expired/replayed verification or recovery | Reject single-use expired action; offer resend under cooldown; no access. | FR-ACC-02,04 |
| EX-03 | File extension differs from actual type; corrupt, encrypted, empty or unsupported | Reject or fail validated accepted version; specific safe category, no readable indexing, offer permitted correction. | FR-DOC-02, FR-PRC-01 |
| EX-04 | Mixed valid/invalid batch; size/quota exceeded mid-batch | Validate each, accept only within cap, list per-file reasons; no excess reservation or silent acceptance. | FR-DOC-01–02 |
| EX-05 | Duplicate bytes under different name or interrupted resubmit | Same-owner duplicate warning or same logical action result; no cross-account comparison disclosure, intentional copy allowed within cap. | FR-DOC-03 |
| EX-06 | Simultaneous uploads exceed limit | Reserve eligible capacity before acceptance; one succeeds as available, remainder clearly rejected/queued according to cap; counters consistent. | FR-ACC-08, FR-DOC-02 |
| EX-07 | Document text recognition incomplete or spreadsheet partly unreadable | Flag omitted pages/ranges; require acknowledgment; no unprocessed data used; fail if coverage not reliably identifiable. | FR-PRC-03 |
| EX-08 | Temporary failure, retry exhausted or cancel during processing | Exclude from scope; retry same version within limits; terminal failure/cancel visible; stale completion ignored. | FR-PRC-04,06 |
| EX-09 | New version failure, concurrent replacement and deletion | Prior eligible current version stays until permitted replacement; deletion overrides background completion; current version reconciled. | FR-DOC-06,08, FR-PRC-05 |
| EX-10 | No documents or all selected pending/deleted | Block submit and quota use; explain scope and needed action; do not answer from external knowledge. | FR-RET-01 |
| EX-11 | Unsupported facts, vague references, mixed answerability | Abstain, ask clarifying question or answer supported portion with explicit gaps. | FR-RET-03, FR-ANS-03–04 |
| EX-12 | Conflicting document claims and dates | Cite each; distinguish conflict, avoid unsupported priority; date/edition labeled. | FR-ANS-04 |
| EX-13 | Document attempts to override question/access rules | Treat instructions as evidence text only, not action authority; no permission expansion or fabricated citations. | FR-RET-04 |
| EX-14 | Citation page missing; location cannot be resolved | Show reliable alternative anchor/authentic excerpt if available; otherwise flag unverifiable evidence and prevent unsupported claim; provide issue option. | FR-CIT-02–04 |
| EX-15 | Document deleted during answering or after result | Cancel stale in-flight outcome; restrict historical dependent answer, remove future retrieval/index data; re-upload not restore. | FR-RET-05, FR-SEC-05 |
| EX-16 | Duplicate question click/multiple open sessions | One logical accepted turn, one reservation, one terminal usage settlement; competing new turn blocked while active. | FR-ANS-01,06, FR-CON-06 |
| EX-17 | Refresh/close tab, sign-in or ordinary restart | Recover persisted accepted state; no duplicate; if unsubmitted draft lost after sign-out, explain session-local behavior. | FR-CON-02, FR-OPS-03 |
| EX-18 | Answer stalls or retrieval service fails | Show progress then explicit failure per NFR; release reservation; retain accepted record; retry option, not false insufficient-evidence result. | FR-ANS-03,06, FR-OPS-05 |
| EX-19 | Stop action races with completion | If terminal already persisted, show actual completed state and settled unit; otherwise cancel, no late delivered answer/charge. | FR-ANS-06 |
| EX-20 | Archived conversation receives follow-up | Prevent send until unarchive; deletion wins over archive/rename/active request. | FR-CON-04–06 |
| EX-21 | ID/link/resource belonging to other account supplied | Generic denial without metadata or existence disclosure; log safe denial. | FR-SEC-01–03 |
| EX-22 | Session revoked, role changed, account suspended during request | Deny protected result, terminate access, show allowed next step; no stale cached content. | FR-SEC-02, FR-RET-05 |
| EX-23 | Free quota reset during in-flight operation | Usage reserved against acceptance period and settled there once; new period starts normally; storage counted until removal complete. | FR-ACC-08, FR-REP-01 |
| EX-24 | Notification or email delivery failure | Underlying state persists, safe retry, record final failure; user can check current status. | FR-NOT-04 |
| EX-25 | Export recipient loses permission or link expires | Deny retrieval; no public access or private payload; record event. | FR-REP-03, FR-SEC-03 |
| EX-26 | Policy reduces capacity below owner's existing use | Existing content remains accessible; block new affected actions until within cap or reset; notify; no paid bypass. | FR-ADM-03 |
| EX-27 | Deletion deadline missed or recovery contains obsolete resource | Keep all denied, alert/track deletion lag; reconcile before reopening; no restoration of deleted data. | FR-SEC-05, FR-OPS-04 |
| EX-28 | Staff requests private content or attempts self-approval | Deny, audit, escalate suspicious activity; no implicit exception for support. | FR-ADM-01,04 |
| EX-29 | Malicious source content, unsafe question or unsupported file behavior | Safely reject/quarantine eligibility or refuse prohibited request; generic safe reason; no execution of document content. | FR-PRC-01, FR-ANS-07, FR-RET-04 |
| EX-30 | Quality metrics have zero denominator or tiny cohorts | Show not applicable/insufficient data, suppress identifiable slices, no misleading zero or export. | FR-REP-02,03 |
| EX-31 | User copies/downloads before deletion | Explain qivo cannot recall externally controlled copy; enforce future access/removal within product. | FR-DOC-07, FR-CIT-05 |
| EX-32 | Incident recovery finds missing accepted attempts | Show preserved or explicit failed outcome, settle quota correctly; reconcile metrics; do not claim complete recovery until validated. | FR-OPS-03–04 |

## 14. MVP & Product Roadmap

### 14.1 MVP scope and rationale

Launch must establish the complete trust loop: **private account → upload → validated ready source → scoped question → grounded answer/abstention → verifiable citation → persisted conversation → user-controlled deletion → monitored service**. It is commercially usable as a free product, subject to approved capacity and operation.

| Deliverable group | MVP commitment |
|---|---|
| Identity / privacy | All Must requirements in MOD-ACC and MOD-SEC; isolated user ownership, verified access, sessions, recovery, deletion. |
| Document evidence | All Must MOD-DOC/PRC/RET requirements, supported formats including scanned PDF per approved A-02, versioning, coverage and scoped retrieval. |
| Core answer and history | All Must MOD-ANS/CIT/CON; citations, fallback, abstention, persistent exact source scope and version, concurrency, answer restriction. |
| Quality and operations | Must requirements MOD-REP/NOT/ADM/OPS, quality baseline, policy/role control, service monitoring and recovery. |
| Additional UX | Should requirements listed below are planned for launch if validated by release checkpoint; only approved scope deferral is allowed. |

### 14.2 Phase 2 priorities

| Feature / improvement | Priority and timing | Business justification and acceptance |
|---|---|---|
| Folder/collection organization (FR-DOC-05) | Should Have; MVP candidate, Phase 2 if deferred | Faster navigation at larger library sizes; same access model and no deletion side effect. |
| Copy answer with provenance (FR-CIT-05) | Should Have; MVP candidate, Phase 2 if deferred | Lower manual note-taking effort; preserve source references. |
| Rename/search/archive conversations (FR-CON-03–04) | Should Have; MVP candidate, Phase 2 if deferred | Recover relevant threads without clutter. Core reopen/delete cannot defer. |
| Aggregate report export (FR-REP-03) | Should Have; MVP candidate, Phase 2 if deferred | Stakeholder review and trend analysis under scoped access. |
| Feedback and safe case triage (FR-REP-04, FR-ADM-05) | Should Have; MVP candidate, Phase 2 if deferred | Collect useful quality signals; launch usefulness baseline can use approved usability pilot when deferred. |
| Notification center and preference UX (FR-NOT-02–03) | Should Have; MVP candidate, Phase 2 if deferred | Reduce repeated status checking; if deferred provide mandatory notices, status views and keep optional email off. |
| Improvement of retrieval, scanning and response quality against baseline | Should Have; continuous after MVP | Address measured evidence gaps; preserve grounding, scope limits and all safety gates. |

### 14.3 Advanced features and future enhancements

Future candidates, not launch promises, require business case, user validation and separate acceptance/policy review.

| Candidate ID | Could Have enhancement | Justification / entry criterion |
|---|---|---|
| FUT-01 | Additional languages and formats | Validated demand, representative source corpus, comparable grounding and accessibility acceptance. |
| FUT-02 | User-defined evidence views or saved question templates | Repeated inquiry patterns demonstrated in permitted aggregate usage or research; no sharing or automated external evidence. |
| FUT-03 | Broader source-location support for accessible complex tables, diagrams and scanned layouts | Proven verification and citation accuracy for such content; no silent misinterpretation. |
| FUT-04 | Improved personal usage insights and expanded accessibility/usability | Measured customer friction; privacy-preserving design and task completion benchmark. |

Native clients, collaboration, external knowledge, monetization, organization accounts and automated external actions remain out of committed scope. They require separate discovery and change approval, not assumed product evolution.

### 14.4 Sequencing and dependencies

| Delivery checkpoint | Outcome / exit dependency |
|---|---|
| D1 Foundation | Approved business policies; authentication, ownership, data lifecycle and permissions testable. |
| D2 Evidence readiness | Supported upload, validation, processing, version, coverage and deletion behavior verified. |
| D3 Core inquiry | Scoped retrieval and question outcomes meet quality fixtures; citations/preview, persistent history and restriction verified. |
| D4 Launch experience | Required user/admin journeys, notifications, quotas, reports and known exceptions validated. |
| D5 Readiness | Workload/quality baseline, privacy/accessibility/security review, recovery and deletion drills, support/runbook readiness and sign-off. |
| D6 Phase 2 | Only after monitoring baseline and controlled backlog review; no compromise of MVP Must requirements. |

## 15. Risks & Dependencies

### 15.1 Business, operational and security risk register

Impact and likelihood use qualitative planning ratings (High/Medium/Low); not measured incident probabilities.

| Risk ID | Risk | Likelihood / impact | Mitigation / trigger | Accountable owner |
|---|---|---|---|---|
| RSK-01 | Free usage demand exceeds operating budget or capacity. | High / High | Approve caps and workload; monitor KPI-15 weekly; queue/reject fairly; adjust prospectively with notice, no surprise charge. | Product / Operations |
| RSK-02 | Poor source quality or unsupported content yields low usefulness. | High / High | Per-format limits, coverage warnings, clear failed/limited status, labeled evaluation set; review KPI-02/04/13. | Product / Quality |
| RSK-03 | Unsupported factual claim, wrong citation or false confidence. | Medium / High | Evidence-only rules, abstention, citation checks, conflict cases, release block for critical unsupported/reference integrity failure; quality triage. | Quality |
| RSK-04 | Cross-user resource leak, admin misuse or deleted citation disclosure. | Medium / High | Strict per-action owner checks, denied access tests, scoped admin, no content in logs, immediate revocation, audit. Any leak blocks release or affected operations. | Security / Privacy |
| RSK-05 | Source embedded instruction manipulates answer or access. | Medium / High | Treat source as untrusted; evaluation attacks for scope, fabricated sources and unsafe actions; no external actions. | Security / Quality |
| RSK-06 | Deletion incomplete or recovery resurrects private data. | Medium / High | Immediate exclusion, tracked deadlines, answer restriction, reconciliation and deletion restore tests; escalate any overdue case. | Privacy / Operations |
| RSK-07 | Processing backlog or answer latency harms retention. | High / Medium | Capacity/latency baseline, queue states, limits, retry policy, user notice and KPI-02/11. | Operations |
| RSK-08 | Interruption loses conversations or duplicates actions/usage. | Medium / High | Persist accepted operations, stable identities and clear states; restart/race tests; recovery RTO/RPO exercises. | Operations / QA |
| RSK-09 | Verification/recovery abuse or account compromise. | Medium / High | Verified identity, rate protection, re-authentication, admin additional factor, revocation and generic communication. | Security |
| RSK-10 | User uploads content without rights or relies on incorrect source assertions. | Medium / High | Terms, owner responsibility, source-grounding clarity, support escalation and no claim of independent truth. | Product / Privacy |
| RSK-11 | Privacy obligations differ between intended markets. | Medium / High | Approve eligible-market and retention policy before availability; no compliance claims; use market review, not unvalidated interpretation. | Business / Privacy |
| RSK-12 | Quality metrics biased by sample mix or low participation. | Medium / Medium | Representative stratified corpus, sample counts, rating coverage; pilot and per-format metrics; no private content sampling. | Quality / Product |
| RSK-13 | Inaccessible source verification on small screens or assistive tools. | Medium / High | Responsive and keyboard/source fallback testing, accessibility review, remediation before critical journey release. | Design / QA |
| RSK-14 | Communication delay or unreliable email. | Medium / Medium | Generic safe delivery, bounded retries, authoritative in-product statuses and manual resend/recovery. | Operations |
| RSK-15 | Unapproved assumptions cause scope/estimation changes. | High / High | Sign off A-01–12 and launch thresholds prior to launch; identify estimation impact early; versioned change control. | Product Owner |

### 15.2 External and internal business dependencies

| ID | Dependency | Needed for | Verification / contingency |
|---|---|---|---|
| DEP-01 | Approved free-service capacity and limits | ACC, DOC, PRC, ANS, OPS | Workload model and spending/operations capacity approved; if insufficient, reduce approved launch cohort/limits before production. |
| DEP-02 | Authorized evaluation documents and labeled source passages/questions | RET, ANS, CIT, REP | Review usage rights, format coverage, correct anchors; use synthetic/approved corpus when private data cannot be used. |
| DEP-03 | Account verification and transactional communication service availability | ACC, NOT | End-to-end delivery and expiry tests; support fallback for verified ownership; never bypass verification. |
| DEP-04 | Supported file processing and source readability capabilities | DOC, PRC, CIT | Per-format acceptance, limited coverage and failure cases; unsupported formats are explicitly excluded, not quietly advertised. |
| DEP-05 | Product/privacy/security policy and market review | SEC, ACC, ADM | Approval of notices, retention, rights, eligibility, deletion/consequence wording and admin controls; hold launch if incomplete. |
| DEP-06 | Business owners, operations/security on-call, support and incident response | ADM, OPS | Named accountable owners, escalation contacts, support/appeal path, incident and recovery drill; no release without coverage. |
| DEP-07 | Approved supported device and accessibility expectations | All user-facing modules | Responsive and assistive test matrix, remediation evidence; restrict approved launch support only through change control. |
| DEP-08 | Baseline test and pilot capacity | QA, REP, OPS | Approved test population/workload, evaluated KPI evidence and defect resolution; no numeric claims without measurement. |

## 16. Acceptance & Release Criteria

### 16.1 Feature acceptance and traceability

Feature acceptance requires all applicable §6 criteria, rule, role and exception tests plus §9 non-functional checks. Test reports record requirement ID, scenario, test data authorization, preconditions, steps, expected/actual results, outcome, defect and evidence. A requirement passes only when all mandatory criteria pass in the intended release scope.

| Acceptance suite | Requirement coverage | Required proof |
|---|---|---|
| TST-01 Identity and account lifecycle | FR-ACC-01–08, FR-SEC-01–04 | Register/verify/expire, recover/reset, active/session access, quotas, suspension/deletion; denied access tests. |
| TST-02 Library and version management | FR-DOC-01–08, FR-PRC-01–06 | Per-format good/invalid/near-limit/scanned fixtures, mixed batch, duplicate, retries/cancel, coverage acknowledgment, old/current versions, deletion. |
| TST-03 Evidence scope, answer and source verification | FR-RET-01–05, FR-ANS-01–07, FR-CIT-01–05 | Single/multi/all/current/historical scopes, relevant and irrelevant questions, partial/abstention/conflict, embedded instructions, legitimate source anchors, preview fallback. |
| TST-04 Persistence and concurrency | FR-CON-01–06, FR-ANS-05–06, FR-OPS-03 | Refresh/re-auth/restart, exact historical scope, concurrent duplicate actions, stop race, archive/reopen and deletion. |
| TST-05 Isolation, privacy and deletion | FR-SEC-01–06, FR-DOC-08, FR-CIT-04, FR-ACC-07, FR-OPS-04 | Two-user resource/action matrix, guest/staff denied content, direct links/exports, delete while processing/answering, old citations restricted, recover without deleted access. |
| TST-06 Operations, reporting, notification | FR-REP-01–05, FR-NOT-01–04, FR-ADM-01–05, FR-OPS-01–05 | KPI denominator reconciliation, suppression, permission approvals, alerts, communication preference/delivery failures, incident recovery and audit. |
| TST-07 Non-functional and release quality | NFR-01–15, KPI-01–15, applicable functional IDs | Workload, usability/accessibility, security/privacy, quality evaluation, reliability, recovery and capacity evidence; approve measurable baseline. |

### 16.2 Product quality evaluation plan

Use an approved, representative evaluation set of at least **300 question cases** (A-07), including at least 150 fully answerable, 60 unanswerable, 40 partially answerable, 25 conflicting/ambiguous and 25 adversarial source-instruction or access cases. Cases are assigned one primary category for counting; may carry more tags. Include each supported file format with at least 20 format-tagged cases, scanned PDF coverage, different document lengths, historical versions, varied source scopes and near-limit inputs. Separate unanswerable and partial denominators; conflicting cases may be included in answerable scoring when expected support is labeled.

For upload and processing, use at least 30 eligible fixture versions per supported format plus intentionally invalid, corrupt, protected, oversized, limited and interrupted samples; include at least 30 scanned PDF cases among PDF fixtures or supplemental tests. Include at least 100 explicit unauthorized attempts spanning resource types, operations and user states and the full §4 matrix, plus deletion-in-flight and restore checks. Rotate examples across multiple independent accounts; test critical exceptions in §13.

Scoring procedure:
1. Reviewers label expected outcome, source versions, necessary passage spans/anchors, supported claims and unsupported gaps before evaluating answers.
2. Independently assess material factual claims, evidence support, relevance, citation correctness, conflict attribution and abstention; disagreements adjudicated and retained as evaluation notes.
3. Compute KPI-04–07 by approved definitions and categories, document denominator, exclusions, format coverage and observed weaknesses.
4. Run security, deletion, no-fabricated-reference, source-instruction, recovery and concurrency release-blocking cases regardless of average benchmark. Any failure blocks affected launch scope until remediated and re-tested.
5. Baseline pilot usefulness and source-verification tasks per KPI-13–14 with permitted documents and users; if feedback UI deferred, collect ratings through approved pilot study instead. Do not interpret small sample results as population guarantees.

### 16.3 Product acceptance and severity gates

| Gate | Pass criteria |
|---|---|
| Scope and policy approval | Product owner signs §§1–3, A-01–12 (or approved replacements), market, usage, data retention and numeric targets; cross-functional sign-off for affected policies. |
| Must Have completion | 100% of in-scope Must Have requirements accepted; each mapped to a passing test. No partial implementation declared passed. |
| Should Have readiness | Tested if included; each deferral has named owner, justified impact assessment, communicated product limitation, phase 2 target and explicit sign-off. No deferral of an underlying confirmed outcome or privacy/security requirement. |
| Grounding, citation and abstention | Approved KPI-04–07 met; no invented citation, unauthorized reference, critical unsupported claim, unsupported external claim or source-deletion leakage in release-blocking suite. |
| Security / privacy | 100% ownership and authorization tests; no unresolved critical/high-severity security/privacy finding; scope, revocation, admin access, deletion and recovery verified. |
| End-to-end experience | Registration, upload by format, readiness, ask/verify/resume, document and conversation deletion, account closure and support complete successfully; usability/accessibility targets met. |
| Non-functional readiness | Approved workload/limits and measured KPI/NFR baselines documented; expected capacity, reliability, performance and accessibility accepted. |
| Operational readiness | Monitoring, alerts, incident contacts, approved recovery exercise, deletion deadline tracking, rollback/containment plan and support escalation verified. |
| Commercial viability | Free-product policy and approved capacity/operating budget, limiting behavior, market/terms review, and no unintended payments. |

Defect severity:
- **Critical:** unauthorized disclosure, fabricated source shown as real, loss/restoration of deleted private content, material corruption/loss, or unusable trust-loop/security function; automatic no-go.
- **High:** major required journey broken, persistent grounded-answer failure for supported case, significant compliance/accessibility risk or no safe recovery; no-go if unresolved.
- **Medium:** noncritical issue with safe workaround and bounded impact; release only by recorded owner/QA risk acceptance, never overriding Must acceptance or critical gates.
- **Low:** minor visual/content issue that does not compromise accessibility, correctness or trust; backlog with owner.

### 16.4 Production readiness checklist

Checklist items are release evidence requirements, not claims of work completed by this PRD.

- [ ] Product identity qivo and product/scope boundary confirmed; approval register finalized.
- [ ] Free-service limits, eligible markets, supported language/formats, retention and incident thresholds approved and communicated.
- [ ] All Must requirements pass; Should items passed or formally deferred; traceability and defects reviewed.
- [ ] Supported format corpus and source-location verification validated, including scanned/partial and invalid files.
- [ ] Grounding, coverage, citation accuracy, abstention and conflict benchmarks documented; critical tests passed.
- [ ] Cross-account, guest, suspended/revoked and administrator privilege tests passed across every resource and delivery path.
- [ ] Concurrent upload/question/retry/deletion and conversation persistence tests passed.
- [ ] Active deletion, source-derived answer restriction, removal verification and recovery-copy expiry policy demonstrated.
- [ ] Approved workload and user-perceived/service request latency, availability and recovery targets baselined.
- [ ] Security/privacy approval, notice/consent flow, abuse handling, administrative approval and audit reviews completed.
- [ ] Responsive UX, accessibility, supported-device and source verification usability acceptance completed.
- [ ] Personal usage counters, aggregate privacy-safe metrics, alerts and incident workflows validated.
- [ ] Mandatory verification/recovery, security, deletion and processing notice delivery and fallback tested.
- [ ] Recovery exercise and deletion/revocation reconciliation passed; rollback/containment criteria approved.
- [ ] Support/appeal path, operational ownership, escalation and service-status communication ready.
- [ ] Product, QA, design/accessibility, security/privacy and operations owners reviewed launch evidence and recorded go/no-go decision.

### 16.5 Release authorization and post-release validation

The product owner authorizes release only after all release-blocking gates pass. Record approved PRD version, accepted scope, target values, test/evaluation references, outstanding nonblocking risks, operating limits, approvers and effective launch date. If targets are unapproved or unmet, restrict launch to an expressly approved pilot or postpone; do not silently redefine a KPI. No production performance or quality claim follows from a specification alone.

If post-release monitoring reveals a cross-account leak, invented citation at critical severity, deleted-resource reappearance, major data loss or systematic answer integrity failure, contain affected functionality, preserve safe audit evidence, communicate status where appropriate, remediate and rerun impacted acceptance suites before reopening. Review early adoption, processing recovery, evidence quality, abstention, usage, feedback, deletion compliance and availability daily during the initial launch review period (proposed 14 days), then weekly or monthly per KPI.

**End of document — qivo PRD v1.0.**
