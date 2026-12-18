# Qivo chatbot requirements and tasks

This ledger maps the active [chatbot PRD](../PRD.md#functional-requirements) to implementation tasks. Existing IDs are retained for the requirements that remain in scope. Account differences in test fixtures vary only by ownership, session validity and lifecycle state. Both verified active accounts use the same navigation, features and limits.

| Requirement | Capability | Task |
| --- | --- | --- |
| FR-ACC-01 | Register a private account. | [T02](TASKS.md#t02) |
| FR-ACC-02 | Verify email. | [T02](TASKS.md#t02) |
| FR-ACC-03 | Sign in and out. | [T02](TASKS.md#t02) |
| FR-ACC-04 | Recover credentials. | [T02](TASKS.md#t02) |
| FR-ACC-05 | Manage own account details. | [T03](TASKS.md#t03) |
| FR-ACC-06 | Review or revoke own sessions. | [T03](TASKS.md#t03) |
| FR-ACC-07 | Delete own account. | [T09](TASKS.md#t09) |
| FR-ACC-08 | Apply equal fair-use limits. | [T03](TASKS.md#t03) |
| FR-DOC-01 | Upload a document. | [T04](TASKS.md#t04) |
| FR-DOC-02 | Validate uploads. | [T04](TASKS.md#t04) |
| FR-DOC-03 | Handle duplicate content. | [T04](TASKS.md#t04) |
| FR-DOC-04 | List owned documents and status. | [T04](TASKS.md#t04) |
| FR-DOC-06 | Preserve exact version history for evidence. | [T04](TASKS.md#t04) |
| FR-DOC-07 | Open an owned original or preview. | [T08](TASKS.md#t08) |
| FR-DOC-08 | Delete an owned document or version. | [T09](TASKS.md#t09) |
| FR-PRC-01 | Validate and process file content. | [T05](TASKS.md#t05) |
| FR-PRC-02 | Track chunking, vector indexing and readiness. | [T05](TASKS.md#t05) |
| FR-PRC-03 | Show coverage and omissions. | [T05](TASKS.md#t05) |
| FR-PRC-04 | Retry recoverable processing. | [T05](TASKS.md#t05) |
| FR-PRC-05 | Preserve the eligible current version. | [T05](TASKS.md#t05) |
| FR-PRC-06 | Cancel unfinished processing. | [T05](TASKS.md#t05) |
| FR-RET-01 | Resolve the selected document scope. | [T06](TASKS.md#t06) |
| FR-RET-02 | Retrieve relevant chunks by vector similarity. | [T07](TASKS.md#t07) |
| FR-RET-03 | Handle follow-ups. | [T07](TASKS.md#t07) |
| FR-RET-04 | Contain untrusted document text. | [T07](TASKS.md#t07) |
| FR-RET-05 | Recheck evidence authorization. | [T08](TASKS.md#t08) |
| FR-ANS-01 | Accept and track a question. | [T06](TASKS.md#t06) |
| FR-ANS-02 | Produce a grounded answer. | [T07](TASKS.md#t07) |
| FR-ANS-03 | Abstain or answer partially. | [T07](TASKS.md#t07) |
| FR-ANS-04 | Report conflicting evidence. | [T07](TASKS.md#t07) |
| FR-ANS-05 | Preserve follow-up and attempt status. | [T06](TASKS.md#t06) |
| FR-ANS-06 | Stop or retry an eligible question. | [T06](TASKS.md#t06) |
| FR-ANS-07 | Distinguish policy refusal. | [T07](TASKS.md#t07) |
| FR-CIT-01 | Identify supporting evidence. | [T08](TASKS.md#t08) |
| FR-CIT-02 | Resolve a real locator. | [T08](TASKS.md#t08) |
| FR-CIT-03 | Open the cited source. | [T08](TASKS.md#t08) |
| FR-CIT-04 | Handle unavailable sources. | [T08](TASKS.md#t08) |
| FR-CON-01 | Create or list an owned chat. | [T06](TASKS.md#t06) |
| FR-CON-02 | Reopen a chat with its messages and history. | [T06](TASKS.md#t06), [T08](TASKS.md#t08) |
| FR-CON-05 | Delete a chat. | [T09](TASKS.md#t09) |
| FR-CON-06 | Preserve chat consistency. | [T06](TASKS.md#t06) |
| FR-SEC-01 | Isolate each account’s resources. | [T03](TASKS.md#t03) |
| FR-SEC-02 | Enforce current session and account state. | [T03](TASKS.md#t03) |
| FR-SEC-03 | Protect originals and derived data. | [T08](TASKS.md#t08) |
| FR-SEC-04 | Record consent and explain data use. | [T03](TASKS.md#t03) |
| FR-SEC-05 | Restrict and remove deleted data. | [T09](TASKS.md#t09) |
| FR-SEC-06 | Record security events. | [T03](TASKS.md#t03) |
| FR-NOT-01 | Communicate account and processing status. | [T02](TASKS.md#t02), [T05](TASKS.md#t05), [T12](TASKS.md#t12) |
| FR-NOT-02 | Read and acknowledge inbox notifications. | [T12](TASKS.md#t12) |
| FR-NOT-04 | Preserve state if notification delivery fails. | [T02](TASKS.md#t02), [T05](TASKS.md#t05), [T12](TASKS.md#t12) |
| FR-OPS-03 | Preserve accepted work under interruption. | [T10](TASKS.md#t10) |
| FR-OPS-04 | Recover without resurrecting deleted access. | [T10](TASKS.md#t10) |

Use [launch acceptance](../PRD.md#launch-acceptance) and [T11](TASKS.md#t11) to record results. Keep exact format, input and expected outcome with each test case. Cover insufficient evidence, fabricated citations, untrusted file contents, rejected or cancelled uploads, concurrent quota use, cross-account IDs, revoked sessions and deletion during work or restoration.


## Shared acceptance evidence

- [T02](TASKS.md#t02), [T03](TASKS.md#t03) and [T11](TASKS.md#t11) cover equal product access, current authentication and isolation (BR-01, BR-09, BR-12, BR-15–16, NFR-05/08–11/13/15, KPI-08/15).
- [T04](TASKS.md#t04), [T05](TASKS.md#t05) and [T11](TASKS.md#t11) cover safe admission, visibility of limits and processing success (BR-05/13–14, NFR-01/03–04, KPI-01–03/11).
- [T06](TASKS.md#t06), [T07](TASKS.md#t07), [T08](TASKS.md#t08) and [T11](TASKS.md#t11) cover exact scope, grounding, history and citations (BR-02–04, BR-06–07, BR-10–11, NFR-02/12/14, KPI-04–07/09/13–14).
- [T09](TASKS.md#t09), [T10](TASKS.md#t10) and [T11](TASKS.md#t11) cover restriction, removal, failover and restore (BR-08, NFR-06–07, KPI-10/12).
