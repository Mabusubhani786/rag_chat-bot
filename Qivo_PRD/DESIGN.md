# Qivo chatbot interface

The common user experience is **upload a document → wait until ready → ask a question → inspect the answer and sources**. Every verified active account sees the same features, limits and workspace. Ownership determines which documents, chats and notices appear.

## Screens and states

| Surface | Content and interaction |
| --- | --- |
| Auth layout | Sign up, verify email, sign in, recover credentials and update verification. Show safe error, expiry, resend, and restricted account states. Unknown auth routes stay in the auth layout. |
| Chat workspace | Reuse the main layout and fixed sidebar. Keep new and saved chats in one workspace. Show ordered user messages and their separate answer attempts. Provide a selector for one eligible document and show its selected version near the question composer. Disable submission with an actionable message if no eligible source is selected. |
| Document library | Upload, list and open owned documents. Show queued, processing, ready, limited, failed and cancelled states. Explain coverage omissions before acknowledgment. |
| Answer and source viewer | Place citations next to supported claims. Open the exact cited version and locator, with an accessible excerpt fallback. Distinguish pending, technical failure, insufficient evidence, partial support and restricted history. |
| Notifications | Show the saved unread count and distinguish read and unread items with text or accessible labels as well as appearance. Give each unread item an explicit mark-read action and show retryable failure if it cannot be saved. Opening or refreshing the inbox preserves read state. Refresh the saved inbox and count after a Realtime hint or reconnect. Opening a target checks current access. |
| Account | Profile, sign-out, sessions, own quota status and verified deletion. Confirm destructive actions and show the safe progress receipt. |

Use the same sidebar navigation and feature availability for every active account. Reopening history loads the saved ordered messages and available replies, with a clear empty state for a new chat. Keep focus order, input labels, status regions and retry guidance accessible. On small screens, put source verification in a separate pane or route and preserve the prior chat position. Sign-out clears local chat and inbox state. Avoid exposing another account’s existence through errors, previews or list counts.
