import { useAuth } from "@clerk/nuxt/composables";

export interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
}

export interface ChatAttachment {
  id: string;
  filename: string;
  status: "queued" | "processing" | "ready" | "failed" | "deleting" | "deleted";
  updated_at: string;
}

export interface AttachmentEvent {
  id: string;
  status: ChatAttachment["status"];
  error: string | null;
  created_at: string;
}

export interface ConversationTurn {
  id: string;
  request_id: string;
  created_at: string;
  started_at: string | null;
  source_document_ids: string[];
  question: string;
  answer: string;
  citations: { document_id: string; chunk_id: string; filename: string; page: number | null; quote: string }[];
}

export const historyPageSize = 25;

export function useConversationApi() {
  const { apiBase, clerk } = useRuntimeConfig().public;
  const auth = clerk.publishableKey ? useAuth() : undefined;
  const scope = computed(() => [auth?.userId.value, auth?.sessionId.value] as const);
  const signedIn = computed(() => auth?.isSignedIn.value === true && scope.value.every(Boolean));

  async function request(path: string, options: RequestInit = {}) {
    if (!signedIn.value || !auth) throw new Error("Sign in to access your workspace.");
    const session = auth.sessionId.value;
    const token = await auth.getToken.value();
    if (!token || session !== auth.sessionId.value) throw new Error("Your session changed. Sign in again.");

    const headers = new Headers(options.headers);
    headers.set("Authorization", `Bearer ${token}`);
    const response = await fetch(`${apiBase.replace(/\/$/, "")}${path}`, { ...options, headers, cache: "no-store" });
    if (session !== auth.sessionId.value) throw new Error("Your session changed. Sign in again.");
    if (!response.ok) {
      const body = await response.json().catch(() => null) as { error?: { message?: string } } | null;
      if (typeof body?.error?.message === "string") throw new Error(body.error.message);
      throw new Error("The workspace API could not complete the request.");
    }
    return response;
  }

  async function json<T>(path: string, options?: RequestInit): Promise<T> {
    return (await request(path, options)).json();
  }

  async function send(id: string, question: string, requestId: string, signal: AbortSignal) {
    const response = await request(`/conversations/${encodeURIComponent(id)}/turns`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ question, request_id: requestId }),
      signal,
    });
    for (const block of (await response.text()).split(/\r?\n\r?\n/)) {
      const lines = block.split(/\r?\n/);
      const event = lines.find((line) => line.startsWith("event:"))?.slice(6).trim();
      const data = lines.filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trimStart()).join("\n");
      if (event === "answer.completed" && data) return JSON.parse(data) as ConversationTurn;
      if (event === "turn.failed" && data) throw new Error(JSON.parse(data).message);
    }
    throw new Error("The reply was interrupted. Retry to recover the saved answer.");
  }

  async function attach(id: string, file: File, signal: AbortSignal) {
    const body = new FormData();
    body.append("file", file);
    return json<ChatAttachment>(`/conversations/${encodeURIComponent(id)}/documents/upload`, {
      method: "POST", body, signal,
    });
  }

  return { scope, signedIn, json, request, send, attach };
}

export function useChatDraft() {
  const { clerk } = useRuntimeConfig().public;
  const session = clerk.publishableKey ? useAuth().sessionId.value : undefined;
  return useState(`chat-draft:${session ?? "preview"}`, () => "");
}


export function useChatDraftTransfer() {
  const { clerk } = useRuntimeConfig().public;
  const session = clerk.publishableKey ? useAuth().sessionId.value : undefined;
  return useState<{ id: string; text: string } | null>(`chat-draft-transfer:${session ?? "preview"}`, () => null);
}
