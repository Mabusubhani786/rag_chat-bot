# Redis implementation plan

[Delivery order and PRD coverage](README.md)

## Current status

- **Complete** — FastAPI uses atomic expiring Redis counters for chat, uploads, and processing retries when configured. Counters are scoped to the verified owner and operation. Committed chat replays and reads remain available during a quota-store outage.
- **Pending** — Confirm deployment, quota values, and failover behavior in staging. Approve whether future limits need to measure provider spend as well as request volume.
- **Boundary** — Firestore owns durable jobs and workspace data. Redis holds transient quotas.

[Rate-limit provider](../../backend/app/providers/rate_limits.py) · [Redis configuration](../../backend/README.md)

## Acceptance criteria

Two API instances share the same limits. Counters expire, and an outage returns a retryable error without affecting persisted data. These behaviors are covered by the real Redis integration test.
