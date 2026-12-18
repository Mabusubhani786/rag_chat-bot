# Qivo launch requirements checklist

**Status: All 16 launch checklist items approved.** Add any future correction under the corresponding item for review.

See the [PRD](PRD.md) for full acceptance criteria, the [architecture](ARCHITECTURE.md) for workflows, and the [task ledger](IMPLEMENTATION/TRACEABILITY.md) for coverage. A checked item records product approval.

- [x] **1. Product scope and equal access.** Qivo is a private document-based RAG chatbot. Every verified active account has the same features and limits. No product roles or access to another user's workspace. Deployment tools are separate.

  PRD coverage — BR-09, BR-12.

  Correction —

- [x] **2. Signup, verification and consent.** Register with email and accept the current notice. Verify the latest temporary password delivered through Python SMTP, then choose a new password to activate the account before sign-in. The temporary password expires in 24 hours and can complete activation once. Pending signup expires in seven days. Resend is limited to one per minute and five per hour.

  PRD coverage — FR-ACC-01, FR-ACC-02, FR-SEC-04.

  Correction —

- [x] **3. Sign-in, recovery and sessions.** Appwrite handles credentials and sessions. Users can sign out, reset their password or revoke their own sessions. Reset links expire in 30 minutes and successful reset revokes old sessions. Session limits are 24 hours absolute and 30 minutes idle.

  PRD coverage — FR-ACC-03, FR-ACC-04, FR-ACC-06, FR-SEC-02.

  Correction —

- [x] **4. Profile and account deletion.** Users manage their own profile. Sensitive changes require reauthentication within five minutes. A new email must be verified. Confirmed account deletion immediately removes access and returns a cleanup receipt.

  PRD coverage — FR-ACC-05, FR-ACC-07.

  Correction —

- [x] **5. Uploads and fair-use limits.** Privately upload PDF, scanned PDF, DOCX, TXT, Markdown, PPTX, XLSX and CSV once each format passes validation. Launch limits are 25 MB per file, 10 files per submission, 1 GB and 100 retained versions per account, 25 accepted uploads and 100 delivered answers per UTC day, three active processing attempts and one active answer per account.

  PRD coverage — FR-ACC-08, FR-DOC-01, FR-DOC-02, FR-DOC-04, BR-14.

  Correction —

- [x] **6. Document versions and previews.** Deduplicate retries within the account, keep exact versions for citations, and let the owner access the original or a safe preview. Pending or failed replacements leave the prior eligible version available.

  PRD coverage — FR-DOC-03, FR-DOC-06, FR-DOC-07, FR-PRC-05, BR-07.

  Correction —

- [x] **7. Process, chunk and index.** Validate files, extract text or OCR, split it into bounded overlapping chunks with real locators, and generate embeddings. Publish Ready after the matching vector generation is verified. Explain omissions before the owner acknowledges limited coverage. Support eligible retry and cancellation.

  PRD coverage — FR-PRC-01, FR-PRC-02, FR-PRC-03, FR-PRC-04, FR-PRC-06, BR-02, BR-05.

  Correction —

- [x] **8. Source selection and vector retrieval.** Start with one selected ready document per question. Freeze its exact version and indexing generation. Search authorized Appwrite vectors, then resolve and reauthorize canonical chunks in TablesDB. Follow-ups may use accessible history to resolve references.

  PRD coverage — FR-RET-01, FR-RET-02, FR-RET-03, FR-RET-04, FR-RET-05, BR-03, BR-10.

  Correction —

- [x] **9. AI answers and citations.** Support material claims with exact document citations. Explain conflicting or partial evidence and abstain when evidence is insufficient. Keep policy refusals, cancellations and service failures distinct from abstention. Reauthorize every citation and source open.

  PRD coverage — FR-ANS-02, FR-ANS-03, FR-ANS-04, FR-ANS-07, FR-CIT-01, FR-CIT-02, FR-CIT-03, FR-CIT-04, BR-04, BR-06, BR-11.

  Correction —

- [x] **10. Messages, follow-ups and history.** Store each accepted message once, keep ordered turns and separate answer attempts, and restore authorized history after refresh or sign-in. A follow-up is a new turn. Retry or regenerate keeps the original turn and adds an attempt. Stop and technical failure release undelivered-answer quota.

  PRD coverage — FR-ANS-01, FR-ANS-05, FR-ANS-06, FR-CON-01, FR-CON-02, FR-CON-06, BR-13.

  Correction —

- [x] **11. Notifications and unread count.** Document and terminal answer updates appear in the owner's inbox once per eligible event. New items are unread. Explicit mark-read saves the state across devices. Opening or refreshing the inbox does not acknowledge items. Owner-only Realtime hints trigger a refetch and polling can recover missed hints.

  PRD coverage — FR-NOT-01, FR-NOT-02, FR-NOT-04.

  Correction —

- [x] **12. Authorization and privacy.** Verify current session, active status and ownership before every protected read or write. Apply the same checks to message history, notification targets, counts, downloads and citations. Keep passwords, bearer credentials and document content out of telemetry. Use private content only for the account's chatbot flow.

  PRD coverage — FR-SEC-01, FR-SEC-03, FR-SEC-06, BR-01, BR-15, BR-16, NFR-05, NFR-11, KPI-08.

  Correction —

- [x] **13. Delete documents and chats.** Immediately restrict accepted document or chat deletions and dependent answers, even while work is running. Target active cleanup within 24 hours, recoverable-copy expiry within 30 days, and minimal audit retention of 365 days.

  PRD coverage — FR-DOC-08, FR-CON-05, FR-SEC-05, BR-08, KPI-10.

  Correction —

- [x] **14. Recovery and consistency.** Preserve acknowledged work through restart. Prevent stale attempts, duplicate quotas and restored deleted access. Disaster recovery targets are four hours to restore service and at most 15 minutes of exceptional acknowledged-data loss.

  PRD coverage — FR-OPS-03, FR-OPS-04, NFR-07, NFR-12, KPI-09.

  Correction —

- [x] **15. Performance and availability.** Target p95 ≤2 seconds for metadata/history and initial answer status, ≤30 seconds for a typical terminal answer, ≤5 minutes for normal document readiness and ≤20 minutes for scanned/near-limit files. Measure at least 99.5% monthly availability and at most 1% unexpected error rate.

  PRD coverage — NFR-01, NFR-02, NFR-03, NFR-04, NFR-06, NFR-15, KPI-01, KPI-02, KPI-03, KPI-11, KPI-12, KPI-15.

  Correction —

- [x] **16. Accessibility and answer quality.** Target WCAG 2.2 AA, keyboard and touch access, mobile layout and clear statuses. Benchmark relevance, grounding, citations, abstention, pilot helpfulness and source verification. Unauthorized access and invented references fail the release suite.

  PRD coverage — NFR-08, NFR-09, NFR-10, NFR-13, NFR-14, KPI-04, KPI-05, KPI-06, KPI-07, KPI-13, KPI-14.

  Correction —
