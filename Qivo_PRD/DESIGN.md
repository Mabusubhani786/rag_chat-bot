# Design System — Qivo

**Stitch reference project** · Qivo — Document Workspace (`12880297059335047636`). The supplied palette and screen decisions below define the new direction. The [PRD](PRD.md) governs behavior, and the [implementation plan](IMPLEMENTATION/PLAN.md#module-schema-and-api-inventory) governs API contracts.

## 1. Visual theme and atmosphere

Qivo is a private reading workspace for people who need to check an answer against a document they own. Give it the quiet precision of a contemporary reading room. Use pale paper, dark ink, restrained taupe, generous reading margins and fine dividers. Let the selected citation and its matching passage carry the visual emphasis.

The first visit opens a new chat with **Upload a document** as the primary action when the library is empty. Returning users can choose an eligible source or reopen a saved chat. The product’s defining view places a claim and the exact source passage side by side.

## 2. Color palette and roles

Use the supplied ramps as the complete color reference. The 500 values are the family defaults. Apply shades by role so related controls stay consistent across screens.

| Family | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Black | `#020202` | `#050404` | `#070605` | `#090807` | `#0A0908` | `#423B35` | `#786C60` | `#A89D92` | `#D3CEC9` |
| Jet Black | `#070A0C` | `#0D1417` | `#141E23` | `#1B282F` | `#22333B` | `#40606F` | `#608EA3` | `#95B4C2` | `#CAD9E0` |
| White Smoke | `#2D3430` | `#596961` | `#899A91` | `#BDC7C2` | `#F2F4F3` | `#F4F6F5` | `#F7F8F7` | `#F9FAFA` | `#FCFDFC` |
| Dusty Taupe | `#231D18` | `#473B2F` | `#6A5847` | `#8E765F` | `#A9927D` | `#BAA998` | `#CCBEB2` | `#DDD4CC` | `#EEE9E5` |
| Stone Brown | `#13100D` | `#262019` | `#393026` | `#4C4133` | `#5E503F` | `#89755B` | `#AB9880` | `#C7BAAB` | `#E3DDD5` |

| Semantic role | Color | Light-theme tokens and application |
| --- | --- | --- |
| Canvas and sidebar | White Smoke `#F2F4F3` | `background`, `sidebar`, `secondary` and `muted` anchor the workspace shell and subdued controls. |
| Paper surface | White Smoke `#FCFDFC` | `card` and `popover` for reading panels, forms and overlays. Also used for text on dark actions. |
| Reading ink and muted text | Black `#0A0908` and White Smoke `#596961` | `foreground` and `muted-foreground` for primary text and secondary metadata. |
| Primary action | Jet Black `#22333B` with paper `#FCFDFC` | `primary` and `primary-foreground` for **Send**, **Activate account** and **Sign in**. |
| Selected and cited | Dusty Taupe `#EEE9E5` with Stone Brown `#5E503F` | `accent` and `accent-foreground` for the active chat, citation and passage. Dusty Taupe `#A9927D` can mark the edge of an excerpt. |
| Divider and input boundary | Dusty Taupe `#DDD4CC` and Stone Brown `#89755B` | `border` for quiet dividers and `input` for visible unfilled control outlines. |
| Focus ring | Jet Black `#40606F` | `ring` and `sidebar-ring`. Specify a visible 2px outline with a paper offset in new screens. |
| Destructive confirmation | Dusty Taupe `#473B2F` with paper `#FCFDFC` | `destructive` for an explicit action such as **Delete document**. Errors and alerts identify the issue in text. |

Dusty Taupe is the single decorative accent. Use its lighter shades as fills. Use the dark Stone Brown companion for citation text and the selected state label. Status and focus remain distinguishable in grayscale.

## 3. Typography rules

- **Instrument Serif** lends an editorial character to screen headings and the selected evidence quotation. Use 40/44px on wide screens, 32/36px in compact layouts, and 26/34px for a short highlighted passage. Keep form labels, metadata and longer source text in Inter. Georgia is the serif fallback.
- **Inter** carries controls, labels, the transcript and document contents. Use 16/26px for reading, 14/20px for controls, 13/18px for metadata, and 18/25px semibold for section headings. Long filenames and addresses wrap while retaining the full value. Use a system sans-serif fallback.
- Use sentence case and left alignment. Keep prose near 65 characters per line. Use tabular numerals where aligned counts, durations and page locations aid scanning.

## 4. Component stylings

| Component | Shape and behavior |
| --- | --- |
| Action button | Subtly rounded 8px corners and a 44px target. Primary actions use Jet Black. Secondary actions use an outline or plain text. Give icon-only controls an accessible name. |
| Forms and composer | Compact 8px input corners and 12px composer corners. Use persistent labels, a visible border and an adjacent error. Keep the selected source and version above the multiline question field. |
| Reading surfaces and overlays | Flat document and transcript surfaces with aligned rules. Use an 8px radius for a bounded preview and 12px for modal corners. Reserve a soft shadow for surfaces that overlay the workspace. |
| Lists and status | Library, history, sessions and inbox use scannable ruled rows. Use 4px corners on compact status labels. Pair each icon or tone with text. |
| Citation and source | Repeat the active citation’s number beside the locator in the Source pane. Both markers use the same subtly squared 4px shape, taupe fill and dark Stone Brown text. Keep the focus outline distinct from selection. Name the control with its number, source, version and locator. A muted vertical rule marks the excerpt. |
| Vue components | Reuse the installed shadcn-vue Sidebar, Sheet, Button, Input, Separator, Skeleton and Tooltip. Keep the existing Vue and Reka UI stack and Lucide icon style. The light palette maps to semantic tokens in [style.css](../frontend/src/style.css). Use a labeled, focus-managed dialog for confirmation and a status region for asynchronous feedback. |

## 5. Layout principles

- **Navigation.** Keep **Chats** and **Documents** as the only persistent destinations. **New chat** is a creation action. Nest recent and older history in Chats. Put **Inbox** and its saved unread count in the header, and **Account** and **Sign out** in the profile menu. All verified active accounts use the same navigation.
- **Wide layout.** At 1200px and above, use a 232px sidebar, a fluid center with a 720px maximum reading column and an optional 360px inspector. Use 32px outer gutters and 24px between sections. The inspector appears when the user opens an exact source. Library and Account use the same shell with ruled lists or sections.
- **Compact layout.** Below 1024px, place navigation in a named Sheet. Show one reading column with 16px gutters. Between 1024 and 1199px, keep the sidebar and open source detail as a sheet so the transcript remains readable. On phones, Source is a full-screen view. Returning restores the originating citation, composer draft and transcript position. Prefer one open sheet at a time.
- **Access and reflow.** Design through 320 CSS px and 200% zoom, with keyboard and touch access. Allow text, headings and buttons to wrap. Keep focus clear of the sticky composer and mobile safe areas. Support reduced motion, visible focus, a keyboard alternative to drag-and-drop, and polite announcements for meaningful state changes.

### Key screen layouts

```text
Desktop / an answered chat with source open
┌──────────────────┬──────────────────────────────────┬─────────────────────┐
│ Qivo             │ Studio operations      Inbox 1  │ Source        Close │
│ New chat         │                                  │                     │
│ Chats            │ You                              │ Studio operations   │
│   Studio ops     │ When should I submit an expense? │ handbook.pdf        │
│ Documents        │                                  │ [1] Version 2, p.14 │
│                  │ Qivo                             │                     │
│                  │ Submit expenses within 30 days    │ “Expense claims     │
│                  │ of the purchase date. [1]        │ must be submitted   │
│                  │                                  │ within 30 days      │
│                  │ Studio operations handbook.pdf   │ of purchase.”      │
│                  │ Version 2          Change source │                     │
│ Account          │ Ask a follow-up             Send │ Open original       │
└──────────────────┴──────────────────────────────────┴─────────────────────┘

Phone / the corresponding source
┌────────────────────────────────┐
│ Back to chat            Source │
│ Studio operations handbook.pdf │
│ [1] Version 2, page 14          │
│                                │
│ “Expense claims must be        │
│ submitted within 30 days       │
│ of purchase.”                  │
│                                │
│ Open original                  │
└────────────────────────────────┘
```

The handbook and the quotation are synthetic content for the design.

[Open the 1536 × 1024 desktop concept](design/chat-with-source.png). The wireframe defines the navigation hierarchy and source-change control, and the concept shows the visual relationship between the answer and its cited passage.

```text
Auth                   Documents               Inbox                Account
Qivo                   Documents               Inbox                Account
Verify email           Upload documents        1 unread             Profile
Temporary password     Name   Version   State  Document ready       Security and sessions
Verify email           Open version details    View   Mark as read  Usage
Resend                 Back to library on exit Close                Privacy
```

Auth centers a single form. Documents uses rows with right-aligned status. Inbox opens beside the active view and returns focus to its header button on close. Account stacks its sections in one scrolling page.

## 6. End-to-end screens and states

The primary journey is **Create account → Verify email → Set password → Sign in → Upload → Ready → Ask → Verify a citation → Reopen chat → Mark a notice read → Delete**. Source verification, upload and deletion open from their parent screen. Recovery, consent and access denials use the Auth layout.

| Screen or interaction | Screen content and primary action | Required states and transitions |
| --- | --- | --- |
| Create account | Single reading-width form. Name, email and explicit acceptance of the current privacy notice. **Create account** opens verification after the registration request is accepted. | Show field errors, pending submit, rate limits and a generic confirmation across repeat requests. |
| Verify email and activate | Enter the latest emailed temporary password in one paste-friendly field. **Verify email** opens the **Set password** screen. **Activate account** submits a distinct 12–128 character permanent password and returns to Sign in on success. | Show 24-hour expiry, resend after one minute with a five-per-hour limit, seven-day pending expiry and a generic invalid or expired state. Keep the temporary password in memory through activation. Reload returns to verification. |
| Sign in and session access | A single form for email and password with **Sign in**. Open the workspace after the session is confirmed. Keep protected content behind a loading state during session restoration. **Sign out** closes the workspace and clears local chat and inbox state. | Show generic invalid credentials, access restrictions and the sign-in screen when session refresh fails because access expired or was revoked. Scope the 24-hour absolute and 30-minute idle messages to the server-confirmed state. Use the Auth layout for unknown Auth pages. |
| Recovery and notice update | Planned screens. **Forgot password?** opens a recovery request. Reset sets a new password and returns to Sign in. Show updated notice acceptance before restoring private access when required. | Generic recovery confirmation. Reset expires in 30 minutes and revokes older sessions. Keep recovery actions out of the current UI until their endpoints are wired. |
| Documents and upload | Library shows current version, type, state and coverage. **Upload documents** opens a labeled file chooser with keyboard and optional drag-and-drop. Show per-file validation and actual transfer progress when available. | Loading, empty, failed read, offline or interrupted transfer, duplicate, oversize, unsupported, corrupt, unsafe and quota-limited responses. Show 25 MB per file and 10 files per submission. Present only enabled formats from the PRD: PDF and scanned PDF, DOCX, TXT, Markdown, PPTX, XLSX and CSV. |
| Document detail and versions | Version history, state, coverage summary and protected original/preview actions. **Ask about this document** starts a chat with the eligible version selected. Limited versions open **Review coverage** with included and omitted content before **Acknowledge coverage**. | Queued, processing, delayed at 30 minutes, ready, ready with acknowledged limits, failed, timed out at 60 minutes, cancelled and unavailable. Retry or cancel when eligible. A pending or failed replacement preserves the last eligible version. Show parser limits when they affect coverage and label text extracted using OCR. |
| New chat and history | One transcript surface for new and saved conversations. Start with a useful **Upload a document** or **Choose a document** action. Eligible picker shows one filename and exact version near the composer. Saved history lives under **Chats**. | Empty library, no eligible source, restricted or changed source, paginated history loading/empty/error, expired session and fetch failure. Disable sending with a visible reason. Preserve the draft when the source changes. Enforce a 4,000-character composer and one active answer per account. |
| Ask, stop, retry and reopen | Show each user turn and its attempts in saved order. **Send** persists one turn. **Stop** targets the current attempt. **Retry answer** adds an eligible attempt to the same turn. | Pending, complete, partial, conflicting, insufficient evidence, policy refusal, technical failure, timeout, cancellation and restricted reply. At 120 seconds show a retryable timeout and refreshed usage. Network retries reuse the original submission. Follow-ups create new turns. Show each attempt’s frozen source even after replacement. |
| Source inspection | Open the matching passage from a material claim citation. Show the exact filename/version and real locator for the format, such as PDF page, text lines, slide or sheet and cell range. **Open original** requests authorized delivery. | Source loading, retryable preview failure, excerpt-only fallback, OCR label, and generic unavailable state once access is restricted. Withhold dependent answer and citation content on restriction. Browser Back restores context. |
| Inbox | Header button opens a list of generic notices and saved unread total. Each unread row offers **Mark as read** independently of opening its target. | Loading, empty, read, unread, acknowledgment pending/failure, target unavailable and reconnect. Opening or refreshing performs a read only. Refetch saved items and count after a Realtime hint, reconnect or fallback poll. Keep private excerpts and credentials out of notices. |
| Account and session controls | One Account page with Profile, Security, Usage and Privacy sections. Edit name, verify a new email, change password, review current and other sessions, and revoke one or all sessions. | Confirm current consent where required. Reauthenticate within five minutes for sensitive changes. Show verified email replacement, credential change feedback, safe session states and usage loading/empty/error. Usage shows 1 GB, 100 retained versions, 25 uploads and 100 delivered answers per UTC day, three active processing attempts and one active answer. |
| Deletion and receipt | Start document, version or chat deletion from that item. Account deletion starts in Privacy. Show impact and the specific **Delete** action, then present the safe receipt and progress view. | Allow cancellation before confirmation. Require recent reauthentication and confirmation for account deletion. On acceptance restrict dependent content immediately, remove stale client content, and route revoked users to the verified receipt flow. Show restricted, cleanup pending, completed and retryable status. Keep the receipt opaque and require its verifier before displaying progress. |

For the first frontend sign-in slice, use the [implemented auth contract](../backend/README.md#4-account-authentication). Registration and resend return a generic accepted response. Verification returns `next_step: set_password`. Activation returns `status: active` and sign-in is a separate request. The browser holds the 15-minute access token in memory and uses the HttpOnly session cookie for refresh and sign-out. Restored access requires server confirmation. The remaining screens are tracked in the [implementation tasks](IMPLEMENTATION/TASKS.md).

## 7. Handoff checks

- Review one wide workspace, one 390px workspace and the 320px/200%-zoom reflow. Check tab order, focus return, file chooser, sticky composer and reduced motion.
- Walk the primary journey under two equal accounts. Include refresh during upload and answering, missing preview, limited coverage, retry, inbox acknowledgment, deletion and a revoked session. Keep loading, empty and error variants in the relevant layout.
- Use real labels, controls and API outcomes in the eventual Vue screens. Keep visual previews synthetic. Avoid decorative badges, generic dashboard cards, stock imagery, gradients and placeholder actions.
