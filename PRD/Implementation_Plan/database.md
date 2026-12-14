# Database and storage implementation plan

[Delivery order and PRD coverage](README.md)

## Current status

- **Complete** — Firestore stores profiles, Clerk session metadata, documents, jobs, conversations, messages, chunks, and notifications. Owner filters, durable conversation cleanup, and notification delivery are implemented. [Collection schema](../Firestore_Collection_Schema.md) · [Firestore adapter](../../backend/app/providers/firestore_platform.py) · [Indexes](../../backend/firestore.indexes.json)
- **Partial** — The Cloud Storage adapter is available for new originals. SQLite remains the default and serves older originals when cloud writes are enabled. Staging verification needs a private provisioned bucket and service identity.
- **Pending** — Apply the updated index configuration. Define expired-session cleanup, account deletion, backup retention, migration, and restore procedures. Test a restore of records, vectors, and originals.

## Implementation order

1. Provision private Cloud Storage once billing and service access are available. Enable the adapter and verify ownership against Firestore metadata.
2. Approve deployed retention settings and account deletion rules. Apply staging indexes and verify notification delivery.
3. Restore records, vectors, and originals in staging and run [Security](security.md) checks.

## Acceptance criteria

Restored document, turn, and citation records resolve to the correct owner and source. Index and rules changes can be applied and verified in staging.
