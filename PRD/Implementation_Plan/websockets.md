# WebSockets implementation plan

[Delivery order and PRD coverage](README.md)

## Current status

- **Complete** — FastAPI accepts an authenticated connection from an allowed origin. It revalidates the session and sends owner-scoped invalidation hints using shared workspace records. Chat still uses SSE.
- **Pending** — The [Frontend](frontend.md) must connect the inbox and document screens, refetch on reconnect, and keep polling as its fallback. Staging must validate capacity and connection limits.

[Event endpoint](../../backend/app/api/realtime.py) · [Client protocol](../../backend/README.md)

## Acceptance criteria

Two users receive only their own updates. The API closes expired sessions. The browser converges on persisted state after missed or duplicate events and reconnects with a fresh token when needed.
