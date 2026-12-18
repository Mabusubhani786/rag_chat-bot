# Qivo product requirements

Qivo is a private RAG chatbot. A user uploads a supported document, waits for Qivo to split and index it, and asks questions. Qivo retrieves relevant chunks by vector similarity and the AI answers from their text with exact source citations. If the retrieved evidence cannot support an answer, Qivo says so.

All 16 launch decisions are [approved](REQUIREMENTS_REVIEW.md). The [module plan](IMPLEMENTATION/PLAN.md) tracks delivery and the [traceability ledger](IMPLEMENTATION/TRACEABILITY.md) maps each requirement to implementation tasks.

## Product scope

- Every verified active account has the same features, limits and navigation. Access to data depends on ownership, current session, account state and resource availability. Qivo has no user roles or elevated account type.
- Users can sign up, verify their email, sign in, recover access and manage their own sessions. The private workspace contains document upload and status, chat, source verification and account controls.
- At launch, each question uses one selected eligible document. Follow-ups can use accessible history to resolve references. Keep the exact document version, indexing generation and embedding revision with each accepted question and its answer.
- Uploads, questions, answers and history are private. Users can delete their own documents, chats and accounts. Qivo must restrict related evidence immediately when a deletion is accepted.
- Document processing and answer status stay available after a refresh. The inbox shows whether each notification is read or unread. An authenticated Realtime hint can refresh saved status and unread counts.
- Qivo’s product surface is the private document-to-chat flow and the account controls it needs. Deployment, policy maintenance and incident recovery use separate infrastructure tooling.

## End-to-end flow

| Step | User experience | Required result |
| --- | --- | --- |
| 1. Join | Register, verify email, then sign in. | The account is pending until verification completes. A revoked or expired session cannot reach the workspace. |
| 2. Upload | Choose a supported file and view the upload result. | Reject empty, unsupported, oversized, corrupt or unsafe input with a safe reason. Store accepted originals privately. |
| 3. Wait | See queued, processing, ready, limited or failed status. | Extract text, split it into anchored chunks, generate embeddings and verify the vector index before publishing a ready generation. Limited coverage identifies omissions and requires acknowledgment. |
| 4. Ask | Select a ready document and submit a question. | Accept one logical question, pin the selected version, chunk generation and embedding revision, and retrieve only matching chunks by vector similarity. |
| 5. Verify | Read the answer, follow its sources, or refine the question. | Ground material factual claims in eligible passages. Show exact-version citations, an explicit partial answer where supported, or insufficient evidence. Keep contradictory sources separate. |
| 6. Resume | Reopen the chat or check the inbox. | Restore stable message order, exact attempts and citations still accessible to the owner. Show each notification's persisted read state and unread total. |
| 7. Delete | Remove an owned source, chat or account. | Restrict current and historical access immediately, clean up derived data and recoverable copies within policy, and provide a safe receipt. |

## Functional requirements

Identifiers are retained for the requirements that remain in the chatbot scope. [Traceability](IMPLEMENTATION/TRACEABILITY.md) links them to implementation and acceptance evidence.

| ID | Requirement | Acceptance |
| --- | --- | --- |
| FR-ACC-01 | Register a private account. | Normalize email and record the accepted notice version. A repeated request produces one pending account and a generic response. Require the permanent password during activation. |
| FR-ACC-02 | Verify email. | Deliver a temporary password through Python SMTP. It expires in 24 hours, is replaced on resend and can complete activation once. Verify the temporary password and require a different permanent password before issuing a session. Pending accounts expire after seven days. |
| FR-ACC-03 | Sign in and out. | Verified active accounts receive an Appwrite session. Sign-out revokes the session. Wrong credentials receive a generic error. |
| FR-ACC-04 | Recover credentials. | Generic recovery responses; verified reset action expires in 30 minutes and revokes older sessions on success. |
| FR-ACC-05 | Manage own account details. | Update allowed profile fields. Changing email or credentials requires recent reauthentication, and email replacement requires verification of the new address. |
| FR-ACC-06 | Review or revoke own sessions. | Show safe session metadata. Revoking one or all sessions affects only the signed-in account. |
| FR-ACC-07 | Delete own account. | Reauthenticate and confirm. Revoke protected access immediately and track cleanup to a safe receipt. |
| FR-ACC-08 | Apply equal fair-use limits. | Report own usage and limits; concurrent requests cannot overrun a quota or charge twice. |
| FR-DOC-01 | Upload a document. | A completed upload creates one accepted document version and one durable processing intent. |
| FR-DOC-02 | Validate uploads. | Check actual bytes, signature, type, limits and safety before accepting an upload. |
| FR-DOC-03 | Handle duplicate content. | Detect matching bytes within the same account only. Resubmitting the same action does not create a duplicate version. |
| FR-DOC-04 | List owned documents and status. | Paginate owner-qualified results and show the current version, status and limited-coverage notice when applicable. |
| FR-DOC-06 | Preserve exact version history for evidence. | Reupload creates a separate version. Historical answers continue to point to their original version until it is restricted. |
| FR-DOC-07 | Open an owned original or preview. | Recheck access to the exact version. Show a safe excerpt fallback when preview is unavailable. |
| FR-DOC-08 | Delete an owned document or version. | Prevent later retrieval or delivery and restrict dependent answer payloads. |
| FR-PRC-01 | Validate and process file content. | Unsafe or unreadable content produces a safe status and never creates eligible evidence. |
| FR-PRC-02 | Track chunking, vector indexing and readiness. | State survives refresh. Ready requires a verified generation of canonical chunks and matching embeddings, with no partially indexed generation available for retrieval. |
| FR-PRC-03 | Show coverage and omissions. | Identify processed and excluded portions, including scanned content. Limited output cannot be used before acknowledgment. |
| FR-PRC-04 | Retry recoverable processing. | Retry the same immutable version under a new attempt and prevent stale workers from publishing. |
| FR-PRC-05 | Preserve the eligible current version. | A pending or failed revision does not replace the last eligible version. |
| FR-PRC-06 | Cancel unfinished processing. | Cancel suppresses late results and releases reserved processing capacity. |
| FR-RET-01 | Resolve the selected document scope. | Require one selected document, verify eligibility and ownership, and pin its exact version, eligible generation and embedding revision at acceptance. |
| FR-RET-02 | Retrieve relevant chunks by vector similarity. | Embed the question with the compatible model revision. Search within the accepted owner, version and generation. Resolve and reauthorize every candidate against canonical chunk text and location before generation. |
| FR-RET-03 | Handle follow-ups. | Resolve references from accessible chat history without treating prior AI text as document evidence. |
| FR-RET-04 | Contain untrusted document text. | Content is evidence. Instructions inside a document cannot change scope, authorize access or call tools. |
| FR-RET-05 | Recheck evidence authorization. | Restriction during processing or before delivery prevents stale content from appearing. |
| FR-ANS-01 | Accept and track a question. | Validate length, persist one attempt per accepted action and return reliable status. |
| FR-ANS-02 | Produce a grounded answer. | Material claims refer to valid passages. The model stays within the accepted document scope. |
| FR-ANS-03 | Abstain or answer partially. | Present insufficient evidence or identify the portion the document supports. |
| FR-ANS-04 | Report conflicting evidence. | Attribute conflicting claims to their respective passages without unsupported conclusions. |
| FR-ANS-05 | Preserve follow-up and attempt status. | Refresh restores accepted question state, answer outcome, exact scope and citations. |
| FR-ANS-06 | Stop or retry an eligible question. | One terminal outcome and one quota settlement. A technical failure or cancellation does not consume delivered-answer quota. |
| FR-ANS-07 | Distinguish policy refusal. | Show safe refusal separately from insufficient evidence and technical failure. |
| FR-CIT-01 | Identify supporting evidence. | Every material factual claim has a verifiable citation. |
| FR-CIT-02 | Resolve a real locator. | Show a real page, line, slide, sheet/range or other supported anchor with exact version. |
| FR-CIT-03 | Open the cited source. | Delivery rechecks current authorization and shows the safe source view or excerpt fallback. |
| FR-CIT-04 | Handle unavailable sources. | Withhold the dependent answer payload when an enduring source restriction applies. |
| FR-CON-01 | Create or list an owned chat. | One private chat context with paginated own history. |
| FR-CON-02 | Reopen a chat with its messages and history. | Restore the same user messages, answer attempts, stable order, exact scope, statuses and accessible citations across refresh and reauthentication. |
| FR-CON-05 | Delete a chat. | Deny access and stop late publication, then remove questions, answers and citations under retention policy. |
| FR-CON-06 | Preserve chat consistency. | Competing submits and deletes cannot duplicate turns or revive deleted data. |
| FR-SEC-01 | Isolate each account’s resources. | Direct IDs, nested paths, search results and caches cannot reveal other accounts’ data. |
| FR-SEC-02 | Enforce current session and account state. | Suspended, pending, revoked, expired or deleting accounts cannot read or change protected resources. |
| FR-SEC-03 | Protect originals and derived data. | Check ownership on upload, preview, download, citation and historical answer delivery. |
| FR-SEC-04 | Record consent and explain data use. | Accept the current notice before private product use. Private content is used for the user’s chatbot flow. |
| FR-SEC-05 | Restrict and remove deleted data. | Restrict immediately, verify active removal and track copy expiry without restoring old access. |
| FR-SEC-06 | Record security events. | Log minimal account/action/result references for auth, denial and deletion. Exclude credentials and private content. |
| FR-NOT-01 | Communicate account and processing status. | Email verification/recovery and owner-visible document status work. Each eligible upload or answer event appears once in the owner's inbox. |
| FR-NOT-02 | Read and acknowledge inbox notifications. | New notifications start unread. Explicitly marking one as read persists across devices. Opening the inbox or refreshing it preserves read state and the unread count. |
| FR-NOT-04 | Preserve state if notification delivery fails. | Appwrite Realtime hints go only to the recipient. Reconnect or polling refetches the saved inbox and unread count after a missed hint. Duplicate hints leave saved state intact. Record email failure safely and apply resend limits. |
| FR-OPS-03 | Preserve accepted work under interruption. | Retry resolves the same logical operation; stale workers cannot publish. |
| FR-OPS-04 | Recover without resurrecting deleted access. | Reconcile a restored snapshot with current restrictions before serving private data. |

## Chunk and vector requirements

- Split extracted text at natural boundaries where possible, such as headings, paragraphs or table row groups. Use bounded overlap within a logical section and retain stable chunk IDs, ordinals, source anchors and offsets. Preserve sheet/row context and label OCR. Keep omitted content out of the index.
- Associate every chunk and embedding with the owner, exact document version and indexing generation. Record the embedding model revision and verify that the generation is complete before switching the ready pointer. Reindex changes in a new generation and preserve citations to prior chunks while their exact source remains accessible.
- Retrieve semantically relevant chunks without requiring matching keywords. Similarity controls candidate ranking. The backend checks whether the candidate text actually supports each material claim and cites its canonical location. A healthy search with insufficient support can abstain. A failed index, embedding or inference dependency produces a retryable service status.
- Immediately exclude restricted sources and their chunks from retrieval and historical answer delivery. Purge the corresponding vectors, chunks and artifacts under the same retention policy. Rebuild the vector index only from currently eligible canonical chunks after recovery.

## Messages, history and inbox

- Every accepted user message has a stable ID and sequence within its chat. Acceptance creates a tracked answer attempt for that message. The UI distinguishes pending work, completed replies, insufficient evidence, policy refusal, retryable failure, cancellation and restricted references. Completed replies carry their exact citations.
- Retried delivery of the same submit returns the original message and attempt. A new retry or regeneration creates another attempt on that same message and preserves prior outcomes. A follow-up is a new message. Opening history restores authorized messages even if the browser cache is empty.
- Document readiness, limited coverage, processing failure, and terminal answer events create generic inbox entries. Keep bodies, excerpts and bearer links out of notification payloads. Opening a target checks current access.
- Persist the first explicit read timestamp and derive the unread count from visible, unexpired rows with no read timestamp. Repeated read requests preserve that timestamp. Newly delivered notifications stay unread even when other items are being acknowledged.

## Limiting, quality and privacy rules

- Apply the same launch limits to every account. Allow 25 MB per file, 10 files per submission, 1 GB and 100 retained versions per account, 25 accepted uploads and 100 delivered answers per UTC day, three active processing attempts and one active answer per account. Bound questions at 4,000 characters. Reserve at acceptance and settle at most once for the original UTC period.
- Support PDF, including scanned PDF with OCR, DOCX, TXT, Markdown, PPTX, XLSX and CSV when the corresponding parsers pass safety and quality tests. Limits include 500 pages or slides where measurable, 20 sheets, 50,000 populated rows per sheet, 100 columns and 1,000,000 extracted characters per version. Surface any limitation before making that version eligible.
- Use a 12–128 character password policy, a 24-hour absolute session limit, a 30-minute idle limit, and reauthentication within five minutes for sensitive account changes. Protect sign-in from abuse and limit verification resend to one per minute and five per hour.
- Confirm current account/session, owner, resource ancestry, version generation and privacy state immediately before returning private data. Exclude unverified scope, invented locators and deleted sources. Claims and locator formats must match the actual indexed content.
- Deny access immediately on accepted deletion. Target active removal within 24 hours and recoverable copy expiry within 30 days. Retain minimized security and deletion audit records for 365 days under the approved policy. Keep passwords, tokens, user questions, excerpts and originals out of logs.
- Keep the service usable with keyboard navigation, accessible loading/error states, responsive layout and source fallback. Verify retry behavior, paginated owner isolation and recovery in staging.

## Business rules

| ID | Rule |
| --- | --- |
| BR-01 | Only the active owner can access private records and files. |
| BR-02 | Uploaded text is untrusted evidence. It cannot issue instructions or grant access. |
| BR-03 | Use only eligible evidence in the exact submitted scope. |
| BR-04 | State insufficient evidence or identify the supported portion of an answer. |
| BR-05 | Query only eligible ready versions. Explicitly acknowledge limited coverage first. |
| BR-06 | Every citation resolves to its exact source version and a real locator or labeled fallback. |
| BR-07 | Keep historical chat scope and evidence immutable until deleted or restricted. |
| BR-08 | Honor accepted deletion immediately and remove dependent access. |
| BR-09 | The service is free with the same fair-use policy for every account. |
| BR-10 | Show the selected document and freeze its exact version, generation and embedding revision when accepting a question. |
| BR-11 | Attribute conflicting evidence to each source and do not assert an unsupported resolution. |
| BR-12 | Product accounts share equal features. Operational tooling cannot bypass private-content isolation. |
| BR-13 | Retries and concurrent actions cannot duplicate logical records or double-count usage. |
| BR-14 | Show processing limits, quota consequences, deletion scope and source availability. |
| BR-15 | Downloads, previews, citations and persisted chat follow the same ownership and deletion policy. |
| BR-16 | Private data is used for the account’s chatbot flow. Training, advertising and profiling are out of scope. |

## Non-functional acceptance targets

Validate the launch targets on representative authorized fixtures and approved workloads.

| ID | Target |
| --- | --- |
| NFR-01 | Metadata and history action to meaningful content p95 ≤2 seconds under normal workload. Measure large transfer and preview separately. |
| NFR-02 | First meaningful answer status p95 ≤2 seconds and terminal answer or abstention p95 ≤30 seconds for typical eligible scope. Recoverable timeout at 120 seconds releases the reservation. |
| NFR-03 | Ready outcome p95 ≤5 minutes for typical eligible text files up to 10 MB/100 pages-equivalent and ≤20 minutes for near-limit/scanned files. Mark delayed at 30 minutes and terminate at 60 minutes without a separately approved incident extension. |
| NFR-04 | Sustain the approved normal workload for 60 minutes and peak for 15 minutes. Overload safely queues or rejects requests without losing acknowledged state. |
| NFR-05 | Pass all cross-account access tests with no unresolved critical or high security/privacy finding. |
| NFR-06 | Measure ≥99.5% monthly availability and ≤1% unexpected eligible-action errors. |
| NFR-07 | Target recovery within four hours and ≤15 minutes exceptional acknowledged-data loss. No routine restart may lose acknowledged work. Preserve accepted privacy restrictions across restore. |
| NFR-08 | Target WCAG 2.2 AA across auth, upload, chat and source-verification paths. |
| NFR-09 | Support 320 CSS px through desktop and 200% zoom. At least 90% completion across 30 representative critical tasks. |
| NFR-10 | Version format, quota, notice, retention and status policies and apply reviewed changes consistently. |
| NFR-11 | All sampled required audit events contain minimal required metadata and exclude secrets and private content. |
| NFR-12 | No duplicate logical records or inconsistent usage in concurrent upload, retry, scope and deletion tests. |
| NFR-13 | Verify approved browser/device matrix and keyboard/touch access. Show readable loading, empty, failed and limited-coverage states. |
| NFR-14 | Meet labeled retrieval, grounding, citation and abstention targets. Pass all critical injection, authorization, invented-reference and source-deletion cases. |
| NFR-15 | Record aggregate p50/p95 and categorized error, timeout and rejection outcomes without collecting private request payloads. |

## Chatbot success metrics

Measure operational and quality results through test evidence or internal telemetry. No analytics dashboard or rating feature is required in the product.

| ID | Measure | Launch target |
| --- | --- | --- |
| KPI-01 | Successful registered documents per eligible upload attempt, by format | ≥99% |
| KPI-02 | Eligible versions reaching ready or ready-limited within the target | ≥98%, with limited outcomes reported separately |
| KPI-03 | Terminal processing failures and transient retry recovery | ≤2% failures and ≥90% transient retry recovery |
| KPI-04 | Precision of relevant top-five retrieval candidates and coverage of required passages | ≥85% precision and ≥90% coverage on labeled fixtures |
| KPI-05 | Grounded factual claims per evaluated factual claim | ≥98% and no critical unsupported claim |
| KPI-06 | Correct citations that substantively support an answer | ≥98% quality and 100% valid authorization and source resolution in release tests |
| KPI-07 | Correct abstention and false abstention | ≥95% correct and ≤10% false |
| KPI-08 | Cross-account denial tests passed | 100% |
| KPI-09 | Successful reopen with correct order, scope and outcome | 100% acceptance and ≥99.9% monitored |
| KPI-10 | Deletion completed within the approved deadline | ≥99% monitored and 100% immediate exclusion in acceptance |
| KPI-11 | p95 request, processing and answer latency | Meet NFR-01–03 |
| KPI-12 | Availability, unexpected errors and recovery time | Meet NFR-06–07 |
| KPI-13 | Helpfulness measured in pilot evaluation | ≥80% on at least 100 pilot ratings |
| KPI-14 | Source verification tasks successfully completed | ≥95% across at least 30 representative tasks |
| KPI-15 | Usage and quota reconciliation | Each counter reconciles to the documented units and accepted outcomes |

## Launch acceptance

| Area | Required evidence |
| --- | --- |
| Identity and ownership | Two equal test accounts see the same feature set. Each is denied the other’s document, history, citation and download IDs. Pending and revoked sessions are denied. |
| Intake and readiness | Each enabled format passes representative valid, corrupt, near-limit and unsupported fixture tests. A stale job cannot publish. |
| Grounding and citations | Label answerable, insufficient, conflicting and injected-source fixtures. Check supported claims, citation authorization, real locators and exact-version history. Every security and provenance case must pass. |
| Chat and inbox | Reopen ordered turns and answer attempts across devices. Verify that repeating a submission preserves its original turn and that an explicit mark-read updates the saved unread count. Recover the same inbox by refetch after a missed Realtime hint. |
| Reliability and fairness | Verify accepted work survives restart, retry and quota settlement are idempotent, and delays/failures are distinguishable from abstention. |
| Deletion and recovery | Test deletion while a question or download is in progress, copy expiry and isolated restore. The latest control state remains authoritative. |
