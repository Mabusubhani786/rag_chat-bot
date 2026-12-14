<script setup lang="ts">
import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/vue-query";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";

definePageMeta({ key: route => route.path });
useHead({ title: "Conversation · Document AI" });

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
const draft = ref("");
const sending = ref(false);
const sendError = ref("");
const controller = new AbortController();
let previous: { question: string; requestId: string } | undefined;
onScopeDispose(() => controller.abort());

async function retryLoad() {
  if (conversation.isError.value) await conversation.refetch();
  else await messages.refetch();
}

async function submit() {
  const question = draft.value.trim();
  if (!question || sending.value || !ready.value) return;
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
  <section class="flex flex-col gap-4 py-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h1 class="min-w-0 break-words text-xl font-semibold tracking-tight">{{ conversationName }}</h1>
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
      <Button v-if="messages.hasNextPage.value" size="sm" variant="outline" class="self-start" :disabled="messages.isFetching.value" @click="messages.fetchNextPage()">
        <Spinner v-if="messages.isFetchingNextPage.value" aria-hidden="true" />
        Load older messages
      </Button>
      <p v-if="!turns.length" class="text-sm text-muted-foreground">No messages yet.</p>
      <ol v-else class="flex min-w-0 flex-col gap-4">
        <li v-for="turn in turns" :key="turn.id" class="flex min-w-0 flex-col gap-2">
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
        </li>
      </ol>
      <form class="flex flex-col gap-2" aria-label="Continue conversation" @submit.prevent="submit">
        <Textarea v-model="draft" aria-label="Follow-up question" placeholder="Ask a follow-up question…" rows="2" maxlength="4000" :disabled="sending" />
        <Button size="sm" type="submit" class="self-end" :disabled="sending || !draft.trim()">
          <Spinner v-if="sending" aria-hidden="true" />
          Send
        </Button>
        <p v-if="sending" class="sr-only" role="status">Preparing your reply</p>
        <p v-else-if="sendError" class="text-sm" role="alert">{{ sendError }}</p>
      </form>
    </template>
  </section>
</template>
