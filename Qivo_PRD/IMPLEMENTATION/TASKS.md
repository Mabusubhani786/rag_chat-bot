# Qivo chatbot implementation tasks

This checklist follows the [approved requirements](../REQUIREMENTS_REVIEW.md), [module plan](PLAN.md) and [traceability ledger](TRACEABILITY.md). Route paths are relative to `/api/v1`. The [v4 manifest](../../backend/app/migrations/schema_v4.json) supplies physical columns and indexes. Use the [schema document](SCHEMA.md) for ownership, provider boundaries and rollout commands.

## Existing foundations

- [x] TablesDB migration runner with offline preview and additive apply/check, the 14-table `--chatbot` selection and independent `--control` selection.
- [x] FastAPI liveness, Swagger UI and a repeatable [OpenAPI export](../../backend/openapi.json).
- [x] Private Qwen3 answer-draft and 384-dimensional BGE embedding adapters with mock HTTP tests.

## Done criteria for each module

- [ ] Apply and check the module's schema in staging. Verify owner-qualified reads, permitted writes and transaction/replay behavior for the actual query shapes.
- [ ] For each route, define typed request, response and error models, assign a stable operation ID, and document security, status and retry behavior.
- [ ] Run focused tests and regenerate and check OpenAPI for route changes. Keep approved requirement IDs in traceability.

<a id="t01"></a>

## T01 — Verify the backend foundation

**Dependencies** — Existing provider checks and migration runner.

**Required schema** — Application `account` and `account_jwt_auth`. Independent `control_record`, including the target restriction and replay watermark.

**Required API** — `GET /health/live` is implemented. Use provider checks and migration commands for staging verification.

- [ ] Apply/check the account and control scopes in the intended staging projects. Verify runtime read/write scopes, independent control credentials, and empty application table grants apart from intended recipient row access.
- [ ] Prove TablesDB transactional admission and revision conflicts using synthetic rows. Simulate a lost commit response and confirm that rechecking by operation key resolves the original action.
- [ ] Verify Appwrite Auth session binding and revocation, Cloudinary private access, and Python SMTP delivery with approved test accounts. When control state is unavailable, private resource access must fail closed.

<a id="t02"></a>

## T02 — Build account and session flows

**Dependencies** — T01. Use the shared private gate from T03 for session-backed actions before enabling them.

**Required schema** — `account` for pending/active state, verification and consent. `account_jwt_auth` for Appwrite session ID, original `session_started_at`, JWT issue/expiry, activity and revocation. `work_item` for the purpose-bound `verifier_digest`, expiry, `consumed_at` and mail delivery. `audit_event` for minimal auth and consent events.

**Required APIs** — `POST /accounts`, `POST /accounts/verify`, `POST /accounts/verification-requests`, `POST /accounts/activate`, `POST /sessions`, `GET /sessions/current`, `POST /sessions/refresh`, `DELETE /sessions/current`, `POST /recovery-requests`, `POST /credential-resets`.

- [x] Implement pending registration and Python SMTP activation email. Store the temporary password digest, require a replacement password, and prevent sign-in while verification is pending.
- [x] Implement Appwrite JWT issue, validation and refresh, plus sign-out and targeted session revocation.
- [ ] Verify 24-hour temporary password expiry, seven-day pending expiry, resend enforcement and session lifetimes against the live providers.
- [ ] Return generic signup and recovery results. Verify a 30-minute reset action and revoke older sessions after a successful reset. Cover concurrent requests, replay and failed mail delivery.

<a id="t03"></a>

## T03 — Enforce ownership and build account controls

**Dependencies** — T01 and T02's account/session model.

**Required schema** — `account` for profile, verified email and current notice. `account_jwt_auth` for session activity and reauthentication. `work_item` for verified email change, `quota_bucket` for usage, `audit_event` for safe security events, and independent `control_record` for restrictions.

**Required APIs** — `GET /me`, `PATCH /me`, `POST /me/email-change-requests`, `POST /me/email-change-confirmations`, `POST /me/credential-changes`, `POST /me/consents`, `GET /me/usage`, `GET /me/sessions`, `DELETE /me/sessions/{id}`, `POST /me/session-revocations`. T09 owns `DELETE /me`.

- [ ] Add a typed FastAPI dependency that validates the current Appwrite session, Qivo account state and consent, and independent restriction state. Derive the immutable owner ID server-side. Use the same gate for private reads, writes and delivery.
- [ ] Add profile, consent, usage and session operations. Verify a new email before replacing the current address and require reauthentication within five minutes for sensitive changes.
- [ ] Prove with two independent accounts that owner rules and fair-use limits are equal. Verify denial for foreign IDs, revoked sessions and unavailable privacy decisions.

### Account checkpoint

- [ ] Verify signup through sign-in, recovery, profile and session revocation. Test that the private gate rejects the other account, blocked sessions and missing consent.

<a id="t04"></a>

## T04 — Accept private uploads and list the library

**Dependencies** — T03 and private Cloudinary verification from T01.

**Required schema** — `work_item` for upload intents and processing work, `quota_bucket` for reservations, `document` for logical sources, and `document_version` for checksums, file size and private Cloudinary references in `version_info`.

**Required APIs** — `POST /upload-intents`, `PUT /upload-intents/{id}/content`, `POST /upload-intents/{id}/complete`, `DELETE /upload-intents/{id}`, `GET /documents`, `GET /documents/{doc}`, `GET /documents/{doc}/versions`, `GET /versions/{v}`.

- [ ] Bound streaming input and validate the file signature, actual format and size. Enforce 25 MB per file, 10 files per submission, 1 GB and 100 retained versions per account, and 25 accepted uploads per UTC day. Store originals privately.
- [ ] Commit one accepted version, quota and processing job per operation key. Handle interrupted uploads and duplicate completion. Permit cancellation of an owned incomplete upload and reconcile staging cleanup.
- [ ] Return owner-bound library and version pages with processing status and safe metadata. Test malformed, unsupported, duplicate and near-limit files, foreign IDs and concurrent quota reservations.

<a id="t05"></a>

## T05 — Process documents and publish a verified vector generation

**Dependencies** — T04 and a staged VectorsDB collection and BGE encoder.

**Required schema** — `document` for the current version pointer, `document_version` for coverage and eligible/acknowledged generations, `evidence_passage` for canonical text and locators, `work_item` for leases and fences, and `quota_bucket` for processing capacity. Private VectorsDB stores 384-dimensional embeddings with `chunk_id`, `owner_id` and exact-generation `scope_key`.

**Required APIs** — `POST /versions/{v}/acknowledge`, `POST /versions/{v}/retry`, `POST /versions/{v}/cancel`. T04 owns the reads that expose state and coverage.

- [ ] Enable PDF and scanned PDF, DOCX, TXT, Markdown, PPTX, XLSX and CSV when each parser passes its fixtures. Scan, parse and OCR in isolation. Chunk at logical boundaries with tokenizer limits, bounded overlap and real page, line, slide or sheet locators.
- [ ] Upsert vectors under deterministic chunk IDs for a staged generation. Verify dimensions, count and canonical references, then publish only under a current worker fence. Keep the previously eligible version available when a replacement is pending or fails.
- [ ] Expose limited coverage before owner acknowledgment. Verify retry and cancellation, three active processing attempts per account, missing or partial vector writes, stale leases and cross-owner access.

### Ingestion checkpoint

- [ ] Verify an owned upload becomes eligible only after complete indexing and any required coverage acknowledgment. Confirm partial, cancelled and foreign versions cannot supply evidence.

<a id="t06"></a>

## T06 — Accept questions and restore chat history

**Dependencies** — T03 and T05.

**Required schema** — `conversation`, `question_turn`, `question_attempt` and `answer_source`. Use `document` and `document_version` to resolve the selected source and `work_item` and `quota_bucket` for admission and settlement.

**Required APIs** — `GET /conversations`, `POST /conversations`, `GET /conversations/{c}`, `GET /conversations/{c}/turns`, `POST /conversations/{c}/turns`, `POST /scope-previews`, `GET /question-attempts/{a}`, `POST /question-attempts/{a}/stop`, `POST /turns/{t}/attempts`.

- [ ] Preview one selected eligible document and recheck it at acceptance. Pin exact version, generation and embedding revision in `scope_snapshot` and record the deployed policy revision in `policy_version_id`. For a question up to 4,000 characters, atomically assign the turn sequence and first attempt, enqueue work and reserve quota. Return stable IDs and pending status.
- [ ] Restore owner-bound ordered turns with authorized attempts and replies. A follow-up creates a turn. Regeneration creates an attempt under the same turn. A replay returns the original accepted operation.
- [ ] Verify one active answer and the 100-delivered-answer UTC-day quota per account. Stop fences late work and releases undelivered quota. Cover concurrent acceptance, revoked access and restricted history payloads.

<a id="t07"></a>

## T07 — Retrieve evidence and publish grounded answers

**Dependencies** — T05 and T06, plus passing private embedding and generation smoke checks.

**Required schema** — Read `document_version`, `evidence_passage` and independent `control_record`. Publish to `question_attempt` and `answer_source`, and settle `work_item` and `quota_bucket`. Search the VectorsDB collection for the pinned embedding revision.

**Required API integration** — T06 owns `GET /question-attempts/{a}`. T08 owns `GET /answers/{ans}` and `GET /answers/{ans}/citations/{cit}`. Model endpoints remain private worker dependencies.

- [ ] Embed questions with the pinned BGE revision and query prefix. Apply both owner and exact scope filters and resolve bounded candidates to canonical passages. Use accessible history to resolve references.
- [ ] Generate a structured claim draft with private Qwen3, validate material claims and exact citations, recheck source eligibility, then commit the result and settle quota under the active attempt fence.
- [ ] Verify grounded, partial, conflicting and insufficient-evidence outcomes. Test invented citations and document instructions, cross-owner or stale generation hits, failure, policy refusal and cancellation. A technical failure must remain distinguishable from abstention.

<a id="t08"></a>

## T08 — Deliver answers, citations and private files

**Dependencies** — T03–T07.

**Required schema** — Resolve `conversation`, `question_turn`, `question_attempt` and `answer_source` to the exact `document`, `document_version` and `evidence_passage`. Recheck `control_record` and use protected Cloudinary assets for bytes.

**Required APIs** — `GET /answers/{ans}`, `GET /answers/{ans}/citations/{cit}`, `GET /versions/{v}/original`, `GET /versions/{v}/preview`.

- [ ] Return an eligible answer and resolve each citation with the exact version and real locator. Offer the supported excerpt fallback if a safe preview is unavailable.
- [ ] Reauthorize protected delivery before returning text or bytes. Verify revoked sessions, foreign IDs, source replacement, and deletion during a read or download. Use a safe tombstone for restricted historical replies.

<a id="t12"></a>

## T12 — Persist notifications and explicit read state

**Dependencies** — T03, T05 and T07 terminal transitions.

**Required schema** — `notification` for unique owner/event entries, `read_at` and expiry. `notification_signal` for recipient-only revisions. `work_item` for durable delivery and replay.

**Required APIs** — `GET /notifications`, `PATCH /notifications/{id}`.

- [ ] Deduplicate document and terminal answer notices. Return owner-bound items and total unread count using the same visibility and expiry filters.
- [ ] Accept `{"read": true}`, save the first `read_at` under a guarded owner write, and publish a recipient-only Realtime revision after commit. Refetch saved data on reconnect and recover missed hints through polling.
- [ ] Verify that opening or refreshing the inbox preserves unread state, acknowledgment persists across devices, and retries preserve `read_at`. Exercise foreign/expired IDs, revoked sessions, cursor reuse, independently authorized targets and client state clearance on sign-out.

### Chat checkpoint

- [ ] Ask about an eligible source, verify a citation, reopen ordered history and explicitly mark the terminal notice read. Repeat with a second account and verify isolation for messages, files, counts and Realtime.

<a id="t09"></a>

## T09 — Restrict and purge private data

**Dependencies** — T01 and T03, plus the modules that create each affected resource.

**Required schema** — Independent `control_record` for restrictions, `work_item` for cleanup and receipts, and `audit_event` for minimal retention records. Reconcile affected rows in `account`, `account_jwt_auth`, `quota_bucket`, `document`, `document_version`, `evidence_passage`, `conversation`, `question_turn`, `question_attempt`, `answer_source`, `notification` and `notification_signal`. Purge affected Cloudinary assets and VectorsDB records.

**Required APIs** — `DELETE /me`, `DELETE /documents/{doc}`, `DELETE /versions/{v}`, `DELETE /conversations/{c}`, `GET /deletion-requests/{id}`, `POST /privacy-requests`, `POST /privacy-requests/status`.

- [ ] Authorize ownership, require recent reauthentication and confirmation for account deletion, and commit the independent restriction before returning an opaque receipt. Fence in-flight work and withhold dependent answers immediately.
- [ ] Restrict status reads to the authorized owner or verified receipt holder for a revoked account. Return minimal progress. Verify that an opaque ID alone confers no access.
- [ ] Retry purge safely and verify active cleanup within 24 hours, recoverable-copy expiry within 30 days, and 365-day minimal audit retention. Test deletion during indexing, inference, download and history retrieval.

<a id="t10"></a>

## T10 — Prove restart and restore safety

**Dependencies** — T01 and the durable work and deletion slices.

**Required schema** — Restore the affected TablesDB tables. Reconcile `work_item`, `quota_bucket`, the independent `control_record` watermark and eligible chunk generations before rebuilding any derived vector records.

**Required API verification** — Exercise T04 version/status, T06 attempt/history, T09 deletion status and T12 notification reads after recovery. Run recovery through operational commands and workers.

- [ ] Recover accepted operations by stable keys. Reclaim expired leases with a new fence and reconcile reservations and uncertain provider outcomes without duplicating charges or results.
- [ ] Restore in isolation and verify current independent restrictions before opening private routes. Test deletion against an older backup and prove four-hour recovery and at most 15 minutes of exceptional acknowledged-data loss.

<a id="t11"></a>

## T11 — Validate release and Swagger completeness

**Dependencies** — T01–T10 and T12.

**Required schema** — Verify all 14 application tables, independent `control_record`, and the private VectorsDB collection. Confirm provider connections and permission behavior in staging.

**Required API verification** — Exercise the [full route inventory](PLAN.md#module-schema-and-api-inventory), inspect Swagger at `/docs` and compare the tracked export with FastAPI's generated OpenAPI.

- [ ] Run signup → verify → upload → ready → ask → cite → reopen history → mark read → delete under two equal accounts. Verify isolation for protected reads, writes, counts, Realtime and downloads.
- [ ] Record evidence against the PRD acceptance targets for formats, latency, grounding, citations, accessibility, recovery and privacy. Attach results through the [traceability ledger](TRACEABILITY.md).
- [ ] From `backend`, run `uv run --locked pytest`, `uv run --locked ruff check app tests`, `uv run --locked mypy app`, `uv run --locked python -m app.export_openapi` and `uv run --locked python -m app.export_openapi --check`. Verify that implemented paths, models and security declarations match the exported contract.
