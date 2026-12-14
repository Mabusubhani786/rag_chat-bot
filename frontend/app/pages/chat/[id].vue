<script setup lang="ts">
import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/vue-query";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { InputGroup, InputGroupAddon, InputGroupTextarea } from "@/components/ui/input-group";

definePageMeta({ key: route => route.path });
useHead({ title: "Conversation · DocuMind" });

const id = String(useRoute().params.id);
const path = `/conversations/${encodeURIComponent(id)}`;
const api = useConversationApi();
const queryClient = useQueryClient();
const turnKey = computed(() => ["conversation-messages", ...api.scope.value, id]);
const conversation = useQuery({
  queryKey: computed(() => ["conversation", ...api.scope.value, id]),
  enabled: api.signedIn,
  retry: false,
  queryFn: ({ signal }) => api.json<ConversationSummary>(path, { signal }),
});
const messages = useInfiniteQuery({
  queryKey: turnKey,
  enabled: computed(() => api.signedIn.value && conversation.isSuccess.value),
  retry: false,
  initialPageParam: 0,
  queryFn: ({ pageParam, signal }) =>
    api.json<ConversationTurn[]>(`${path}/messages?limit=${historyPageSize}&offset=${pageParam}`, { signal }),
  getNextPageParam: (last, _pages, offset) => last.length === historyPageSize ? offset + last.length : undefined,
});
const turns = computed(() => {
  const unique = new Map(messages.data.value?.pages.flat().map((turn) => [turn.id, turn] as const));
  return [...unique.values()].reverse();
});
const conversationName = computed(() => conversation.data.value?.title ?? "Conversation");
const loadFailed = computed(() => conversation.isError.value || messages.isError.value);
const ready = computed(() => conversation.isSuccess.value && messages.isSuccess.value);
const transfer = useChatDraftTransfer();
const draft = ref(transfer.value?.id === id ? transfer.value.text : "");
if (transfer.value?.id === id) transfer.value = null;
const attachmentKey = computed(() => ["conversation-files", ...api.scope.value, id]);
const attachments = useQuery({
  queryKey: attachmentKey,
  enabled: computed(() => api.signedIn.value && conversation.isSuccess.value),
  queryFn: ({ signal }) => api.json<ChatAttachment[]>(`${path}/documents`, { signal }),
  refetchInterval: (query) => query.state.data?.some((file) =>
    file.status === "queued" || file.status === "processing" || file.status === "deleting") ? 2500 : false,
});
const files = computed(() => attachments.data.value ?? []);
const attachmentNames = computed(() => new Map(files.value.map((file) => [file.id, file.filename])));
const preparing = computed(() => files.value.some((file) => file.status === "queued" || file.status === "processing"));
const noReadyFiles = computed(() => files.value.length > 0 && !files.value.some((file) => file.status === "ready"));
const attaching = ref(false);
const attachmentError = ref("");
const sendBlocked = computed(() => attaching.value || preparing.value || noReadyFiles.value || !attachments.isSuccess.value);
const sending = ref(false);
const sendError = ref("");
const controller = new AbortController();
let previous: { question: string; requestId: string } | undefined;
onScopeDispose(() => controller.abort());

function sourcesSearched(turn: ConversationTurn) {
  const names = new Map(turn.citations.map((citation) => [citation.document_id, citation.filename]));
  return (turn.source_document_ids ?? []).map((source) => attachmentNames.value.get(source) ?? names.get(source) ?? source);
}

async function retryLoad() {
  if (conversation.isError.value) await conversation.refetch();
  else await messages.refetch();
}

async function attachFile(file: File) {
  if (attaching.value || sending.value) return;
  attaching.value = true;
  attachmentError.value = "";
  try {
    const saved = await api.attach(id, file, controller.signal);
    queryClient.setQueryData<ChatAttachment[]>(attachmentKey.value, (current) =>
      current?.some((item) => item.id === saved.id) ? current : [...(current ?? []), saved],
    );
    await attachments.refetch();
  } catch (cause) {
    if (!controller.signal.aborted) attachmentError.value = cause instanceof Error ? cause.message : "Upload failed. Try again.";
  } finally {
    attaching.value = false;
  }
}

async function retryAttachment(identifier: string) {
  attachmentError.value = "";
  try {
    await api.request(`/documents/${encodeURIComponent(identifier)}/retry`, { method: "POST", signal: controller.signal });
    await attachments.refetch();
  } catch (cause) {
    if (!controller.signal.aborted) attachmentError.value = cause instanceof Error ? cause.message : "Retry failed.";
  }
}

async function submit() {
  const question = draft.value.trim();
  if (!question || sending.value || !ready.value || sendBlocked.value) return;
  if (previous?.question !== question) previous = { question, requestId: crypto.randomUUID() };
  const queryKey = turnKey.value;
  sending.value = true;
  sendError.value = "";
  try {
    await api.send(id, question, previous.requestId, controller.signal);
    previous = undefined;
    draft.value = "";
    await queryClient.invalidateQueries({ queryKey });
  } catch (cause) {
    if (!controller.signal.aborted) sendError.value = cause instanceof Error ? cause.message : "Sending failed. Try again.";
  } finally {
    sending.value = false;
  }
}
</script>

<template>
  <section class="workspace-page">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h1 class="workspace-title min-w-0 wrap-anywhere">{{ conversationName }}</h1>
      <Button as-child size="sm" variant="outline"><NuxtLink to="/history">Back to history</NuxtLink></Button>
    </div>
    <p v-if="!api.signedIn.value" class="text-sm text-muted-foreground">Sign in to view this conversation.</p>
    <div v-else-if="loadFailed" class="flex flex-wrap items-center gap-2" role="alert">
      <p class="text-sm">{{ conversation.error.value?.message ?? "Your conversation history could not be loaded." }}</p>
      <Button size="sm" variant="outline" @click="retryLoad">Try again</Button>
    </div>
    <div v-else-if="!ready" role="status">
      <span class="sr-only">Loading conversation</span>
      <div class="flex flex-col gap-3" aria-hidden="true">
        <Skeleton class="h-10 w-2/3 max-w-sm self-end rounded-xl" />
        <Skeleton class="h-20 w-5/6 max-w-lg rounded-xl" />
        <Skeleton class="h-10 w-1/2 max-w-xs self-end rounded-xl" />
        <Skeleton class="mt-2 h-16 w-full rounded-lg" />
      </div>
    </div>
    <template v-else>
      <div v-if="attachments.isError.value" class="flex flex-wrap items-center gap-2 text-sm" role="alert">
        Attached files could not be loaded.
        <Button type="button" variant="outline" size="sm" @click="attachments.refetch()">Try again</Button>
      </div>
      <Skeleton v-else-if="attachments.isPending.value" class="h-10 rounded-lg" aria-label="Loading attached files" />
      <section v-else-if="files.length" aria-labelledby="chat-files-title" class="flex flex-col gap-2">
        <h2 id="chat-files-title" class="text-sm font-semibold">Attached files</h2>
        <ul class="divide-y rounded-xl border bg-card">
          <li v-for="file in files" :key="file.id">
            <ChatAttachmentActivity :conversation-id="id" :attachment="file" @retry="retryAttachment" />
          </li>
        </ul>
      </section>
      <Button v-if="messages.hasNextPage.value" size="sm" variant="outline" class="self-start" :disabled="messages.isFetching.value" @click="messages.fetchNextPage()">
        <Spinner v-if="messages.isFetchingNextPage.value" aria-hidden="true" />
        Load older messages
      </Button>
      <p v-if="!turns.length" class="text-sm text-muted-foreground">No messages yet.</p>
      <ol v-else class="flex min-w-0 flex-col gap-4">
        <li v-for="turn in turns" :key="turn.id" class="flex min-w-0 flex-col gap-2">
          <NuxtTime :datetime="turn.created_at" month="short" day="numeric" hour="numeric" minute="2-digit" class="self-end text-xs text-muted-foreground" />
          <p class="self-end rounded-xl bg-accent px-3 py-2 text-sm break-words whitespace-pre-wrap">{{ turn.question }}</p>
          <div class="rounded-xl border bg-card px-3 py-2 text-sm">
            <p class="break-words whitespace-pre-wrap">{{ turn.answer }}</p>
            <ul v-if="turn.citations.length" aria-label="Sources" class="mt-2 flex flex-col gap-2 border-t pt-2 text-xs text-muted-foreground">
              <li v-for="citation in turn.citations" :key="citation.chunk_id" class="break-words">
                <p class="font-medium">{{ citation.filename }}<span v-if="citation.page !== null"> · Page {{ citation.page }}</span></p>
                <blockquote>{{ citation.quote }}</blockquote>
              </li>
            </ul>
          </div>
          <details v-if="turn.started_at" class="text-xs text-muted-foreground">
            <summary class="w-fit cursor-pointer rounded-md py-1 focus-visible:outline-2 focus-visible:outline-ring">Turn activity</summary>
            <dl class="mt-1 flex flex-col gap-1">
              <div><dt class="inline font-semibold">Question received</dt> <dd class="inline"><NuxtTime :datetime="turn.started_at" month="short" day="numeric" hour="numeric" minute="2-digit" second="2-digit" /></dd></div>
              <div><dt class="inline font-semibold">Reply saved</dt> <dd class="inline"><NuxtTime :datetime="turn.created_at" month="short" day="numeric" hour="numeric" minute="2-digit" second="2-digit" /></dd></div>
              <div v-if="turn.source_document_ids?.length"><dt class="inline font-semibold">Files searched</dt> <dd class="inline wrap-anywhere">{{ sourcesSearched(turn).join(", ") }}</dd></div>
            </dl>
          </details>
        </li>
      </ol>
      <form class="flex flex-col gap-2" aria-label="Continue conversation" @submit.prevent="submit">
        <InputGroup class="rounded-xl bg-card">
          <InputGroupTextarea v-model="draft" aria-label="Ask about this conversation" placeholder="Ask a question…" rows="2" maxlength="4000" :disabled="sending" />
          <InputGroupAddon align="block-end" class="justify-between">
            <ChatFilePicker :busy="attaching" :disabled="sending || !attachments.isSuccess.value" @select="attachFile" @invalid="attachmentError = $event" />
            <Button size="sm" type="submit" :disabled="sending || !draft.trim() || sendBlocked">
              <Spinner v-if="sending" aria-hidden="true" />
              Send
            </Button>
          </InputGroupAddon>
        </InputGroup>
        <p v-if="attachmentError" class="text-sm text-destructive" role="alert">{{ attachmentError }}</p>
        <p v-if="preparing" class="text-sm text-muted-foreground" role="status">Processing attachments. You can send your question when they’re ready.</p>
        <p v-else-if="noReadyFiles" class="text-sm text-muted-foreground">Retry a failed attachment or attach a new file to continue.</p>
        <p v-if="sending" class="sr-only" role="status">Preparing your reply</p>
        <p v-else-if="sendError" class="text-sm" role="alert">{{ sendError }}</p>
      </form>
    </template>
  </section>
</template>
