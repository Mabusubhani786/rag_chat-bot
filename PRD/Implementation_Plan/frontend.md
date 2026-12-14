# Frontend implementation plan

[Delivery order and PRD coverage](README.md)

## Current status

- **Complete** — Nuxt login screens, workspace route protection, authenticated chat, persisted history, and in-thread citation excerpts. [Login](../../frontend/app/pages/login.vue) · [Conversation client](../../frontend/app/composables/useConversationApi.ts) · [History](../../frontend/app/pages/history.vue)
- **Partial** — Chat consumes the terminal SSE result. Add incremental progress, retry and recovery for interrupted turns, a source viewer, and an eligible-document selector.
- **Pending** — Connect the Documents page to upload, listing, job status polling, retry, download, and delete. Show upload acceptance separately from processing readiness. Add the notifications inbox and realtime client after the backend event contract is ready. [Documents page](../../frontend/app/pages/documents.vue)

## Implementation order

1. Connect the Documents page to the existing [Backend](backend.md) lifecycle endpoints and distinguish upload acceptance from processing readiness.
2. Add the document picker, source viewer, and interrupted-chat recovery. Verify the signed-in flow and account switching.
3. Connect the notification inbox after the [WebSockets](websockets.md) event contract is ready.

## Acceptance criteria

A signed-in browser user can upload, track, retry, cite, and delete a document. History survives a refresh, and account switching clears the previous user’s private state.
