# Implement the Qivo RAG chatbot

The [approved checklist](../REQUIREMENTS_REVIEW.md) and [PRD](../PRD.md) set the launch scope and acceptance criteria. All verified active accounts have the same features and limits. The [architecture](../ARCHITECTURE.md), [schema](SCHEMA.md), [task checklist](TASKS.md) and [traceability ledger](TRACEABILITY.md) define implementation and verification.

The migration runner, provider checks, private model adapters, liveness, authentication routes and OpenAPI export are in the repository. Remaining product routes and background workers are planned. Live Appwrite, Cloudinary, SMTP and model behavior still need staging verification.

## Sequence

| Stage | Deliverable | Acceptance gate |
| --- | --- | --- |
| 1. Private account | [T01](TASKS.md#t01), [T02](TASKS.md#t02), [T03](TASKS.md#t03) | A visitor can verify, sign in, recover and revoke a private account. Two equal accounts cannot access one another’s private resources. |
| 2. Upload, chunk and index | [T04](TASKS.md#t04), [T05](TASKS.md#t05) | An owned accepted upload publishes one verified generation of canonical chunks and embeddings. Invalid input, incomplete coverage and indexing failure have explicit states. |
| 3. Ask, resume and acknowledge | [T06](TASKS.md#t06), [T07](TASKS.md#t07), [T08](TASKS.md#t08), [T12](TASKS.md#t12) | Ask about an eligible document, verify citations, restore authorized message history, and update the owner's unread count after an explicit acknowledgment. |
| 4. Restrict and recover | [T09](TASKS.md#t09), [T10](TASKS.md#t10) | Delete while work is in progress, restart and restore. Verify no stale job or backup restores protected access. |
| 5. Validate launch | [T11](TASKS.md#t11) | Pass isolation, grounding, file safety, accessibility and durable workflow checks using authorized fixture data. |

## Module schema and API inventory

Routes are relative to `/api/v1`. Each row links to the task that owns the routes. Tables are listed where directly needed by the slice. Private routes also use the shared account, session and privacy dependency from T03.

| Module | Required schema and providers | Required API routes |
| --- | --- | --- |
| [T01 Foundation](TASKS.md#t01) | `account`, `account_jwt_auth`, independent `control_record`. Verify project permissions, transaction behavior and delivery dependencies. | `GET /health/live` (implemented). |
| [T02 Authentication](TASKS.md#t02) | `account`, `account_jwt_auth`, `work_item`, `audit_event`. Appwrite Auth manages credentials and sessions. Python SMTP sends the temporary activation password. | `POST /accounts`, `POST /accounts/verify`, `POST /accounts/verification-requests`, `POST /accounts/activate`, `POST /sessions`, `GET /sessions/current`, `POST /sessions/refresh`, `DELETE /sessions/current`, `POST /recovery-requests`, `POST /credential-resets`. |
| [T03 Account controls](TASKS.md#t03) | `account`, `account_jwt_auth`, `work_item`, `quota_bucket`, `audit_event`, `control_record`. | `GET /me`, `PATCH /me`, `POST /me/email-change-requests`, `POST /me/email-change-confirmations`, `POST /me/credential-changes`, `POST /me/consents`, `GET /me/usage`, `GET /me/sessions`, `DELETE /me/sessions/{id}`, `POST /me/session-revocations`. |
| [T04 Upload and library](TASKS.md#t04) | `work_item`, `quota_bucket`, `document`, `document_version`. Private Cloudinary originals. | `POST /upload-intents`, `PUT /upload-intents/{id}/content`, `POST /upload-intents/{id}/complete`, `DELETE /upload-intents/{id}`, `GET /documents`, `GET /documents/{doc}`, `GET /documents/{doc}/versions`, `GET /versions/{v}`. |
| [T05 Processing and indexing](TASKS.md#t05) | `document`, `document_version`, `evidence_passage`, `work_item`, `quota_bucket`. Private VectorsDB collection, BGE encoder and isolated parsing/OCR. | `POST /versions/{v}/acknowledge`, `POST /versions/{v}/retry`, `POST /versions/{v}/cancel`. T04 reads report processing state and coverage. |
| [T06 Conversations, history and attempts](TASKS.md#t06) | `conversation`, `question_turn`, `question_attempt`, `answer_source`, `document`, `document_version`, `work_item`, `quota_bucket`. | `GET /conversations`, `POST /conversations`, `GET /conversations/{c}`, `GET /conversations/{c}/turns`, `POST /conversations/{c}/turns`, `POST /scope-previews`, `GET /question-attempts/{a}`, `POST /question-attempts/{a}/stop`, `POST /turns/{t}/attempts`. |
| [T07 Retrieval and generation](TASKS.md#t07) | `evidence_passage`, `document_version`, `question_attempt`, `answer_source`, `work_item`, `quota_bucket`, `control_record`. Private VectorsDB, BGE and Qwen3 model services. | Answer worker. Results use the T06 attempt route and T08 answer routes. |
| [T08 Answers, citations and assets](TASKS.md#t08) | `conversation`, `question_turn`, `question_attempt`, `answer_source`, `document`, `document_version`, `evidence_passage`, `control_record`. Private Cloudinary originals and previews. | `GET /answers/{ans}`, `GET /answers/{ans}/citations/{cit}`, `GET /versions/{v}/original`, `GET /versions/{v}/preview`. |
| [T12 Notifications](TASKS.md#t12) | `notification`, `notification_signal`, `work_item`. Appwrite Realtime revision with recipient-only read permission. | `GET /notifications`, `PATCH /notifications/{id}`. |
| [T09 Deletion](TASKS.md#t09) | `control_record`, `work_item`, `audit_event`. Restrict and purge affected account, session, document, chunk, conversation, notification and quota records, private assets and vectors. | `DELETE /me`, `DELETE /documents/{doc}`, `DELETE /versions/{v}`, `DELETE /conversations/{c}`, `GET /deletion-requests/{id}`, `POST /privacy-requests`, `POST /privacy-requests/status`. |
| [T10 Recovery](TASKS.md#t10) | `control_record`, `work_item`, `quota_bucket` and restored application tables. Rebuild derived vectors from eligible chunks. | Operational jobs and commands. Verify the existing status and private delivery routes after recovery. |
| [T11 Release verification](TASKS.md#t11) | All 14 application tables, independent control table and derived vector collection in staging. | Exercise the implemented route inventory and verify the generated contract. |

## Schema rollout

- The [v4 manifest](../../backend/app/migrations/schema_v4.json) contains the columns and indexes for the 14 application tables and independent `control_record`. Appwrite Auth and the private VectorsDB collection are separate services. Provision the vector collection per embedding revision with a 384-dimensional cosine HNSW index and `chunk_id`, `owner_id` and `scope_key` metadata. Keep private asset references on `document_version`.
- Start with the account and control schemas, then apply only the tables required by each task. From `backend`, run `uv run --locked python -m app.migrations.schema plan --chatbot` to preview the app scope, use `plan`, `apply` and `check` with `--table <table_id>` for staged changes, and use `--control` for the separate control project. Check the full app scope with `check --chatbot` before release.
- Preserve the shared `id` derived from Appwrite sequence, `uuid`, `created_date`, `updated_time`, `created_by` and `updated_by` rules in [SCHEMA.md](SCHEMA.md#common-fields). Review column/index drift and backfills for populated tables before enforcing any new required fields.
- Use TablesDB row operations and verify owner-qualified queries, indexes, expected revision checks, atomic commits, and idempotency in staging. Keep browser access limited to its recipient-only signal row. Migration keys, runtime row scopes and independent control permissions follow the [permission matrix](SCHEMA.md#database-read-and-write-permissions).

## API contract and export

- Define Pydantic request and response models in the module that owns the route. Assign stable operation IDs and OpenAPI tags. Use Appwrite bearer JWT security on private routes. Define typed error responses for invalid authentication, resource visibility, expired or conflicting operations, rate limits and temporary unavailability.
- Keep router handlers focused on validation, dependencies and responses. Keep owner-scoped TablesDB queries and provider calls in the feature or provider modules. Use typed FastAPI dependencies for current session, owner and privacy checks. Reuse the existing HTTPX adapters and keep long-running OCR, embedding, mail and recovery work in workers.
- For accepted upload and answer commands, document the operation key, replay and conflict behavior. Document owner-bound cursor behavior on lists and distinguish accepted, completed, stopped and failed work. Keep the wire contract free of provider credentials and internal storage references.
- FastAPI serves Swagger UI at `/docs` and JSON at `/openapi.json`. From `backend`, run `uv run --locked python -m app.export_openapi` to regenerate the tracked [OpenAPI JSON](../../backend/openapi.json) and add `--check` to verify it. Only implemented routes appear in the export. [FastAPI OpenAPI generation](https://fastapi.tiangolo.com/how-to/extending-openapi/)

## LLM and embeddings

- Run private llama.cpp instances for the Qwen3 generation candidate and the BGE-small-en-v1.5 encoder. Use pinned server and model revisions, 384-dimensional embeddings, the same tokenizer for ingestion and retrieval, and the BGE retrieval prefix for questions only. The [backend setup](../../backend/README.md#private-model-setup) gives environment settings and a synthetic smoke command.
- The adapter sends bounded evidence and opaque IDs, enforces structured claim output and rejects unknown IDs. The answer worker must still verify claim support and citation spans, recheck visibility, and persist only after validating the current attempt. An empty supported-claim set becomes an abstention. Provider failures, policy refusals and cancellations have separate terminal outcomes.
- Benchmark retrieval, source accuracy, abstention and latency on the approved set. Changing the embedding revision requires a separate compatible vector collection and reindexing before switching generations.

## Implementation decisions

- Keep product API contracts under `/api/v1`. Reuse protected provider settings and migration tools. Apply only [chatbot tables](SCHEMA.md#chatbot-tables) when their feature lands. Validate the independent privacy controls before opening private access.
- Protect the common API with current Appwrite authentication, account state and owner-qualified queries. Pending, suspended, deleting or revoked access stays restricted. Product sessions never operate deployment tooling.
- Accept actions durably, apply owner-based quotas uniformly, and make retries, leases and settlement idempotent. Separate staged content from published eligible content.
- Keep the encoder and answer model inside the Qivo environment. Implement typed Python stages for extraction, chunking, embedding, scoped vector retrieval, bounded generation and claim/citation validation. Reauthorize at publication and delivery. Before enabling vector retrieval, prove metadata filters, vector dimension, generation queries, indexing and deletion on the chosen Appwrite plan.
- Run provider, recovery and email tests in an isolated environment and use synthetic or approved fixtures. Verify current Appwrite and Cloudinary behavior before serving private user data.
